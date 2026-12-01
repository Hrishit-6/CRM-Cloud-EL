from datetime import datetime, timezone
from flask import request
from flask_restful import Resource
from sqlalchemy import or_

from extensions import db
from models import (
    Customer,
    Deal,
    Interaction,
    Lead,
    User,
    VALID_CAMPAIGN_RESPONSES,
    VALID_INTERACTION_TYPES,
    VALID_LEAD_SOURCES,
    VALID_LEAD_STATUSES,
)
from services.ml_service import generate_and_store_prediction
from services.settings_service import get_runtime_settings
from utils import get_current_user, parse_positive_float, role_required

PRIORITY_RANK = {"High Priority": 3, "Medium Priority": 2, "Low Priority": 1}


def _sync_deal_for_lead(lead: Lead) -> None:
    if lead.status not in ("Converted", "Lost"):
        return

    deal = Deal.query.filter_by(lead_id=lead.id).first()
    target_stage = "Closed Won" if lead.status == "Converted" else "Closed Lost"
    now = datetime.now(timezone.utc)

    if not deal:
        deal = Deal(
            lead_id=lead.id,
            customer_id=lead.customer_id,
            assigned_employee_id=lead.assigned_employee_id,
            deal_title=lead.lead_name,
            deal_value=lead.expected_deal_value,
            stage=target_stage,
            closed_at=now,
        )
        db.session.add(deal)
    else:
        deal.deal_title = lead.lead_name
        deal.deal_value = lead.expected_deal_value
        deal.assigned_employee_id = lead.assigned_employee_id
        deal.stage = target_stage
        deal.closed_at = deal.closed_at or now


def _validate_lead_payload(data: dict, partial: bool = False) -> tuple[dict, str | None]:
    cleaned = {}

    if not partial or "lead_name" in data:
        lead_name = (data.get("lead_name") or "").strip()
        if len(lead_name) < 2:
            return {}, "Lead name must be at least 2 characters."
        cleaned["lead_name"] = lead_name

    if not partial or "customer_id" in data:
        cid = data.get("customer_id")
        if not cid:
            return {}, "Customer ID is required."
        customer = db.session.get(Customer, int(cid))
        if not customer:
            return {}, "Referenced customer does not exist."
        cleaned["customer_id"] = customer.id

    if "lead_source" in data or not partial:
        source = (data.get("lead_source") or "Website").strip()
        if source not in VALID_LEAD_SOURCES:
            return {}, f"Lead source must be one of {', '.join(VALID_LEAD_SOURCES)}."
        cleaned["lead_source"] = source

    if "engagement_score" in data or not partial:
        try:
            cleaned["engagement_score"] = parse_positive_float(
                data.get("engagement_score"), default=50.0, min_val=0.0, max_val=100.0
            )
        except (TypeError, ValueError) as exc:
            return {}, f"Invalid engagement score: {exc}"

    if "previous_interactions" in data or not partial:
        try:
            val = int(data.get("previous_interactions", 0))
            if val < 0:
                return {}, "Previous interactions must be >= 0."
            cleaned["previous_interactions"] = val
        except (TypeError, ValueError):
            return {}, "Previous interactions must be an integer."

    if "previous_campaign_response" in data or not partial:
        resp = (data.get("previous_campaign_response") or "Neutral").strip()
        if resp not in VALID_CAMPAIGN_RESPONSES:
            return {}, (
                f"Previous campaign response must be one of {', '.join(VALID_CAMPAIGN_RESPONSES)}."
            )
        cleaned["previous_campaign_response"] = resp

    if "status" in data or not partial:
        status = (data.get("status") or "New").strip()
        if status not in VALID_LEAD_STATUSES:
            return {}, f"Status must be one of {', '.join(VALID_LEAD_STATUSES)}."
        cleaned["status"] = status

    if "expected_deal_value" in data or not partial:
        try:
            cleaned["expected_deal_value"] = parse_positive_float(
                data.get("expected_deal_value"), default=0.0, min_val=0.0
            )
        except (TypeError, ValueError) as exc:
            return {}, f"Invalid expected deal value: {exc}"

    if "assigned_employee_id" in data:
        emp_id = data.get("assigned_employee_id")
        if emp_id in (None, "", 0, "0"):
            cleaned["assigned_employee_id"] = None
        else:
            emp = db.session.get(User, int(emp_id))
            if not emp:
                return {}, "Assigned employee not found."
            cleaned["assigned_employee_id"] = emp.id

    return cleaned, None


class LeadListResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self):
        q = (request.args.get("q") or "").strip()
        status = (request.args.get("status") or "").strip()
        lead_source = (request.args.get("lead_source") or "").strip()
        priority = (request.args.get("priority") or "").strip()
        assigned_employee_id = request.args.get("assigned_employee_id")
        sort_by = (request.args.get("sort_by") or "created_at").strip()

        query = Lead.query.join(Customer)
        if q:
            like = f"%{q}%"
            query = query.filter(
                or_(
                    Lead.lead_name.ilike(like),
                    Customer.full_name.ilike(like),
                    Customer.company.ilike(like),
                    Lead.lead_source.ilike(like),
                )
            )
        if status:
            query = query.filter(Lead.status == status)
        if lead_source:
            query = query.filter(Lead.lead_source == lead_source)
        if assigned_employee_id:
            query = query.filter(Lead.assigned_employee_id == int(assigned_employee_id))

        leads = query.order_by(Lead.created_at.desc()).all()
        items = [lead.to_dict() for lead in leads]

        if priority:
            items = [
                item
                for item in items
                if item.get("latest_prediction")
                and item["latest_prediction"]["priority"] == priority
            ]

        if sort_by == "priority":
            items.sort(
                key=lambda x: (
                    PRIORITY_RANK.get(
                        (x.get("latest_prediction") or {}).get("priority", ""), 0
                    ),
                    (x.get("latest_prediction") or {}).get("conversion_probability", 0),
                ),
                reverse=True,
            )
        elif sort_by == "probability":
            items.sort(
                key=lambda x: (x.get("latest_prediction") or {}).get(
                    "conversion_probability", 0
                ),
                reverse=True,
            )
        elif sort_by == "deal_value":
            items.sort(key=lambda x: x.get("expected_deal_value", 0), reverse=True)

        return {"leads": items, "total": len(items)}, 200

    @role_required("Admin", "Sales Employee")
    def post(self):
        data = request.get_json(silent=True) or {}
        cleaned, error = _validate_lead_payload(data, partial=False)
        if error:
            return {"error": error}, 400

        current_user = get_current_user()
        if "assigned_employee_id" not in cleaned and current_user:
            cleaned["assigned_employee_id"] = current_user.id

        now = datetime.now(timezone.utc)
        lead = Lead(**cleaned)
        if lead.status != "New":
            lead.last_contacted_at = now
        db.session.add(lead)
        db.session.flush()

        db.session.add(
            Interaction(
                customer_id=lead.customer_id,
                lead_id=lead.id,
                employee_id=current_user.id if current_user else None,
                interaction_type="Stage Change",
                summary=f"Lead created in '{lead.status}' stage from {lead.lead_source}.",
                outcome="Completed",
                interaction_date=now,
            )
        )

        if lead.status in ("Converted", "Lost"):
            _sync_deal_for_lead(lead)

        db.session.commit()

        settings = get_runtime_settings()
        if settings.get("auto_predict_on_lead_change", True):
            generate_and_store_prediction(lead, commit=True)

        db.session.refresh(lead)
        return {
            "message": "Lead created and ML conversion prediction generated.",
            "lead": lead.to_dict(include_relations=True),
        }, 201


class LeadDetailResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self, lead_id: int):
        lead = db.session.get(Lead, lead_id)
        if not lead:
            return {"error": "Lead not found."}, 404
        return {"lead": lead.to_dict(include_relations=True)}, 200

    @role_required("Admin", "Sales Employee")
    def put(self, lead_id: int):
        lead = db.session.get(Lead, lead_id)
        if not lead:
            return {"error": "Lead not found."}, 404

        data = request.get_json(silent=True) or {}
        cleaned, error = _validate_lead_payload(data, partial=True)
        if error:
            return {"error": error}, 400

        old_status = lead.status
        current_user = get_current_user()
        now = datetime.now(timezone.utc)

        ml_feature_keys = {
            "lead_source",
            "customer_id",
            "engagement_score",
            "previous_interactions",
            "previous_campaign_response",
            "expected_deal_value",
        }
        features_changed = any(k in cleaned for k in ml_feature_keys)

        for key, value in cleaned.items():
            setattr(lead, key, value)

        if "status" in cleaned and cleaned["status"] != old_status:
            if cleaned["status"] != "New":
                lead.last_contacted_at = now
            db.session.add(
                Interaction(
                    customer_id=lead.customer_id,
                    lead_id=lead.id,
                    employee_id=current_user.id if current_user else None,
                    interaction_type="Stage Change",
                    summary=f"Lead stage updated: {old_status} → {lead.status}.",
                    outcome="Completed",
                    interaction_date=now,
                )
            )

        if lead.status in ("Converted", "Lost"):
            _sync_deal_for_lead(lead)

        db.session.commit()

        settings = get_runtime_settings()
        if features_changed and settings.get("auto_predict_on_lead_change", True):
            generate_and_store_prediction(lead, commit=True)

        db.session.refresh(lead)
        return {
            "message": "Lead updated successfully.",
            "lead": lead.to_dict(include_relations=True),
        }, 200

    @role_required("Admin", "Sales Employee")
    def delete(self, lead_id: int):
        lead = db.session.get(Lead, lead_id)
        if not lead:
            return {"error": "Lead not found."}, 404

        db.session.delete(lead)
        db.session.commit()
        return {"message": "Lead deleted successfully."}, 200


class LeadInteractionResource(Resource):
    @role_required("Admin", "Sales Employee")
    def post(self, lead_id: int):
        lead = db.session.get(Lead, lead_id)
        if not lead:
            return {"error": "Lead not found."}, 404

        data = request.get_json(silent=True) or {}
        interaction_type = (data.get("interaction_type") or "Call").strip()
        summary = (data.get("summary") or "").strip()
        outcome = (data.get("outcome") or "Completed").strip()

        if interaction_type not in VALID_INTERACTION_TYPES:
            return {
                "error": f"Interaction type must be one of {', '.join(VALID_INTERACTION_TYPES)}."
            }, 400
        if len(summary) < 3:
            return {"error": "Interaction summary must be at least 3 characters."}, 400

        current_user = get_current_user()
        now = datetime.now(timezone.utc)
        interaction = Interaction(
            customer_id=lead.customer_id,
            lead_id=lead.id,
            employee_id=current_user.id if current_user else None,
            interaction_type=interaction_type,
            summary=summary,
            outcome=outcome,
            interaction_date=now,
        )
        db.session.add(interaction)

        lead.previous_interactions = int(lead.previous_interactions or 0) + 1
        lead.last_contacted_at = now
        if lead.status == "New":
            lead.status = "Contacted"

        db.session.commit()

        settings = get_runtime_settings()
        if settings.get("auto_predict_on_lead_change", True):
            generate_and_store_prediction(lead, commit=True)

        db.session.refresh(lead)
        return {
            "message": "Interaction recorded and prediction refreshed.",
            "interaction": interaction.to_dict(),
            "lead": lead.to_dict(include_relations=True),
        }, 201
