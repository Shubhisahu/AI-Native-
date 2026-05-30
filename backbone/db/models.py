import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from sqlalchemy import (
    String,
    ForeignKey,
    Float,
    Numeric,
    DateTime,
    Boolean,
    Text,
    Enum as SQLEnum,
    Index,
    func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

# --- Enums ---

class AccountStage(str, enum.Enum):
    prospect = "prospect"
    engaged = "engaged"
    opportunity = "opportunity"
    customer = "customer"
    churned = "churned"

class ContactSeniority(str, enum.Enum):
    entry = "entry"
    mid = "mid"
    senior = "senior"
    director = "director"
    vp = "vp"
    cxo = "cxo"

class ContactDepartment(str, enum.Enum):
    engineering = "engineering"
    product = "product"
    design = "design"
    sales = "sales"
    marketing = "marketing"
    finance = "finance"
    hr = "hr"
    operations = "operations"
    legal = "legal"
    other = "other"

class OpportunityStage(str, enum.Enum):
    discovery = "discovery"
    qualified = "qualified"
    proposal = "proposal"
    negotiation = "negotiation"
    closed_won = "closed_won"
    closed_lost = "closed_lost"

class SignalType(str, enum.Enum):
    web_visit = "web_visit"
    job_posting = "job_posting"
    funding = "funding"
    tech_install = "tech_install"
    review = "review"
    news = "news"
    custom = "custom"

class ActorType(str, enum.Enum):
    human = "human"
    agent = "agent"

class ActivityType(str, enum.Enum):
    email_sent = "email_sent"
    call_logged = "call_logged"
    meeting_booked = "meeting_booked"
    note = "note"
    outreach_generated = "outreach_generated"
    agent_action = "agent_action"

class TraceStatus(str, enum.Enum):
    running = "running"
    completed = "completed"
    failed = "failed"
    needs_review = "needs_review"

class AuthType(str, enum.Enum):
    oauth2 = "oauth2"
    api_key = "api_key"

class CredentialStatus(str, enum.Enum):
    connected = "connected"
    expired = "expired"
    error = "error"

# --- Models ---

class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    plan: Mapped[str] = mapped_column(String(50), default="free")
    settings: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())

    # Relationships
    icps: Mapped[List["ICP"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    accounts: Mapped[List["Account"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    contacts: Mapped[List["Contact"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    opportunities: Mapped[List["Opportunity"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    signals: Mapped[List["Signal"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    activities: Mapped[List["Activity"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    agent_traces: Mapped[List["AgentTrace"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    credentials: Mapped[List["IntegrationCredential"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")


class ICP(Base):
    __tablename__ = "icps"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    firmographics: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    # industry, headcount_min/max, revenue_min/max, geographies, technologies
    persona_titles: Mapped[dict] = mapped_column(JSONB, default=list, server_default='[]')
    # list of target job titles
    intent_signals: Mapped[dict] = mapped_column(JSONB, default=list, server_default='[]')
    # signal types and minimum strength thresholds
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="icps")
    accounts: Mapped[List["Account"]] = relationship(back_populates="icp")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[Optional[str]] = mapped_column(String(255))
    headcount: Mapped[Optional[int]] = mapped_column()
    revenue_range: Mapped[Optional[str]] = mapped_column(String(100))
    hq_country: Mapped[Optional[str]] = mapped_column(String(100))
    hq_city: Mapped[Optional[str]] = mapped_column(String(100))
    technologies: Mapped[dict] = mapped_column(JSONB, default=list, server_default='[]')
    icp_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("icps.id", ondelete="SET NULL"))
    icp_score: Mapped[Optional[float]] = mapped_column(Float)
    icp_score_reason: Mapped[Optional[str]] = mapped_column(Text)
    stage: Mapped[AccountStage] = mapped_column(SQLEnum(AccountStage), default=AccountStage.prospect, server_default='prospect')
    enriched_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    enrichment_source: Mapped[Optional[str]] = mapped_column(String(100))
    custom_fields: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="accounts")
    icp: Mapped[Optional["ICP"]] = relationship(back_populates="accounts")
    contacts: Mapped[List["Contact"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    opportunities: Mapped[List["Opportunity"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    signals: Mapped[List["Signal"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    activities: Mapped[List["Activity"]] = relationship(back_populates="account", cascade="all, delete-orphan")


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    title: Mapped[Optional[str]] = mapped_column(String(255))
    seniority: Mapped[Optional[ContactSeniority]] = mapped_column(SQLEnum(ContactSeniority))
    department: Mapped[Optional[ContactDepartment]] = mapped_column(SQLEnum(ContactDepartment))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500))
    twitter_handle: Mapped[Optional[str]] = mapped_column(String(100))
    enriched: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    enriched_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    enrichment_source: Mapped[Optional[str]] = mapped_column(String(100))
    persona_match: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    custom_fields: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="contacts")
    account: Mapped["Account"] = relationship(back_populates="contacts")
    activities: Mapped[List["Activity"]] = relationship(back_populates="contact")
    opportunities: Mapped[List["Opportunity"]] = relationship(back_populates="contact")


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    contact_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("contacts.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    stage: Mapped[OpportunityStage] = mapped_column(SQLEnum(OpportunityStage), default=OpportunityStage.discovery, server_default='discovery')
    arr: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal('0.00'), server_default='0.00')
    close_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    owner_id: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="opportunities")
    account: Mapped["Account"] = relationship(back_populates="opportunities")
    contact: Mapped[Optional["Contact"]] = relationship(back_populates="opportunities")


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    signal_type: Mapped[SignalType] = mapped_column(SQLEnum(SignalType), nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    strength: Mapped[float] = mapped_column(Float, default=0.0, server_default='0.0')
    raw_data: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    summary: Mapped[Optional[str]] = mapped_column(Text)
    captured_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="signals")
    account: Mapped["Account"] = relationship(back_populates="signals")


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    contact_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("contacts.id", ondelete="SET NULL"))
    actor_type: Mapped[ActorType] = mapped_column(SQLEnum(ActorType), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(255), nullable=False) # e.g. human user ID or agent ID
    activity_type: Mapped[ActivityType] = mapped_column(SQLEnum(ActivityType), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[Optional[str]] = mapped_column(Text)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, server_default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="activities")
    account: Mapped["Account"] = relationship(back_populates="activities")
    contact: Mapped[Optional["Contact"]] = relationship(back_populates="activities")


class AgentTrace(Base):
    __tablename__ = "agent_traces"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(255), nullable=False)
    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    trigger_input: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    steps: Mapped[dict] = mapped_column(JSONB, default=list, server_default='[]')
    # list of {step_number, reasoning, tool_name, tool_input, tool_output, timestamp, tokens_used}
    final_output: Mapped[dict] = mapped_column(JSONB, default=dict, server_default='{}')
    status: Mapped[TraceStatus] = mapped_column(SQLEnum(TraceStatus), default=TraceStatus.running, server_default='running')
    total_tokens: Mapped[int] = mapped_column(default=0, server_default='0')
    total_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, server_default='0.0')
    latency_ms: Mapped[int] = mapped_column(default=0, server_default='0')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="agent_traces")


class IntegrationCredential(Base):
    __tablename__ = "integration_credentials"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    auth_type: Mapped[AuthType] = mapped_column(SQLEnum(AuthType), nullable=False)
    access_token_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token_encrypted: Mapped[Optional[str]] = mapped_column(Text)
    token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    scopes: Mapped[dict] = mapped_column(JSONB, default=list, server_default='[]')
    status: Mapped[CredentialStatus] = mapped_column(SQLEnum(CredentialStatus), default=CredentialStatus.connected, server_default='connected')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="credentials")


# --- Multi-column Indexes ---
# Adding GIN indexes to accounts and contacts custom_fields columns for scalability
Index("idx_accounts_custom_fields_gin", Account.custom_fields, postgresql_using="gin")
Index("idx_contacts_custom_fields_gin", Contact.custom_fields, postgresql_using="gin")
