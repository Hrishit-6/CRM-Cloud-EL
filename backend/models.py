from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


VALID_ROLES = ("Admin", "Sales Employee", "Manager")
VALID_CUSTOMER_TYPES = ("Enterprise", "SMB", "Startup", "Individual")
VALID_LEAD_SOURCES = (
    "Website",
    "Referral",
    "Cold Call",
    "Email Campaign",
    "Social Media",
    "Trade Show",
    "Partner",
)
VALID_CAMPAIGN_RESPONSES = ("Positive", "Neutral", "No Response", "Negative")
VALID_LEAD_STATUSES = (
    "New",
    "Contacted",
    "Interested",
    "Negotiation",
    "Converted",
    "Lost",
)
ACTIVE_LEAD_STATUSES = ("New", "Contacted", "Interested", "Negotiation")
VALID_INTERACTION_TYPES = ("Call", "Email", "Meeting", "Demo", "Note", "Stage Change")
VALID_FOLLOWUP_STATUSES = ("Pending", "Completed", "Overdue")


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="Sales Employee", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    assigned_customers = db.relationship(
        "Customer", back_populates="assigned_employee", lazy="select"
    )
    assigned_leads = db.relationship(
        "Lead", back_populates="assigned_employee", lazy="select"
    )
    assigned_followups = db.relationship(
        "Followup", back_populates="assigned_employee", lazy="select"
    )
    interactions = db.relationship(
        "Interaction", back_populates="employee", lazy="select"
    )
    deals = db.relationship(
        "Deal", back_populates="assigned_employee", lazy="select"
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password, method="pbkdf2:sha256")

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False, index=True)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False)
    company = db.Column(db.String(150), nullable=False, default="", index=True)
    address = db.Column(db.String(300), nullable=False, default="")
    customer_type = db.Column(db.String(50), nullable=False, default="SMB", index=True)
    registration_date = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    assigned_employee_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    notes = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    assigned_employee = db.relationship("User", back_populates="assigned_customers")
    leads = db.relationship(
        "Lead", back_populates="customer", cascade="all, delete-orphan", lazy="select"
    )
    deals = db.relationship(
        "Deal", back_populates="customer", cascade="all, delete-orphan", lazy="select"
    )
    interactions = db.relationship(
        "Interaction",
        back_populates="customer",
        cascade="all, delete-orphan",
        order_by="Interaction.interaction_date.desc()",
        lazy="select",
    )

    def to_dict(self, include_relations: bool = False) -> dict:
        data = {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "company": self.company,
            "address": self.address,
            "customer_type": self.customer_type,
            "registration_date": (
                self.registration_date.isoformat() if self.registration_date else None
            ),
            "assigned_employee_id": self.assigned_employee_id,
            "assigned_employee_name": (
                self.assigned_employee.full_name if self.assigned_employee else None
            ),
            "notes": self.notes,
            "lead_count": len(self.leads),
            "interaction_count": len(self.interactions),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_relations:
            data["leads"] = [lead.to_dict() for lead in self.leads]
            data["interactions"] = [i.to_dict() for i in self.interactions]
            data["deals"] = [d.to_dict() for d in self.deals]
        return data


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    lead_name = db.Column(db.String(160), nullable=False, index=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lead_source = db.Column(db.String(60), nullable=False, default="Website", index=True)
    engagement_score = db.Column(db.Float, nullable=False, default=50.0)
    previous_interactions = db.Column(db.Integer, nullable=False, default=0)
    previous_campaign_response = db.Column(
        db.String(40), nullable=False, default="Neutral"
    )
    assigned_employee_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status = db.Column(db.String(30), nullable=False, default="New", index=True)
    expected_deal_value = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    last_contacted_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    customer = db.relationship("Customer", back_populates="leads")
    assigned_employee = db.relationship("User", back_populates="assigned_leads")
    deal = db.relationship(
        "Deal",
        back_populates="lead",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="select",
    )
    interactions = db.relationship(
        "Interaction",
        back_populates="lead",
        order_by="Interaction.interaction_date.desc()",
        lazy="select",
    )
    followups = db.relationship(
        "Followup",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="Followup.due_date.asc()",
        lazy="select",
    )
    predictions = db.relationship(
        "Prediction",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="Prediction.predicted_at.desc()",
        lazy="select",
    )

    @property
    def latest_prediction(self):
        return self.predictions[0] if self.predictions else None

    def to_dict(self, include_relations: bool = False) -> dict:
        latest = self.latest_prediction
        data = {
            "id": self.id,
            "lead_name": self.lead_name,
            "customer_id": self.customer_id,
            "customer_name": self.customer.full_name if self.customer else None,
            "customer_company": self.customer.company if self.customer else None,
            "customer_type": self.customer.customer_type if self.customer else "SMB",
            "lead_source": self.lead_source,
            "engagement_score": round(float(self.engagement_score), 1),
            "previous_interactions": self.previous_interactions,
            "previous_campaign_response": self.previous_campaign_response,
            "assigned_employee_id": self.assigned_employee_id,
            "assigned_employee_name": (
                self.assigned_employee.full_name if self.assigned_employee else None
            ),
            "status": self.status,
            "expected_deal_value": float(self.expected_deal_value or 0),
            "last_contacted_at": (
                self.last_contacted_at.isoformat() if self.last_contacted_at else None
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "latest_prediction": latest.to_dict() if latest else None,
        }
        if include_relations:
            data["customer"] = self.customer.to_dict() if self.customer else None
            data["interactions"] = [i.to_dict() for i in self.interactions]
            data["followups"] = [f.to_dict() for f in self.followups]
            data["predictions"] = [p.to_dict() for p in self.predictions]
            data["deal"] = self.deal.to_dict() if self.deal else None
        return data


class Deal(db.Model):
    __tablename__ = "deals"

    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(
        db.Integer,
        db.ForeignKey("leads.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_employee_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    deal_title = db.Column(db.String(160), nullable=False)
    deal_value = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    stage = db.Column(db.String(30), nullable=False, default="Open", index=True)
    closed_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    lead = db.relationship("Lead", back_populates="deal")
    customer = db.relationship("Customer", back_populates="deals")
    assigned_employee = db.relationship("User", back_populates="deals")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "lead_id": self.lead_id,
            "customer_id": self.customer_id,
            "assigned_employee_id": self.assigned_employee_id,
            "deal_title": self.deal_title,
            "deal_value": float(self.deal_value or 0),
            "stage": self.stage,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Interaction(db.Model):
    __tablename__ = "interactions"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lead_id = db.Column(
        db.Integer, db.ForeignKey("leads.id", ondelete="SET NULL"), nullable=True, index=True
    )
    employee_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    interaction_type = db.Column(db.String(50), nullable=False, default="Call")
    summary = db.Column(db.Text, nullable=False)
    outcome = db.Column(db.String(60), nullable=False, default="Completed")
    interaction_date = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    customer = db.relationship("Customer", back_populates="interactions")
    lead = db.relationship("Lead", back_populates="interactions")
    employee = db.relationship("User", back_populates="interactions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "customer_name": self.customer.full_name if self.customer else None,
            "lead_id": self.lead_id,
            "lead_name": self.lead.lead_name if self.lead else None,
            "employee_id": self.employee_id,
            "employee_name": self.employee.full_name if self.employee else "System",
            "interaction_type": self.interaction_type,
            "summary": self.summary,
            "outcome": self.outcome,
            "interaction_date": (
                self.interaction_date.isoformat() if self.interaction_date else None
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Followup(db.Model):
    __tablename__ = "followups"

    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(
        db.Integer, db.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_employee_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title = db.Column(db.String(180), nullable=False)
    notes = db.Column(db.Text, nullable=False, default="")
    due_date = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    is_automated = db.Column(db.Boolean, nullable=False, default=False, index=True)
    automation_rule = db.Column(db.String(80), nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    lead = db.relationship("Lead", back_populates="followups")
    assigned_employee = db.relationship("User", back_populates="assigned_followups")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "lead_id": self.lead_id,
            "lead_name": self.lead.lead_name if self.lead else None,
            "lead_status": self.lead.status if self.lead else None,
            "customer_name": (
                self.lead.customer.full_name
                if self.lead and self.lead.customer
                else None
            ),
            "assigned_employee_id": self.assigned_employee_id,
            "assigned_employee_name": (
                self.assigned_employee.full_name if self.assigned_employee else None
            ),
            "title": self.title,
            "notes": self.notes,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "status": self.status,
            "is_automated": self.is_automated,
            "automation_rule": self.automation_rule,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(
        db.Integer, db.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    conversion_probability = db.Column(db.Float, nullable=False)
    priority = db.Column(db.String(30), nullable=False, index=True)
    model_name = db.Column(db.String(80), nullable=False)
    model_version = db.Column(db.String(40), nullable=False, default="1.0.0")
    threshold_config = db.Column(db.JSON, nullable=False, default=dict)
    feature_snapshot = db.Column(db.JSON, nullable=False, default=dict)
    disclaimer = db.Column(db.String(350), nullable=False)
    predicted_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    lead = db.relationship("Lead", back_populates="predictions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "lead_id": self.lead_id,
            "lead_name": self.lead.lead_name if self.lead else None,
            "customer_name": (
                self.lead.customer.full_name
                if self.lead and self.lead.customer
                else None
            ),
            "lead_status": self.lead.status if self.lead else None,
            "expected_deal_value": (
                float(self.lead.expected_deal_value or 0) if self.lead else 0.0
            ),
            "conversion_probability": round(float(self.conversion_probability), 2),
            "priority": self.priority,
            "model_name": self.model_name,
            "model_version": self.model_version,
            "threshold_config": self.threshold_config,
            "feature_snapshot": self.feature_snapshot,
            "disclaimer": self.disclaimer,
            "predicted_at": self.predicted_at.isoformat() if self.predicted_at else None,
        }
