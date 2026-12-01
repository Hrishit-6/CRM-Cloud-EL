"""AWS Lambda handler for Customer CRUD & Interaction endpoints."""
import logging
from common import forward_to_flask

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    logger.info("CustomersLambda invoked: %s %s", event.get("httpMethod"), event.get("path"))
    return forward_to_flask(event)
