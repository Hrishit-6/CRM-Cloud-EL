from flask import request
from flask_restful import Resource

from services.settings_service import get_runtime_settings, update_runtime_settings
from utils import role_required


class SettingsResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self):
        return {"settings": get_runtime_settings()}, 200

    @role_required("Admin", "Manager")
    def put(self):
        data = request.get_json(silent=True) or {}
        try:
            updated = update_runtime_settings(data)
        except (TypeError, ValueError) as exc:
            return {"error": str(exc)}, 400
        return {"message": "Settings updated successfully.", "settings": updated}, 200
