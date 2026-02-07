"""
Clinical Knowledge Database Models.

Data-driven clinical knowledge layer for drug information,
drug classes, organ impacts, and contraindications.
All rules are explainable and traceable to sources.
"""
import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, List

from sqlalchemy import (
    Boolean, DateTime, Enum as SQLEnum, ForeignKey, Integer,
    Numeric, String, Text, func, JSON, Uuid, Float, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


# ============================================================================
# Enums
# ============================================================================

class DrugClassCategory(str, Enum):
    """Pharmacological drug class categories."""
    CARDIOVASCULAR = "cardiovascular"
    METABOLIC = "metabolic"
    CNS = "cns"
    RESPIRATORY = "respiratory"
    GASTROINTESTINAL = "gastrointestinal"
    MUSCULOSKELETAL = "musculoskeletal"
    ANTIMICROBIAL = "antimicrobial"
    ENDOCRINE = "endocrine"
    IMMUNOLOGIC = "immunologic"
    HEMATOLOGIC = "hematologic"
    DERMATOLOGIC = "dermatologic"
    OPHTHALMIC = "ophthalmic"
    OTHER = "other"


class OrganSystem(str, Enum):
    """Major organ systems."""
    HEART = "heart"
    LIVER = "liver"
    KIDNEY = "kidney"
    LUNGS = "lungs"
    BRAIN = "brain"
    PANCREAS = "pancreas"
    STOMACH = "stomach"
    INTESTINES = "intestines"
    BONE_MARROW = "bone_marrow"
    THYROID = "thyroid"
    ADRENAL = "adrenal"
    SKIN = "skin"
    BLOOD = "blood"


class ImpactType(str, Enum):
    """Type of organ impact."""
    PROTECTIVE = "protective"
    NEUTRAL = "neutral"
    MILD_STRESS = "mild_stress"
    MODERATE_STRESS = "moderate_stress"
    SEVERE_STRESS = "severe_stress"
    TOXIC = "toxic"


class ContraindicationSeverity(str, Enum):
    """Severity of contraindication."""
    RELATIVE = "relative"  # Use with caution
    MODERATE = "moderate"  # Avoid if possible
    ABSOLUTE = "absolute"  # Never use together


class EvidenceLevel(str, Enum):
    """Level of clinical evidence."""
    A = "A"  # High-quality RCTs
    B = "B"  # Moderate-quality evidence
    C = "C"  # Low-quality evidence
    EXPERT = "expert"  # Expert consensus


# ============================================================================
# Drug Knowledge Models
# ============================================================================

class DrugClass(Base):
    """
    Pharmacological drug classes (e.g., ACE Inhibitors, Beta Blockers).
    Drugs are grouped by mechanism of action.
    """
    __tablename__ = "drug_classes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    category: Mapped[DrugClassCategory] = mapped_column(SQLEnum(DrugClassCategory))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Mechanism
    mechanism_of_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    primary_effect: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Citation
    source: Mapped[str] = mapped_column(String(500), default="Clinical Pharmacology Guidelines")
    evidence_level: Mapped[EvidenceLevel] = mapped_column(SQLEnum(EvidenceLevel), default=EvidenceLevel.B)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    drugs: Mapped[List["DrugKnowledge"]] = relationship(back_populates="drug_class")
    class_effects: Mapped[List["DrugClassEffect"]] = relationship(back_populates="drug_class")


class DrugKnowledge(Base):
    """
    Master drug database. Each drug is normalized to RxNorm concept.
    Replaces hardcoded Python dictionaries.
    """
    __tablename__ = "drug_knowledge"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Drug Identification (RxNorm normalized)
    rxcui: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    generic_name: Mapped[str] = mapped_column(String(200), nullable=False)
    brand_names: Mapped[Optional[List]] = mapped_column(JSON, nullable=True)

    # Classification
    drug_class_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("drug_classes.id", ondelete="SET NULL"), nullable=True
    )

    # Pharmacokinetics (ADMET)
    half_life_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    bioavailability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # 0.0 - 1.0
    protein_binding: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # 0.0 - 1.0
    volume_of_distribution: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # L/kg

    # Metabolism & Clearance
    primary_metabolism: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # hepatic, renal
    cyp_enzymes: Mapped[Optional[List]] = mapped_column(JSON, nullable=True)  # ["CYP3A4", "CYP2D6"]
    renal_clearance_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Therapeutic Range
    therapeutic_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    therapeutic_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    therapeutic_unit: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Common Indications
    indications: Mapped[Optional[List]] = mapped_column(JSON, nullable=True)

    # Safety
    black_box_warning: Mapped[bool] = mapped_column(Boolean, default=False)
    pregnancy_category: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # Source & Citation
    source: Mapped[str] = mapped_column(String(500), default="RxNorm/FDA")
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    drug_class: Mapped[Optional["DrugClass"]] = relationship(back_populates="drugs")
    organ_impacts: Mapped[List["OrganImpactProfile"]] = relationship(back_populates="drug")

    __table_args__ = (
        Index('ix_drug_knowledge_name_lower', func.lower(name)),
    )


