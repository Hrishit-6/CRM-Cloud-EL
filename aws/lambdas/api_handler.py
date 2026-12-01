"""AWS Lambda handler for Auth, Users, Predictions, Followups, Analytics, and Settings."""
import logging
from common import forward_to_flask

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    logger.info(
        "CoreApiLambda invoked: %s %s",
        event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method"),
        event.get("rawPath") or event.get("path"),
    )
    return forward_to_flask(event)
