"""AWS Lambda handler for Lead Management & Pipeline endpoints."""
import logging
from common import forward_to_flask

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    logger.info("LeadsLambda invoked: %s %s", event.get("httpMethod"), event.get("path"))
    return forward_to_flask(event)
