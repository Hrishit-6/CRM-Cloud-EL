"""Shared utilities for AWS Lambda handlers using backend SQLAlchemy models."""
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app import create_app  # noqa: E402

_flask_app = None


def get_app():
    global _flask_app
    if _flask_app is None:
        _flask_app = create_app()
    return _flask_app


def api_response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": os.getenv("CORS_ALLOW_ORIGIN", "*"),
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
        },
        "body": json.dumps(body, default=str),
    }


def forward_to_flask(event: dict) -> dict:
    """
    Lightweight WSGI adapter forwarding API Gateway proxy events to Flask,
    preserving JWT authentication, RBAC, SQLAlchemy ORM, and validation.
    """
    app = get_app()
    method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method", "GET")
    path = event.get("rawPath") or event.get("path") or "/api/health"
    query = event.get("rawQueryString") or ""
    headers = event.get("headers") or {}
    body = event.get("body") or ""

    with app.test_request_context(
        path=path,
        query_string=query,
        method=method,
        headers=headers,
        data=body,
    ):
        response = app.full_dispatch_request()
        return {
            "statusCode": response.status_code,
            "headers": {
                "Content-Type": response.content_type or "application/json",
                "Access-Control-Allow-Origin": os.getenv("CORS_ALLOW_ORIGIN", "*"),
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
            },
            "body": response.get_data(as_text=True),
        }
