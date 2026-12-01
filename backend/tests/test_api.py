import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402
from config import TestingConfig  # noqa: E402
from extensions import db  # noqa: E402
from models import Customer, Followup, Lead, User  # noqa: E402
from services.automation_service import run_followup_automation  # noqa: E402


@pytest.fixture()
def client():
    app = create_app(TestingConfig)
    with app.test_client() as test_client:
        with app.app_context():
            db.create_all()
            yield test_client
            db.session.remove()
            db.drop_all()


def _register_and_login(client, full_name, email, password, role):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "role": role,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["access_token"], res.get_json()["user"]


def test_auth_rbac_and_logout(client):
    sales_token, _ = _register_and_login(
        client, "Sales User", "sales@test.com", "Secret123", "Sales Employee"
    )
    admin_token, _ = _register_and_login(
        client, "Admin User", "admin@test.com", "Secret123", "Admin"
    )

    # Sales Employee cannot create users (Admin only)
    res = client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {sales_token}"},
        json={
            "full_name": "Another",
            "email": "another@test.com",
            "password": "Password1",
            "role": "Manager",
        },
    )
    assert res.status_code == 403

    # Admin can create users
    res = client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "full_name": "Manager User",
            "email": "manager@test.com",
            "password": "Password1",
            "role": "Manager",
        },
    )
    assert res.status_code == 201

    # Logout revokes JWT
    logout_res = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert logout_res.status_code == 200

    me_after_logout = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert me_after_logout.status_code == 401


def test_customer_lead_ml_prediction_and_analytics_flow(client):
    token, user = _register_and_login(
        client, "Rep One", "rep@test.com", "Secret123", "Sales Employee"
    )
    headers = {"Authorization": f"Bearer {token}"}

    # Create Customer
    cust_res = client.post(
        "/api/customers",
        headers=headers,
        json={
            "full_name": "Acme Buyer",
            "email": "buyer@acme.com",
            "phone": "+1-555-0100",
            "company": "Acme Corp",
            "customer_type": "Enterprise",
            "address": "100 Main St",
            "notes": "Key account",
        },
    )
    assert cust_res.status_code == 201
    customer_id = cust_res.get_json()["customer"]["id"]

    # Create Lead -> automatically predicts conversion probability
    lead_res = client.post(
        "/api/leads",
        headers=headers,
        json={
            "lead_name": "Acme Enterprise Rollout",
            "customer_id": customer_id,
            "lead_source": "Referral",
            "engagement_score": 88,
            "previous_interactions": 5,
            "previous_campaign_response": "Positive",
            "status": "Interested",
            "expected_deal_value": 45000,
        },
    )
    assert lead_res.status_code == 201
    lead = lead_res.get_json()["lead"]
    assert lead["latest_prediction"] is not None
    assert 0 <= lead["latest_prediction"]["conversion_probability"] <= 100
    assert lead["latest_prediction"]["priority"] in (
        "High Priority",
        "Medium Priority",
        "Low Priority",
    )

    lead_id = lead["id"]

    # Regenerate prediction
    regen_res = client.post(
        f"/api/predictions/leads/{lead_id}/regenerate",
        headers=headers,
    )
    assert regen_res.status_code == 201

    # Convert lead -> creates Closed Won deal reflected in Analytics
    conv_res = client.put(
        f"/api/leads/{lead_id}",
        headers=headers,
        json={"status": "Converted"},
    )
    assert conv_res.status_code == 200
    assert conv_res.get_json()["lead"]["deal"]["stage"] == "Closed Won"

    analytics_res = client.get("/api/analytics/dashboard", headers=headers)
    assert analytics_res.status_code == 200
    kpis = analytics_res.get_json()["kpis"]
    assert kpis["total_customers"] == 1
    assert kpis["total_leads"] == 1
    assert kpis["converted_leads"] == 1
    assert kpis["total_sales_revenue"] == 45000.0


def test_automated_followup_no_duplicates(client):
    token, user = _register_and_login(
        client, "Rep Two", "rep2@test.com", "Secret123", "Sales Employee"
    )
    headers = {"Authorization": f"Bearer {token}"}

    with client.application.app_context():
        cust = Customer(
            full_name="Stale Client",
            email="stale@client.com",
            phone="+1-555-0200",
            customer_type="SMB",
            assigned_employee_id=user["id"],
        )
        db.session.add(cust)
        db.session.flush()

        stale_lead = Lead(
            lead_name="Stale Pipeline Opportunity",
            customer_id=cust.id,
            lead_source="Website",
            engagement_score=55,
            previous_interactions=1,
            previous_campaign_response="Neutral",
            assigned_employee_id=user["id"],
            status="Contacted",
            expected_deal_value=12000,
            created_at=datetime.now(timezone.utc) - timedelta(days=6),
            last_contacted_at=datetime.now(timezone.utc) - timedelta(days=4),
        )
        db.session.add(stale_lead)
        db.session.commit()

        first_run = run_followup_automation(stale_days=3)
        assert first_run["created_count"] == 1

        # Second run must not create duplicate reminder
        second_run = run_followup_automation(stale_days=3)
        assert second_run["created_count"] == 0
        assert second_run["skipped_duplicates"] == 1
        assert Followup.query.count() == 1
