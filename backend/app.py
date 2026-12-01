import logging
import os
import sys
from flask import Flask, jsonify
from flask_restful import Api
from dotenv import load_dotenv

from config import Config
from extensions import cors, db, jwt, migrate
from resources.analytics import AnalyticsDashboardResource
from resources.auth import (
    LoginResource,
    LogoutResource,
    MeResource,
    RegisterResource,
)
from resources.customers import (
    CustomerDetailResource,
    CustomerInteractionResource,
    CustomerListResource,
)
from resources.followups import (
    FollowupAutomationResource,
    FollowupDetailResource,
    FollowupListResource,
)
from resources.leads import (
    LeadDetailResource,
    LeadInteractionResource,
    LeadListResource,
)
from resources.predictions import (
    PredictionListResource,
    PredictionMetricsResource,
    PredictionRegenerateResource,
)
from resources.settings import SettingsResource
from resources.users import UserDetailResource, UserListResource

load_dotenv()

_scheduler = None


def _start_local_scheduler(app: Flask) -> None:
    global _scheduler
    if _scheduler is not None:
        return
    if (
        not app.config.get("ENABLE_LOCAL_SCHEDULER")
        or app.config.get("TESTING")
        or "pytest" in sys.modules
        or os.getenv("PYTEST_CURRENT_TEST")
        or os.getenv("FLASK_SKIP_SCHEDULER") == "1"
    ):
        return
    # Avoid duplicate scheduler in Werkzeug reloader parent process
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return

    from apscheduler.schedulers.background import BackgroundScheduler
    from services.automation_service import run_followup_automation

    def _scheduled_job():
        with app.app_context():
            try:
                result = run_followup_automation()
                app.logger.info("Scheduled follow-up check: %s", result)
            except Exception as exc:  # pragma: no cover
                app.logger.exception("Scheduled follow-up check failed: %s", exc)

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(_scheduled_job, "interval", minutes=15, id="followup_automation")
    _scheduler.start()


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    logging.basicConfig(level=logging.INFO)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials="*" not in app.config["CORS_ORIGINS"],
    )

    @jwt.unauthorized_loader
    def _unauthorized(reason):
        return jsonify({"error": "Authentication required.", "detail": reason}), 401

    @jwt.invalid_token_loader
    def _invalid_token(reason):
        return jsonify({"error": "Invalid authentication token.", "detail": reason}), 401

    @jwt.expired_token_loader
    def _expired_token(_header, _payload):
        return jsonify({"error": "Session expired. Please log in again."}), 401

    @jwt.revoked_token_loader
    def _revoked_token(_header, _payload):
        return jsonify({"error": "Token has been revoked. Please log in again."}), 401

    @app.get("/api/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "service": "crm-backend",
                "database": app.config["SQLALCHEMY_DATABASE_URI"].split("://")[0],
            }
        )

    api = Api(app)
    # Auth
    api.add_resource(RegisterResource, "/api/auth/register")
    api.add_resource(LoginResource, "/api/auth/login")
    api.add_resource(LogoutResource, "/api/auth/logout")
    api.add_resource(MeResource, "/api/auth/me")

    # Users
    api.add_resource(UserListResource, "/api/users")
    api.add_resource(UserDetailResource, "/api/users/<int:user_id>")

    # Customers
    api.add_resource(CustomerListResource, "/api/customers")
    api.add_resource(CustomerDetailResource, "/api/customers/<int:customer_id>")
    api.add_resource(
        CustomerInteractionResource, "/api/customers/<int:customer_id>/interactions"
    )

    # Leads
    api.add_resource(LeadListResource, "/api/leads")
    api.add_resource(LeadDetailResource, "/api/leads/<int:lead_id>")
    api.add_resource(LeadInteractionResource, "/api/leads/<int:lead_id>/interactions")

    # ML Predictions
    api.add_resource(PredictionListResource, "/api/predictions")
    api.add_resource(
        PredictionRegenerateResource, "/api/predictions/leads/<int:lead_id>/regenerate"
    )
    api.add_resource(PredictionMetricsResource, "/api/predictions/metrics")

    # Follow-ups & Automation
    api.add_resource(FollowupListResource, "/api/followups")
    api.add_resource(FollowupDetailResource, "/api/followups/<int:followup_id>")
    api.add_resource(FollowupAutomationResource, "/api/followups/run-automation")

    # Analytics & Settings
    api.add_resource(AnalyticsDashboardResource, "/api/analytics/dashboard")
    api.add_resource(SettingsResource, "/api/settings")

    with app.app_context():
        import models  # noqa: F401

        if app.config.get("TESTING"):
            db.create_all()
        elif os.getenv("AUTO_INIT_DB", "false").lower() == "true":
            db.create_all()
            if not models.User.query.first():
                from seed import seed_current_context

                seed_current_context(reset=False)

    _start_local_scheduler(app)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
