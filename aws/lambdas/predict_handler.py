"""
AWS Lambda Container Image Handler for ML Lead Conversion Inference.
Loads the Joblib Scikit-learn pipeline from Amazon S3 (cached in /tmp)
or falls back to the baked artifact in /var/task/ml/artifacts.
"""
import json
import logging
import os
import sys
from pathlib import Path

import boto3

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.predict import predict_lead_conversion  # noqa: E402

logger = logging.getLogger()
logger.setLevel(logging.INFO)

LOCAL_S3_CACHE = Path("/tmp/lead_conversion_model.joblib")


def _resolve_model_path() -> Path | None:
    bucket = os.getenv("ML_S3_BUCKET")
    key = os.getenv("ML_S3_KEY", "models/lead_conversion_model.joblib")
    if bucket:
        if not LOCAL_S3_CACHE.exists():
            logger.info("Downloading ML model from s3://%s/%s", bucket, key)
            s3 = boto3.client("s3")
            s3.download_file(bucket, key, str(LOCAL_S3_CACHE))
        return LOCAL_S3_CACHE
    return None


def lambda_handler(event, context):
    try:
        body = event.get("body")
        if isinstance(body, str):
            payload = json.loads(body or "{}")
        elif isinstance(body, dict):
            payload = body
        else:
            payload = event if isinstance(event, dict) else {}

        model_path = _resolve_model_path()
        result = predict_lead_conversion(features=payload, model_path=model_path)
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps(result),
        }
    except Exception as exc:
        logger.exception("ML prediction failed: %s", exc)
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": str(exc)}),
        }
