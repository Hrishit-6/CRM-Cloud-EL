from datetime import datetime, timedelta, timezone

from extensions import db
from models import ACTIVE_LEAD_STATUSES, Followup, Lead
from services.settings_service import get_runtime_settings

RULE_NO_CONTACT_3_DAYS = "NO_CONTACT_3_DAYS"


def _ensure_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def run_followup_automation(stale_days: int | None = None) -> dict:
    """
    1. Mark any Pending follow-ups whose due_date has passed as Overdue.
    2. For every active lead not contacted for >= `stale_days` (default 3 days),
       create a Followup reminder if an open automated reminder does not already exist.
    """
    settings = get_runtime_settings()
    threshold_days = stale_days if stale_days is not None else int(settings["followup_stale_days"])
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=threshold_days)

    # Step 1: Promote past-due Pending follow-ups to Overdue
    overdue_updated = 0
    pending_followups = Followup.query.filter(Followup.status == "Pending").all()
    for fu in pending_followups:
        due = _ensure_aware(fu.due_date)
        if due and due < now:
            fu.status = "Overdue"
            overdue_updated += 1

    # Step 2: Check active leads without recent contact
    created_reminders = []
    skipped_duplicates = 0
    active_leads = Lead.query.filter(Lead.status.in_(ACTIVE_LEAD_STATUSES)).all()

    for lead in active_leads:
        reference_dt = _ensure_aware(lead.last_contacted_at) or _ensure_aware(lead.created_at)
        if not reference_dt or reference_dt > cutoff:
            continue

        existing_open = (
            Followup.query.filter(
                Followup.lead_id == lead.id,
                Followup.is_automated.is_(True),
                Followup.automation_rule == RULE_NO_CONTACT_3_DAYS,
                Followup.status.in_(("Pending", "Overdue")),
            )
            .first()
        )
        if existing_open:
            skipped_duplicates += 1
            continue

        days_idle = max(threshold_days, (now - reference_dt).days)
        reminder = Followup(
            lead_id=lead.id,
            assigned_employee_id=lead.assigned_employee_id,
            title=f"Follow up with {lead.lead_name} ({days_idle}d without contact)",
            notes=(
                f"Automated rule ({RULE_NO_CONTACT_3_DAYS}): Lead has remained in "
                f"'{lead.status}' stage without contact for {days_idle} days."
            ),
            due_date=now + timedelta(hours=24),
            status="Pending",
            is_automated=True,
            automation_rule=RULE_NO_CONTACT_3_DAYS,
        )
        db.session.add(reminder)
        created_reminders.append(reminder)

    db.session.commit()

    return {
        "checked_active_leads": len(active_leads),
        "stale_days_threshold": threshold_days,
        "created_count": len(created_reminders),
        "skipped_duplicates": skipped_duplicates,
        "marked_overdue": overdue_updated,
        "created_followup_ids": [r.id for r in created_reminders],
        "executed_at": now.isoformat(),
    }
