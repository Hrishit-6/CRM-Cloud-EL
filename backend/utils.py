import json
import re
from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request

from extensions import db
from models import User

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip()))


def parse_positive_float(value, default: float = 0.0, min_val: float = 0.0, max_val: float | None = None) -> float:
    if value is None or value == "":
        return default
    num = float(value)
    if num < min_val:
        raise ValueError(f"Value must be >= {min_val}")
    if max_val is not None and num > max_val:
        raise ValueError(f"Value must be <= {max_val}")
    return num


def role_required(*allowed_roles: str):
    """Decorator enforcing JWT authentication and role-based access control."""

    def wrapper(fn):
        @wraps(fn)
        def decorator(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            user_role = claims.get("role")
            user_id = claims.get("sub")
            user = db.session.get(User, int(user_id)) if user_id else None
            if not user or not user.is_active:
                return {"error": "Account is inactive or no longer exists."}, 401
            if allowed_roles and user_role not in allowed_roles:
                return {
                    "error": f"Forbidden: requires one of roles {', '.join(allowed_roles)}."
                }, 403
            return fn(*args, **kwargs)

        return decorator

    return wrapper


def get_current_user() -> User | None:
    claims = get_jwt()
    user_id = claims.get("sub")
    if not user_id:
        return None
    return db.session.get(User, int(user_id))
