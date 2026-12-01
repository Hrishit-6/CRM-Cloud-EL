import os
from flask import request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    jwt_required,
)
from flask_restful import Resource

from extensions import db, revoke_jti
from models import User, VALID_ROLES
from utils import get_current_user, validate_email


class RegisterResource(Resource):
    def post(self):
        if os.getenv("ALLOW_PUBLIC_REGISTRATION", "true").lower() != "true":
            return {
                "error": "Public registration is disabled. Ask an Admin to create your account."
            }, 403

        data = request.get_json(silent=True) or {}
        full_name = (data.get("full_name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        role = (data.get("role") or "Sales Employee").strip()

        if len(full_name) < 2:
            return {"error": "Full name must be at least 2 characters."}, 400
        if not validate_email(email):
            return {"error": "A valid email address is required."}, 400
        if len(password) < 6:
            return {"error": "Password must be at least 6 characters long."}, 400
        if role not in VALID_ROLES:
            return {"error": f"Role must be one of: {', '.join(VALID_ROLES)}."}, 400
        if User.query.filter_by(email=email).first():
            return {"error": "An account with this email already exists."}, 409

        user = User(full_name=full_name, email=email, role=role, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role, "email": user.email},
        )
        return {
            "message": "Registration successful.",
            "access_token": token,
            "user": user.to_dict(),
        }, 201


class LoginResource(Resource):
    def post(self):
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""

        if not email or not password:
            return {"error": "Email and password are required."}, 400

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            return {"error": "Invalid email or password."}, 401
        if not user.is_active:
            return {"error": "This user account has been deactivated."}, 403

        token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role, "email": user.email},
        )
        return {
            "message": "Login successful.",
            "access_token": token,
            "user": user.to_dict(),
        }, 200


class LogoutResource(Resource):
    @jwt_required()
    def post(self):
        claims = get_jwt()
        jti = claims.get("jti")
        if jti:
            revoke_jti(jti)
        return {"message": "Successfully logged out."}, 200


class MeResource(Resource):
    @jwt_required()
    def get(self):
        user = get_current_user()
        if not user or not user.is_active:
            return {"error": "User not found or inactive."}, 401
        return {"user": user.to_dict()}, 200

    @jwt_required()
    def put(self):
        user = get_current_user()
        if not user or not user.is_active:
            return {"error": "User not found or inactive."}, 401

        data = request.get_json(silent=True) or {}
        if "full_name" in data:
            name = (data.get("full_name") or "").strip()
            if len(name) < 2:
                return {"error": "Full name must be at least 2 characters."}, 400
            user.full_name = name

        new_password = data.get("new_password")
        if new_password:
            current_password = data.get("current_password") or ""
            if not user.check_password(current_password):
                return {"error": "Current password is incorrect."}, 400
            if len(new_password) < 6:
                return {"error": "New password must be at least 6 characters."}, 400
            user.set_password(new_password)

        db.session.commit()
        return {"message": "Profile updated.", "user": user.to_dict()}, 200
