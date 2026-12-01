import threading
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cors = CORS()

_revoked_jtis: set[str] = set()
_revoked_lock = threading.Lock()


def revoke_jti(jti: str) -> None:
    with _revoked_lock:
        _revoked_jtis.add(jti)


def is_jti_revoked(jti: str) -> bool:
    with _revoked_lock:
        return jti in _revoked_jtis


@jwt.token_in_blocklist_loader
def check_if_token_revoked(_jwt_header, jwt_payload: dict) -> bool:
    jti = jwt_payload.get("jti", "")
    return is_jti_revoked(jti)
