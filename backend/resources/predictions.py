from flask import request
from flask_restful import Resource

from extensions import db
from models import Lead, Prediction
from services.ml_service import (
    generate_and_store_prediction,
    get_model_evaluation_report,
)
from utils import role_required


class PredictionListResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self):
        priority = (request.args.get("priority") or "").strip()
        lead_id = request.args.get("lead_id")

        if lead_id:
            preds = (
                Prediction.query.filter_by(lead_id=int(lead_id))
                .order_by(Prediction.predicted_at.desc())
                .all()
            )
            return {"predictions": [p.to_dict() for p in preds]}, 200

        # Return the latest prediction for each lead
        leads = Lead.query.order_by(Lead.created_at.desc()).all()
        latest_items = []
        for lead in leads:
            latest = lead.latest_prediction
            if not latest:
                continue
            item = latest.to_dict()
            if priority and item["priority"] != priority:
                continue
            latest_items.append(item)

        latest_items.sort(key=lambda x: x["conversion_probability"], reverse=True)
        return {
            "predictions": latest_items,
            "total": len(latest_items),
            "model_report": get_model_evaluation_report(),
        }, 200


class PredictionRegenerateResource(Resource):
    @role_required("Admin", "Sales Employee")
    def post(self, lead_id: int):
        lead = db.session.get(Lead, lead_id)
        if not lead:
            return {"error": "Lead not found."}, 404

        prediction = generate_and_store_prediction(lead, commit=True)
        return {
            "message": "ML conversion prediction regenerated.",
            "prediction": prediction.to_dict(),
        }, 201


class PredictionMetricsResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self):
        report = get_model_evaluation_report()
        if not report:
            return {"error": "ML model evaluation report not found."}, 404
        return {"report": report}, 200
