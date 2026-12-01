from datetime import datetime, timezone
from flask import request
from flask_restful import Resource
from sqlalchemy import or_

from extensions import db
from models import (
    Customer,
    Interaction,
    User,
    VALID_CUSTOMER_TYPES,
    VALID_INTERACTION_TYPES,
)
from utils import get_current_user, role_required, validate_email


def _validate_customer_payload(data: dict, partial: bool = False) -> tuple[dict, str | None]:
    cleaned = {}
    if not partial or "full_name" in data:
        full_name = (data.get("full_name") or "").strip()
        if len(full_name) < 2:
            return {}, "Full name must be at least 2 characters."
        cleaned["full_name"] = full_name

    if not partial or "email" in data:
        email = (data.get("email") or "").strip().lower()
        if not validate_email(email):
            return {}, "A valid customer email is required."
        cleaned["email"] = email

    if not partial or "phone" in data:
        phone = (data.get("phone") or "").strip()
        if len(phone) < 7:
            return {}, "A valid phone number (at least 7 characters) is required."
        cleaned["phone"] = phone

    if "company" in data or not partial:
        cleaned["company"] = (data.get("company") or "").strip()

    if "address" in data or not partial:
        cleaned["address"] = (data.get("address") or "").strip()

    if "customer_type" in data or not partial:
        ctype = (data.get("customer_type") or "SMB").strip()
        if ctype not in VALID_CUSTOMER_TYPES:
            return {}, f"Customer type must be one of {', '.join(VALID_CUSTOMER_TYPES)}."
        cleaned["customer_type"] = ctype

    if "notes" in data or not partial:
        cleaned["notes"] = (data.get("notes") or "").strip()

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


class CustomerListResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self):
        q = (request.args.get("q") or "").strip()
        customer_type = (request.args.get("customer_type") or "").strip()
        assigned_employee_id = request.args.get("assigned_employee_id")

        query = Customer.query
        if q:
            like = f"%{q}%"
            query = query.filter(
                or_(
                    Customer.full_name.ilike(like),
                    Customer.email.ilike(like),
                    Customer.company.ilike(like),
                    Customer.phone.ilike(like),
                )
            )
        if customer_type:
            query = query.filter(Customer.customer_type == customer_type)
        if assigned_employee_id:
            query = query.filter(
                Customer.assigned_employee_id == int(assigned_employee_id)
            )

        customers = query.order_by(Customer.created_at.desc()).all()
        return {
            "customers": [c.to_dict() for c in customers],
            "total": len(customers),
        }, 200

    @role_required("Admin", "Sales Employee")
    def post(self):
        data = request.get_json(silent=True) or {}
        cleaned, error = _validate_customer_payload(data, partial=False)
        if error:
            return {"error": error}, 400

        if Customer.query.filter_by(email=cleaned["email"]).first():
            return {"error": "A customer with this email already exists."}, 409

        current_user = get_current_user()
        if "assigned_employee_id" not in cleaned and current_user:
            cleaned["assigned_employee_id"] = current_user.id

        customer = Customer(**cleaned)
        db.session.add(customer)
        db.session.commit()
        return {
            "message": "Customer created successfully.",
            "customer": customer.to_dict(),
        }, 201


class CustomerDetailResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self, customer_id: int):
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return {"error": "Customer not found."}, 404
        return {"customer": customer.to_dict(include_relations=True)}, 200

    @role_required("Admin", "Sales Employee")
    def put(self, customer_id: int):
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return {"error": "Customer not found."}, 404

        data = request.get_json(silent=True) or {}
        cleaned, error = _validate_customer_payload(data, partial=True)
        if error:
            return {"error": error}, 400

        if "email" in cleaned and cleaned["email"] != customer.email:
            if Customer.query.filter_by(email=cleaned["email"]).first():
                return {"error": "Another customer already uses this email."}, 409

        for key, value in cleaned.items():
            setattr(customer, key, value)

        db.session.commit()
        return {
            "message": "Customer updated successfully.",
            "customer": customer.to_dict(include_relations=True),
        }, 200

    @role_required("Admin", "Sales Employee")
    def delete(self, customer_id: int):
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return {"error": "Customer not found."}, 404

        db.session.delete(customer)
        db.session.commit()
        return {"message": "Customer deleted successfully."}, 200


class CustomerInteractionResource(Resource):
    @role_required("Admin", "Sales Employee")
    def post(self, customer_id: int):
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return {"error": "Customer not found."}, 404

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
        interaction = Interaction(
            customer_id=customer.id,
            lead_id=data.get("lead_id"),
            employee_id=current_user.id if current_user else None,
            interaction_type=interaction_type,
            summary=summary,
            outcome=outcome,
            interaction_date=datetime.now(timezone.utc),
        )
        db.session.add(interaction)
        db.session.commit()
        return {
            "message": "Interaction logged successfully.",
            "interaction": interaction.to_dict(),
        }, 201
