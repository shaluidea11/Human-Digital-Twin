"""
Multi-Tenant Data Models.

Every Twin belongs to:
- User (owner/creator)
- Organization (hospital, company)
- Project (study, pilot, trial)

Required for:
- Hospital deployments
- Pilot programs
- Virtual clinical trials
"""
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from sqlalchemy import (
    String, Integer, Boolean, DateTime, Text, ForeignKey, 
    UniqueConstraint, Index, Enum as SQLEnum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from human_digital_twin.shared.database import Base
import enum


# ============================================================================
# Enums
# ============================================================================

class OrganizationType(str, enum.Enum):
    """Types of organizations."""
    HOSPITAL = "hospital"
    CLINIC = "clinic"
    RESEARCH_INSTITUTION = "research_institution"
    PHARMACEUTICAL = "pharmaceutical"
    INSURANCE = "insurance"
    STARTUP = "startup"
    INDIVIDUAL = "individual"


class ProjectType(str, enum.Enum):
    """Types of projects/studies."""
    CLINICAL_PILOT = "clinical_pilot"
    RESEARCH_STUDY = "research_study"
    VIRTUAL_TRIAL = "virtual_trial"
    DEMO = "demo"
    INTERNAL_TEST = "internal_test"
    PRODUCTION = "production"


class ProjectStatus(str, enum.Enum):
    """Project lifecycle status."""
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class TwinStatus(str, enum.Enum):
    """Digital twin lifecycle status."""
    CREATED = "created"
    ACTIVE = "active"
    SIMULATION_ONLY = "simulation_only"
    ARCHIVED = "archived"


# ============================================================================
# Organization Model
# ============================================================================

class Organization(Base):
    """
    Top-level tenant: Hospital, Company, Research Institution.
    
    All twins, projects, and users belong to an organization.
    """
    __tablename__ = "organizations"
    __table_args__ = {"schema": "tenant"}
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    
    # Identity
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    org_type: Mapped[OrganizationType] = mapped_column(SQLEnum(OrganizationType), default=OrganizationType.STARTUP)
    
    # Contact
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Settings
    settings: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True, default=dict)
    
    # Limits
    max_twins: Mapped[int] = mapped_column(Integer, default=1000)
    max_projects: Mapped[int] = mapped_column(Integer, default=50)
    max_users: Mapped[int] = mapped_column(Integer, default=100)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    projects: Mapped[List["Project"]] = relationship("Project", back_populates="organization", lazy="selectin")
    users: Mapped[List["TenantUser"]] = relationship("TenantUser", back_populates="organization", lazy="selectin")


# ============================================================================
# Project / Study Model
# ============================================================================

class Project(Base):
    """
    A project or study within an organization.
    
    Examples:
    - Hospital pilot program
    - Clinical research study
    - Virtual clinical trial
    - Demo for investors
    """
    __tablename__ = "projects"
    __table_args__ = {"schema": "tenant"}
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenant.organizations.id"), nullable=False)
    
    # Identity
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    project_type: Mapped[ProjectType] = mapped_column(SQLEnum(ProjectType), default=ProjectType.DEMO)
    
    # Status
    status: Mapped[ProjectStatus] = mapped_column(SQLEnum(ProjectStatus), default=ProjectStatus.DRAFT)
    
    # Timeline
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Settings
    settings: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True, default=dict)
    
    # Limits
    max_twins: Mapped[int] = mapped_column(Integer, default=100)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="projects")
    twins: Mapped[List["DigitalTwin"]] = relationship("DigitalTwin", back_populates="project", lazy="selectin")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("organization_id", "slug", name="uq_project_org_slug"),
        {"schema": "tenant"}
    )


# ============================================================================
# User Model (Tenant-Aware)
# ============================================================================

class TenantUser(Base):
    """
    A user within a tenant context.
    
    Note: This may link to external auth (Keycloak) or be standalone.
    """
    __tablename__ = "users"
    __table_args__ = {"schema": "tenant"}
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenant.organizations.id"), nullable=False)
    
    # Identity
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # External auth link
    external_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Keycloak ID
    
    # Role within organization
    role: Mapped[str] = mapped_column(String(50), default="member")  # admin, researcher, viewer
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="users")
    owned_twins: Mapped[List["DigitalTwin"]] = relationship("DigitalTwin", back_populates="owner", lazy="selectin")


# ============================================================================
# Digital Twin Model (Tenant-Aware)
# ============================================================================

class DigitalTwin(Base):
    """
    A Digital Twin with full tenant context.
    
    Every twin belongs to:
    - Organization (required)
    - Project (required)
    - User/Owner (optional)
    """
    __tablename__ = "digital_twins"
    __table_args__ = (
        Index("ix_twin_org_project", "organization_id", "project_id"),
        {"schema": "tenant"}
    )
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    
    # Tenant context
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenant.organizations.id"), nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenant.projects.id"), nullable=False)
    owner_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("tenant.users.id"), nullable=True)
    
    # Identity
    external_patient_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # Link to Patient table
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Status
    status: Mapped[TwinStatus] = mapped_column(SQLEnum(TwinStatus), default=TwinStatus.CREATED)
    
    # Metadata
    metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True, default=dict)
    tags: Mapped[Optional[List[str]]] = mapped_column(JSONB, nullable=True, default=list)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_simulation_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", lazy="selectin")
    project: Mapped["Project"] = relationship("Project", back_populates="twins")
    owner: Mapped[Optional["TenantUser"]] = relationship("TenantUser", back_populates="owned_twins")


# ============================================================================
# Tenant Context for Request Scope
# ============================================================================

class TenantContext:
    """
    Request-scoped tenant context.
    
    Used to enforce tenant isolation in queries.
    """
    
    def __init__(
        self,
        organization_id: str,
        project_id: Optional[str] = None,
        user_id: Optional[str] = None
    ):
        self.organization_id = organization_id
        self.project_id = project_id
        self.user_id = user_id
    
    def to_dict(self) -> dict:
        return {
            "organization_id": self.organization_id,
            "project_id": self.project_id,
            "user_id": self.user_id
        }
