from datetime import datetime, timezone
from flask import request
from flask_restful import Resource

from extensions import db
from models import Followup, Lead, User, VALID_FOLLOWUP_STATUSES
from services.automation_service import run_followup_automation
from utils import get_current_user, role_required


def _parse_iso_datetime(raw: str | None) -> datetime:
    if not raw:
        raise ValueError("Due date is required.")
    normalized = raw.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


class FollowupListResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self):
        status = (request.args.get("status") or "").strip()
        assigned_employee_id = request.args.get("assigned_employee_id")
        is_automated = request.args.get("is_automated")

        query = Followup.query
        if status:
            query = query.filter(Followup.status == status)
        if assigned_employee_id:
            query = query.filter(
                Followup.assigned_employee_id == int(assigned_employee_id)
            )
        if is_automated in ("true", "false"):
            query = query.filter(Followup.is_automated.is_(is_automated == "true"))

        followups = query.order_by(Followup.due_date.asc()).all()
        return {
            "followups": [f.to_dict() for f in followups],
            "total": len(followups),
        }, 200

    @role_required("Admin", "Sales Employee")
    def post(self):
        data = request.get_json(silent=True) or {}
        lead_id = data.get("lead_id")
        title = (data.get("title") or "").strip()
        notes = (data.get("notes") or "").strip()

        if not lead_id:
            return {"error": "Lead ID is required."}, 400
        lead = db.session.get(Lead, int(lead_id))
        if not lead:
            return {"error": "Lead not found."}, 404
        if len(title) < 3:
            return {"error": "Follow-up title must be at least 3 characters."}, 400

        try:
            due_date = _parse_iso_datetime(data.get("due_date"))
        except ValueError as exc:
            return {"error": f"Invalid due date: {exc}"}, 400

        emp_id = data.get("assigned_employee_id") or lead.assigned_employee_id
        if emp_id:
            emp = db.session.get(User, int(emp_id))
            if not emp:
                return {"error": "Assigned employee not found."}, 404
            emp_id = emp.id
        else:
            current_user = get_current_user()
            emp_id = current_user.id if current_user else None

        status = "Overdue" if due_date < datetime.now(timezone.utc) else "Pending"

        followup = Followup(
            lead_id=lead.id,
            assigned_employee_id=emp_id,
            title=title,
            notes=notes,
            due_date=due_date,
            status=status,
            is_automated=False,
        )
        db.session.add(followup)
        db.session.commit()
        return {
            "message": "Follow-up reminder created.",
            "followup": followup.to_dict(),
        }, 201


class FollowupDetailResource(Resource):
    @role_required("Admin", "Sales Employee")
    def put(self, followup_id: int):
        followup = db.session.get(Followup, followup_id)
        if not followup:
            return {"error": "Follow-up reminder not found."}, 404

        data = request.get_json(silent=True) or {}
        if "title" in data:
            title = (data.get("title") or "").strip()
            if len(title) < 3:
                return {"error": "Title must be at least 3 characters."}, 400
            followup.title = title

        if "notes" in data:
            followup.notes = (data.get("notes") or "").strip()

        if "due_date" in data:
            try:
                followup.due_date = _parse_iso_datetime(data["due_date"])
            except ValueError as exc:
                return {"error": f"Invalid due date: {exc}"}, 400

        if "assigned_employee_id" in data:
            emp_id = data.get("assigned_employee_id")
            if emp_id in (None, "", 0, "0"):
                followup.assigned_employee_id = None
            else:
                emp = db.session.get(User, int(emp_id))
                if not emp:
                    return {"error": "Assigned employee not found."}, 404
                followup.assigned_employee_id = emp.id

        if "status" in data:
            status = (data["status"] or "").strip()
            if status not in VALID_FOLLOWUP_STATUSES:
                return {
                    "error": f"Status must be one of {', '.join(VALID_FOLLOWUP_STATUSES)}."
                }, 400
            followup.status = status
            if status == "Completed":
                followup.completed_at = datetime.now(timezone.utc)
            else:
                followup.completed_at = None

        db.session.commit()
        return {
            "message": "Follow-up reminder updated.",
            "followup": followup.to_dict(),
        }, 200

    @role_required("Admin", "Sales Employee")
    def delete(self, followup_id: int):
        followup = db.session.get(Followup, followup_id)
        if not followup:
            return {"error": "Follow-up reminder not found."}, 404

        db.session.delete(followup)
        db.session.commit()
        return {"message": "Follow-up reminder deleted."}, 200


class FollowupAutomationResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def post(self):
        data = request.get_json(silent=True) or {}
        stale_days = data.get("stale_days")
        if stale_days is not None:
            stale_days = int(stale_days)
        summary = run_followup_automation(stale_days=stale_days)
        return {
            "message": "Follow-up automation check completed.",
            "summary": summary,
        }, 200