class DrugClassEffect(Base):
    """
    Effects that apply to entire drug classes.
    E.g., "All ACE Inhibitors lower blood pressure".
    """
    __tablename__ = "drug_class_effects"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)

    drug_class_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("drug_classes.id", ondelete="CASCADE")
    )

    # Effect Definition
    biomarker_affected: Mapped[str] = mapped_column(String(100), nullable=False)  # bp_systolic, glucose
    effect_direction: Mapped[str] = mapped_column(String(20), nullable=False)  # increase, decrease
    effect_magnitude: Mapped[float] = mapped_column(Float, nullable=False)  # percentage change
    effect_unit: Mapped[str] = mapped_column(String(20), nullable=False)  # percent, absolute

    # Timing
    onset_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    peak_effect_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    duration_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Citation
    guideline_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence_level: Mapped[EvidenceLevel] = mapped_column(SQLEnum(EvidenceLevel))

    drug_class: Mapped["DrugClass"] = relationship(back_populates="class_effects")


class OrganImpactProfile(Base):
    """
    How a specific drug affects specific organs.
    E.g., "Metformin: Mild stress on Liver, Moderate stress on Kidney".
    """
    __tablename__ = "organ_impact_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)

    drug_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("drug_knowledge.id", ondelete="CASCADE")
    )
    organ_system: Mapped[OrganSystem] = mapped_column(SQLEnum(OrganSystem))
    impact_type: Mapped[ImpactType] = mapped_column(SQLEnum(ImpactType))

    # Impact Details
    impact_score: Mapped[float] = mapped_column(Float, default=0.0)  # -1.0 (protective) to 1.0 (toxic)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Conditions that worsen impact
    risk_factors: Mapped[Optional[List]] = mapped_column(JSON, nullable=True)  # ["renal_impairment", "age>65"]

    # Monitoring required
    recommended_monitoring: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    monitoring_frequency: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Citation
    source: Mapped[str] = mapped_column(String(500), default="FDA Drug Label")
    evidence_level: Mapped[EvidenceLevel] = mapped_column(SQLEnum(EvidenceLevel), default=EvidenceLevel.B)

    drug: Mapped["DrugKnowledge"] = relationship(back_populates="organ_impacts")


class Contraindication(Base):
    """
    Drug-Drug, Drug-Condition, and Drug-Class contraindications.
    Replaces hardcoded DRUG_DRUG_INTERACTIONS dictionary.
    """
    __tablename__ = "contraindications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Interaction Pair (can be drug RxCUI, drug class name, or condition)
    item1_type: Mapped[str] = mapped_column(String(20), nullable=False)  # drug, drug_class, condition
    item1_identifier: Mapped[str] = mapped_column(String(200), nullable=False)

    item2_type: Mapped[str] = mapped_column(String(20), nullable=False)
    item2_identifier: Mapped[str] = mapped_column(String(200), nullable=False)

    # Severity
    severity: Mapped[ContraindicationSeverity] = mapped_column(SQLEnum(ContraindicationSeverity))

    # Clinical Details
    mechanism: Mapped[str] = mapped_column(Text, nullable=False)
    clinical_effect: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)

    # Citation (critical for explainability)
    guideline_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence_level: Mapped[EvidenceLevel] = mapped_column(SQLEnum(EvidenceLevel))

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        Index('ix_contraindication_pair', 'item1_identifier', 'item2_identifier'),
    )


class DiseaseKnowledge(Base):
    """
    Disease/Condition database for clinical coverage tracking.
    """
    __tablename__ = "disease_knowledge"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Identification
    icd10_code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    snomed_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Affected Systems
    primary_organ: Mapped[Optional[OrganSystem]] = mapped_column(SQLEnum(OrganSystem), nullable=True)
    affected_organs: Mapped[Optional[List]] = mapped_column(JSON, nullable=True)

    # Risk Factors
    risk_factors: Mapped[Optional[List]] = mapped_column(JSON, nullable=True)

    # Source
    source: Mapped[str] = mapped_column(String(500), default="ICD-10")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ClinicalCoverage(Base):
    """
    Tracks clinical coverage metrics for transparency.
    Updated periodically to reflect database state.
    """
    __tablename__ = "clinical_coverage"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Snapshot timestamp
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Drug Coverage
    total_drugs: Mapped[int] = mapped_column(Integer, default=0)
    drugs_with_pk_data: Mapped[int] = mapped_column(Integer, default=0)  # Have pharmacokinetics
    drugs_with_organ_profiles: Mapped[int] = mapped_column(Integer, default=0)
    top_200_coverage_percent: Mapped[float] = mapped_column(Float, default=0.0)

    # Interaction Coverage
    total_contraindications: Mapped[int] = mapped_column(Integer, default=0)
    drug_drug_interactions: Mapped[int] = mapped_column(Integer, default=0)
    drug_condition_interactions: Mapped[int] = mapped_column(Integer, default=0)

    # Disease Coverage
    total_diseases: Mapped[int] = mapped_column(Integer, default=0)
    diseases_with_risk_models: Mapped[int] = mapped_column(Integer, default=0)

    # Drug Class Coverage
    total_drug_classes: Mapped[int] = mapped_column(Integer, default=0)
    classes_with_effects: Mapped[int] = mapped_column(Integer, default=0)
