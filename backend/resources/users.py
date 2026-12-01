from flask import request
from flask_jwt_extended import jwt_required
from flask_restful import Resource

from extensions import db
from models import User, VALID_ROLES
from utils import get_current_user, role_required, validate_email


class UserListResource(Resource):
    @jwt_required()
    def get(self):
        # Allow any authenticated user to fetch active staff for assignment dropdowns;
        # Admin/Manager receive full management view.
        current_user = get_current_user()
        role_filter = request.args.get("role")
        query = User.query.order_by(User.created_at.desc())
        if role_filter:
            query = query.filter(User.role == role_filter)

        users = query.all()
        if current_user and current_user.role in ("Admin", "Manager"):
            return {"users": [u.to_dict() for u in users]}, 200

        return {
            "users": [
                {
                    "id": u.id,
                    "full_name": u.full_name,
                    "email": u.email,
                    "role": u.role,
                    "is_active": u.is_active,
                }
                for u in users
                if u.is_active
            ]
        }, 200

    @role_required("Admin")
    def post(self):
        data = request.get_json(silent=True) or {}
        full_name = (data.get("full_name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        role = (data.get("role") or "Sales Employee").strip()
        is_active = bool(data.get("is_active", True))

        if len(full_name) < 2:
            return {"error": "Full name must be at least 2 characters."}, 400
        if not validate_email(email):
            return {"error": "Valid email is required."}, 400
        if len(password) < 6:
            return {"error": "Password must be at least 6 characters."}, 400
        if role not in VALID_ROLES:
            return {"error": f"Role must be one of {', '.join(VALID_ROLES)}."}, 400
        if User.query.filter_by(email=email).first():
            return {"error": "Email already registered."}, 409

        user = User(full_name=full_name, email=email, role=role, is_active=is_active)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return {"message": "User created.", "user": user.to_dict()}, 201


class UserDetailResource(Resource):
    @role_required("Admin")
    def put(self, user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            return {"error": "User not found."}, 404

        data = request.get_json(silent=True) or {}
        if "full_name" in data:
            name = (data.get("full_name") or "").strip()
            if len(name) < 2:
                return {"error": "Full name must be at least 2 characters."}, 400
            user.full_name = name

        if "role" in data:
            role = (data["role"] or "").strip()
            if role not in VALID_ROLES:
                return {"error": f"Invalid role. Choose from {', '.join(VALID_ROLES)}."}, 400
            user.role = role

        if "is_active" in data:
            current = get_current_user()
            if current and current.id == user.id and not bool(data["is_active"]):
                return {"error": "You cannot deactivate your own Admin account."}, 400
            user.is_active = bool(data["is_active"])

        if data.get("password"):
            if len(data["password"]) < 6:
                return {"error": "Password must be at least 6 characters."}, 400
            user.set_password(data["password"])

        db.session.commit()
        return {"message": "User updated.", "user": user.to_dict()}, 200

    @role_required("Admin")
    def delete(self, user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            return {"error": "User not found."}, 404
        current = get_current_user()
        if current and current.id == user.id:
            return {"error": "You cannot delete your own active session account."}, 400

        db.session.delete(user)
        db.session.commit()
        return {"message": "User deleted."}, 200
