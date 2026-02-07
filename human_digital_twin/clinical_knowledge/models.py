"""
Clinical Knowledge Database Models.

Database-driven entities for clinical knowledge abstraction.
RxNorm-normalized drug identifiers.
"""
from sqlalchemy import Column, String, Integer, Float, Boolean, Text, ForeignKey, Table, DateTime
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.ext.declarative import declarative_base
from typing import Optional, List
from datetime import datetime

Base = declarative_base()


# Association table for drug-drug interactions
drug_interaction_assoc = Table(
    'drug_interaction_associations',
    Base.metadata,
    Column('interaction_id', Integer, ForeignKey('interaction_rules.id'), primary_key=True),
    Column('drug_id', Integer, ForeignKey('drug_entities.id'), primary_key=True)
)


class DrugEntity(Base):
    """
    Database-driven drug entity with RxNorm normalization.
    
    NOTE: This is a SIMULATION entity, not a clinical reference.
    """
    __tablename__ = 'drug_entities'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Identifiers
    rxnorm_cui: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    generic_name: Mapped[str] = mapped_column(String(200))
    brand_names: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array
    
    # Classification
    drug_class: Mapped[str] = mapped_column(String(100))
    therapeutic_category: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    
    # Simulation parameters (ILLUSTRATIVE, NOT CLINICAL)
    half_life_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    bioavailability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    protein_binding: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Organ load (relative, 0-1)
    kidney_load: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    liver_load: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cardiac_effect: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # CYP450 metabolism (JSON array)
    cyp_substrate: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cyp_inhibitor: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cyp_inducer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Coverage status
    is_recognized: Mapped[bool] = mapped_column(Boolean, default=True)
    is_simulation_ready: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Reference
    reference_source: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            "rxnorm_cui": self.rxnorm_cui,
            "name": self.name,
            "generic_name": self.generic_name,
            "drug_class": self.drug_class,
            "is_recognized": self.is_recognized,
            "is_simulation_ready": self.is_simulation_ready,
            "disclaimer": "SIMULATION ENTITY - NOT A CLINICAL REFERENCE"
        }


class InteractionRule(Base):
    """
    Database-driven interaction rules.
    
    NOTE: These are SIMULATION rules, not clinical guidance.
    """
    __tablename__ = 'interaction_rules'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Interaction type
    interaction_type: Mapped[str] = mapped_column(String(50))  # drug-drug, drug-food, drug-condition
    
    # Involved entities (RxNorm CUIs or names)
    entity_1_rxnorm: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    entity_1_name: Mapped[str] = mapped_column(String(200))
    entity_2_rxnorm: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    entity_2_name: Mapped[str] = mapped_column(String(200))
    
    # Severity
    severity: Mapped[str] = mapped_column(String(20))  # major, moderate, minor
    severity_score: Mapped[float] = mapped_column(Float)  # 0-1
    
    # Clinical effect (for simulation)
    mechanism: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    clinical_effect: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Simulation parameters
    effect_onset_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    effect_magnitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Source
    evidence_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    reference_source: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            "interaction_type": self.interaction_type,
            "entities": [self.entity_1_name, self.entity_2_name],
            "rxnorm_cuis": [self.entity_1_rxnorm, self.entity_2_rxnorm],
            "severity": self.severity,
            "mechanism": self.mechanism,
            "clinical_effect": self.clinical_effect,
            "disclaimer": "SIMULATION RULE - NOT CLINICAL GUIDANCE"
        }


class FoodEntity(Base):
    """Food/supplement entities for interaction detection."""
    __tablename__ = 'food_entities'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(100))  # fruit, vegetable, supplement, etc.
    active_compounds: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_recognized: Mapped[bool] = mapped_column(Boolean, default=True)


class ClinicalCoverage(Base):
    """Track clinical knowledge coverage statistics."""
    __tablename__ = 'clinical_coverage_stats'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Drug coverage
    total_drugs_known: Mapped[int] = mapped_column(Integer)
    drugs_simulation_ready: Mapped[int] = mapped_column(Integer)
    top_200_coverage_percent: Mapped[float] = mapped_column(Float)
    
    # Interaction coverage
    total_interactions: Mapped[int] = mapped_column(Integer)
    drug_drug_interactions: Mapped[int] = mapped_column(Integer)
    drug_food_interactions: Mapped[int] = mapped_column(Integer)
    
    # Limitations
    known_limitations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
