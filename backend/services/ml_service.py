import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from extensions import db
from models import Lead, Prediction
from services.settings_service import get_runtime_settings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.predict import load_model_metrics, predict_lead_conversion  # noqa: E402


def _ensure_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def build_features_for_lead(lead: Lead) -> dict:
    now = datetime.now(timezone.utc)
    created = _ensure_aware(lead.created_at) or now
    last_contact = _ensure_aware(lead.last_contacted_at) or created

    days_since_creation = max(0, (now - created).days)
    days_since_last_contact = max(0, (now - last_contact).days)

    return {
        "lead_source": lead.lead_source,
        "customer_type": lead.customer.customer_type if lead.customer else "SMB",
        "previous_campaign_response": lead.previous_campaign_response,
        "engagement_score": float(lead.engagement_score),
        "previous_interactions": int(lead.previous_interactions),
        "expected_deal_value": float(lead.expected_deal_value or 0),
        "days_since_creation": days_since_creation,
        "days_since_last_contact": days_since_last_contact,
    }


def generate_and_store_prediction(lead: Lead, commit: bool = True) -> Prediction:
    settings = get_runtime_settings()
    features = build_features_for_lead(lead)
    result = predict_lead_conversion(
        features=features,
        high_threshold=settings["ml_high_priority_threshold"],
        medium_threshold=settings["ml_medium_priority_threshold"],
    )

    prediction = Prediction(
        lead_id=lead.id,
        conversion_probability=result["conversion_probability"],
        priority=result["priority"],
        model_name=result["model_name"],
        model_version=result["model_version"],
        threshold_config=result["threshold_config"],
        feature_snapshot=result["feature_snapshot"],
        disclaimer=result["disclaimer"],
        predicted_at=datetime.now(timezone.utc),
    )
    db.session.add(prediction)
    if commit:
        db.session.commit()
    return prediction


def get_model_evaluation_report() -> dict:
    return load_model_metrics()
