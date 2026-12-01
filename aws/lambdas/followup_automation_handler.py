"""
AWS Lambda handler triggered on a schedule by Amazon EventBridge.
Executes the 3-day stale lead follow-up automation rule without duplicates.
"""
import json
import logging
import os

from common import get_app
from services.automation_service import run_followup_automation

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    stale_days = int(os.getenv("FOLLOWUP_STALE_DAYS", "3"))
    app = get_app()
    with app.app_context():
        summary = run_followup_automation(stale_days=stale_days)
    logger.info("EventBridge Followup Automation completed: %s", json.dumps(summary))
    return {"statusCode": 200, "body": json.dumps(summary)}
