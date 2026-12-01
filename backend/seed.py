"""
Seed realistic demonstration data across all 7 database tables:
Users, Customers, Leads, Deals, Interactions, Followups, Predictions.
"""
from datetime import datetime, timedelta, timezone

from app import create_app
from extensions import db
from models import Customer, Deal, Followup, Interaction, Lead, Prediction, User
from services.automation_service import run_followup_automation
from services.ml_service import generate_and_store_prediction


def seed_database(reset: bool = False) -> dict:
    app = create_app()
    with app.app_context():
        db.create_all()
        if reset:
            Prediction.query.delete()
            Followup.query.delete()
            Interaction.query.delete()
            Deal.query.delete()
            Lead.query.delete()
            Customer.query.delete()
            User.query.delete()
            db.session.commit()

        if User.query.first():
            return {"status": "skipped", "message": "Database already contains data."}

        now = datetime.now(timezone.utc)

        # 1. Users (Admin, Manager, Sales Employees)
        admin = User(full_name="Aarav Sharma", email="admin@cloudcrm.io", role="Admin")
        admin.set_password("Admin@123")

        manager = User(full_name="Priya Nair", email="manager@cloudcrm.io", role="Manager")
        manager.set_password("Manager@123")

        sales1 = User(
            full_name="Rohan Verma", email="rohan@cloudcrm.io", role="Sales Employee"
        )
        sales1.set_password("Sales@123")

        sales2 = User(
            full_name="Ananya Patel", email="ananya@cloudcrm.io", role="Sales Employee"
        )
        sales2.set_password("Sales@123")

        db.session.add_all([admin, manager, sales1, sales2])
        db.session.flush()

        # 2. Customers
        customers_data = [
            ("Vikram Mehta", "vikram@apexfintech.com", "+1-415-555-0101", "Apex FinTech", "450 Market St, San Francisco, CA", "Enterprise", sales1.id, "High-growth fintech evaluating enterprise CRM rollout."),
            ("Elena Rostova", "elena@novamed.io", "+1-212-555-0144", "NovaMed Health", "88 Lexington Ave, New York, NY", "Enterprise", sales2.id, "Healthcare SaaS team needing automated lead routing."),
            ("Marcus Chen", "marcus@cloudscale.dev", "+1-206-555-0178", "CloudScale Labs", "1200 5th Ave, Seattle, WA", "Startup", sales1.id, "Series A developer tools startup."),
            ("Sofia Alvarez", "sofia@brightretail.co", "+1-312-555-0192", "BrightRetail Group", "210 N Michigan Ave, Chicago, IL", "SMB", sales2.id, "Multi-store omnichannel retailer."),
            ("Daniel Brooks", "daniel@vanguardlogistics.com", "+1-512-555-0123", "Vanguard Logistics", "600 Congress Ave, Austin, TX", "Enterprise", sales1.id, "Supply chain operator migrating off spreadsheets."),
            ("Meera Krishnan", "meera@greengrid.energy", "+1-617-555-0165", "GreenGrid Energy", "100 Federal St, Boston, MA", "SMB", sales2.id, "Clean-tech B2B energy consultancy."),
            ("Lucas Weber", "lucas@pixelcraft.studio", "+1-303-555-0188", "PixelCraft Studio", "1700 Lincoln St, Denver, CO", "Startup", sales1.id, "Design agency interested in pipeline analytics."),
            ("Hannah Kim", "hannah@kimboutique.com", "+1-310-555-0151", "Kim Boutique", "9400 Wilshire Blvd, Beverly Hills, CA", "Individual", sales2.id, "Independent luxury consultant."),
        ]

        customers = []
        for idx, (name, email, phone, company, addr, ctype, emp_id, notes) in enumerate(customers_data):
            c = Customer(
                full_name=name,
                email=email,
                phone=phone,
                company=company,
                address=addr,
                customer_type=ctype,
                registration_date=now - timedelta(days=45 - idx * 4),
                assigned_employee_id=emp_id,
                notes=notes,
            )
            customers.append(c)
        db.session.add_all(customers)
        db.session.flush()

        # 3. Leads across all stages and realistic contact dates
        leads_spec = [
            # (lead_name, customer_idx, source, engagement, prev_int, campaign, emp_id, status, value, created_days_ago, last_contact_days_ago)
            ("Apex Enterprise Suite Rollout", 0, "Referral", 91.0, 9, "Positive", sales1.id, "Converted", 68000, 58, 12),
            ("NovaMed HIPAA CRM Deployment", 1, "Partner", 86.5, 7, "Positive", sales2.id, "Converted", 52000, 42, 8),
            ("CloudScale Team Plan Expansion", 2, "Website", 82.0, 6, "Positive", sales1.id, "Negotiation", 24000, 18, 1),
            ("BrightRetail Omnichannel CRM", 3, "Email Campaign", 64.0, 4, "Neutral", sales2.id, "Interested", 19500, 22, 5),  # >3 days idle -> triggers automation!
            ("Vanguard Fleet CRM Migration", 4, "Trade Show", 78.0, 5, "Positive", sales1.id, "Negotiation", 48000, 16, 4),  # >3 days idle -> triggers automation!
            ("GreenGrid B2B Pipeline Hub", 5, "Website", 58.0, 2, "Neutral", sales2.id, "Contacted", 16000, 11, 6),  # >3 days idle -> triggers automation!
            ("PixelCraft Starter CRM", 6, "Social Media", 34.0, 1, "No Response", sales1.id, "New", 7500, 5, 5),  # >3 days idle -> triggers automation!
            ("Kim Boutique Client Tracker", 7, "Cold Call", 22.0, 2, "Negative", sales2.id, "Lost", 4200, 35, 20),
            ("Apex Analytics Add-on Module", 0, "Partner", 88.0, 6, "Positive", sales1.id, "Converted", 31000, 25, 3),
            ("BrightRetail POS Sync Pilot", 3, "Referral", 74.0, 4, "Positive", sales2.id, "Converted", 21500, 75, 28),
            ("CloudScale AI Scoring Add-on", 2, "Website", 69.0, 3, "Neutral", sales1.id, "Interested", 14500, 9, 1),
            ("Vanguard Regional Seats", 4, "Cold Call", 29.0, 1, "No Response", sales1.id, "Lost", 12000, 48, 30),
        ]

        leads = []
        for spec in leads_spec:
            (
                lead_name,
                c_idx,
                source,
                eng,
                prev_int,
                camp,
                emp_id,
                status,
                val,
                created_ago,
                contact_ago,
            ) = spec
            created_dt = now - timedelta(days=created_ago)
            contact_dt = (
                None if status == "New" else (now - timedelta(days=contact_ago))
            )
            lead = Lead(
                lead_name=lead_name,
                customer_id=customers[c_idx].id,
                lead_source=source,
                engagement_score=eng,
                previous_interactions=prev_int,
                previous_campaign_response=camp,
                assigned_employee_id=emp_id,
                status=status,
                expected_deal_value=val,
                created_at=created_dt,
                last_contacted_at=contact_dt,
            )
            leads.append(lead)
        db.session.add_all(leads)
        db.session.flush()

        # 4. Deals for Converted & Lost leads (across multiple months for revenue chart)
        for lead in leads:
            if lead.status == "Converted":
                closed_dt = lead.last_contacted_at or now
                db.session.add(
                    Deal(
                        lead_id=lead.id,
                        customer_id=lead.customer_id,
                        assigned_employee_id=lead.assigned_employee_id,
                        deal_title=lead.lead_name,
                        deal_value=lead.expected_deal_value,
                        stage="Closed Won",
                        closed_at=closed_dt,
                        created_at=lead.created_at,
                    )
                )
            elif lead.status == "Lost":
                db.session.add(
                    Deal(
                        lead_id=lead.id,
                        customer_id=lead.customer_id,
                        assigned_employee_id=lead.assigned_employee_id,
                        deal_title=lead.lead_name,
                        deal_value=lead.expected_deal_value,
                        stage="Closed Lost",
                        closed_at=lead.last_contacted_at or now,
                        created_at=lead.created_at,
                    )
                )

        # 5. Interactions
        sample_interactions = [
            (customers[0].id, leads[0].id, sales1.id, "Demo", "Conducted executive CRM architecture walkthrough with VP of Sales.", "Positive", now - timedelta(days=15)),
            (customers[1].id, leads[1].id, sales2.id, "Meeting", "Finalized security review and signed annual subscription contract.", "Positive", now - timedelta(days=8)),
            (customers[2].id, leads[2].id, sales1.id, "Call", "Discussed seat pricing and API webhook integration timeline.", "Follow-up Needed", now - timedelta(days=1)),
            (customers[3].id, leads[3].id, sales2.id, "Email", "Sent custom ROI proposal for 12 store locations.", "Follow-up Needed", now - timedelta(days=5)),
            (customers[4].id, leads[4].id, sales1.id, "Demo", "Showed automated follow-up reminders and lead scoring dashboard.", "Positive", now - timedelta(days=4)),
            (customers[5].id, leads[5].id, sales2.id, "Call", "Initial discovery call; requested follow-up next week.", "Follow-up Needed", now - timedelta(days=6)),
        ]
        for cid, lid, eid, itype, summary, outcome, dt in sample_interactions:
            db.session.add(
                Interaction(
                    customer_id=cid,
                    lead_id=lid,
                    employee_id=eid,
                    interaction_type=itype,
                    summary=summary,
                    outcome=outcome,
                    interaction_date=dt,
                )
            )

        # 6. Manual Follow-ups (Pending, Completed, Overdue)
        db.session.add_all(
            [
                Followup(
                    lead_id=leads[2].id,
                    assigned_employee_id=sales1.id,
                    title="Send revised CloudScale contract redlines",
                    notes="Legal approved standard SLA terms.",
                    due_date=now + timedelta(days=1),
                    status="Pending",
                    is_automated=False,
                ),
                Followup(
                    lead_id=leads[10].id,
                    assigned_employee_id=sales1.id,
                    title="Share ML model evaluation report with CloudScale CTO",
                    notes="Requested ROC-AUC and feature transparency details.",
                    due_date=now - timedelta(days=1),
                    status="Overdue",
                    is_automated=False,
                ),
                Followup(
                    lead_id=leads[0].id,
                    assigned_employee_id=sales1.id,
                    title="Onboarding kickoff handoff call",
                    notes="Completed customer onboarding transition.",
                    due_date=now - timedelta(days=10),
                    status="Completed",
                    completed_at=now - timedelta(days=10),
                    is_automated=False,
                ),
            ]
        )

        db.session.commit()

        # 7. Generate ML Predictions for every lead & run 3-day stale lead automation
        for lead in leads:
            generate_and_store_prediction(lead, commit=False)
        db.session.commit()

        automation_summary = run_followup_automation(stale_days=3)
        return {
            "status": "seeded",
            "users": User.query.count(),
            "customers": Customer.query.count(),
            "leads": Lead.query.count(),
            "deals": Deal.query.count(),
            "interactions": Interaction.query.count(),
            "followups": Followup.query.count(),
            "predictions": Prediction.query.count(),
            "automation_summary": automation_summary,
        }


if __name__ == "__main__":
    print(seed_database())
