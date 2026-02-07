"""
Interaction Engine Service - Modular drug, food, and supplement interaction detection.

Provides:
- Drug-drug interaction checking
- Drug-food interaction checking  
- Drug-condition contraindications
- ICU mode: severity-weighted scoring
- Cohort mode: batch processing

Design Principles:
- Modular: Each check is independent
- Readable: Clear method signatures and documentation
- Extensible: Easy to add new interaction types
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Set, Protocol
from enum import Enum
import uuid
import logging
from abc import ABC, abstractmethod

from .interaction_detector import (
    InteractionDetector,
    Interaction,
    InteractionType,
    InteractionSeverity,
)

# Initialize structured logger for audit compliance
logger = logging.getLogger("human_digital_twin.interaction_engine")


# =============================================================================
# Contraindication Database Interface (Regulator-Auditable)
# =============================================================================

class ContraindicationSource(ABC):
    """
    Abstract interface for contraindication data sources.
    
    Implementations should connect to:
    - FDA drug database
    - Institutional formulary
    - Clinical decision support systems
    
    This abstraction ensures:
    - Auditable data provenance
    - Versioned clinical rules
    - Regulatory compliance
    """
    
    @abstractmethod
    def lookup(self, drug: str, condition: str) -> Optional[Dict[str, Any]]:
        """
        Look up contraindication between drug and condition.
        
        Returns:
            Dict with severity, description, mechanism, recommendation, source_reference
            or None if no contraindication found
        """
        pass
    
    @abstractmethod
    def get_version(self) -> str:
        """Return version/timestamp of underlying database for audit."""
        pass


class DefaultContraindicationSource(ContraindicationSource):
    """
    Default implementation with common contraindications.
    
    WARNING: This is a REFERENCE implementation for development.
    Production deployments MUST use an institutional/FDA-approved source.
    
    Each entry includes:
    - source_reference: Citation for clinical validation
    - evidence_level: Strength of clinical evidence
    """
    
    VERSION = "reference-v1.0-2024"
    
    # Source: Clinical reference data - MUST be validated by clinical team
    CONTRAINDICATIONS = {
        ("metformin", "kidney disease"): {
            "severity": "contraindicated",
            "description": "Metformin is contraindicated in severe renal impairment (eGFR <30)",
            "mechanism": "Risk of lactic acidosis due to reduced drug clearance",
            "recommendation": "Consider alternative antidiabetic agent; consult endocrinology",
            "source_reference": "FDA Label: Metformin Hydrochloride; ADA Standards 2024",
            "evidence_level": "high",
        },
        ("nsaid", "gastric ulcer"): {
            "severity": "major",
            "description": "NSAIDs can worsen gastric ulcers and cause GI bleeding",
            "mechanism": "Inhibition of prostaglandin synthesis reduces mucosal protection",
            "recommendation": "Use alternative pain management or add gastroprotection (PPI)",
            "source_reference": "ACG Clinical Guideline: Peptic Ulcer Disease 2017",
            "evidence_level": "high",
        },
        ("beta blocker", "asthma"): {
            "severity": "major",
            "description": "Non-selective beta blockers may trigger bronchospasm in asthma",
            "mechanism": "Beta-2 receptor blockade causes bronchoconstriction",
            "recommendation": "Use cardioselective beta blocker (e.g., metoprolol) if necessary",
            "source_reference": "GINA Asthma Guidelines 2023; ACC/AHA Heart Failure Guidelines",
            "evidence_level": "high",
        },
        ("ace inhibitor", "pregnancy"): {
            "severity": "contraindicated",
            "description": "ACE inhibitors are contraindicated during pregnancy (Category D)",
            "mechanism": "Risk of fetal renal dysgenesis and developmental abnormalities",
            "recommendation": "Switch to pregnancy-safe antihypertensive (labetalol, nifedipine)",
            "source_reference": "ACOG Practice Bulletin: Chronic Hypertension in Pregnancy 2019",
            "evidence_level": "high",
        },
    }
    
    def lookup(self, drug: str, condition: str) -> Optional[Dict[str, Any]]:
        """Look up contraindication with audit logging."""
        drug_lower = drug.lower()
        condition_lower = condition.lower()
        
        for (d, c), info in self.CONTRAINDICATIONS.items():
            if d in drug_lower and c in condition_lower:
                logger.info(
                    "Contraindication lookup hit",
                    extra={
                        "drug": drug,
                        "condition": condition,
                        "severity": info["severity"],
                        "source_version": self.VERSION,
                    }
                )
                return {**info, "database_version": self.VERSION}
        
        return None
    
    def get_version(self) -> str:
        return self.VERSION


# =============================================================================
# Service Configuration
# =============================================================================

@dataclass
class InteractionEngineConfig:
    """
    Configuration for the Interaction Engine.
    
    Extensible for different operational modes.
    """
    # Severity thresholds
    minor_weight: float = 0.25
    moderate_weight: float = 0.5
    major_weight: float = 0.75
    contraindicated_weight: float = 1.0
    
    # ICU mode settings
    icu_mode: bool = False
    icu_severity_multiplier: float = 1.5  # More aggressive alerts in ICU
    
    # Cohort mode settings
    cohort_mode: bool = False
    max_batch_size: int = 100
    
    # Caching
    enable_cache: bool = True
    cache_ttl_seconds: int = 300


# =============================================================================
# Interaction Result Models
# =============================================================================

@dataclass
class InteractionCheck:
    """Result of a single interaction check."""
    check_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    interaction_type: InteractionType = InteractionType.DRUG_DRUG
    
    # Items checked
    item1: str = ""
    item2: str = ""
    
    # Result
    has_interaction: bool = False
    interaction: Optional[Interaction] = None
    
    # Metadata
    checked_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "check_id": self.check_id,
            "interaction_type": self.interaction_type.value,
            "item1": self.item1,
            "item2": self.item2,
            "has_interaction": self.has_interaction,
            "checked_at": self.checked_at.isoformat(),
        }
        if self.interaction:
            result["interaction"] = {
                "severity": self.interaction.severity.value,
                "description": self.interaction.description,
                "mechanism": self.interaction.mechanism,
                "recommendation": self.interaction.recommendation,
            }
        return result


@dataclass
class InteractionReport:
    """
    Complete interaction report for a patient or scenario.
    
    Aggregates all interaction checks with scoring.
    """
    report_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Input
    medications: List[str] = field(default_factory=list)
    foods: List[str] = field(default_factory=list)
    supplements: List[str] = field(default_factory=list)
    conditions: List[str] = field(default_factory=list)
    
    # Results
    interactions: List[Interaction] = field(default_factory=list)
    checks_performed: int = 0
    
    # Scoring
    risk_score: float = 0.0  # 0-1 aggregate risk
    max_severity: Optional[InteractionSeverity] = None
    
    # Categorized
    drug_drug: List[Interaction] = field(default_factory=list)
    drug_food: List[Interaction] = field(default_factory=list)
    drug_supplement: List[Interaction] = field(default_factory=list)
    contraindications: List[Interaction] = field(default_factory=list)
    
    # Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    icu_mode: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "medications": self.medications,
            "foods": self.foods,
            "supplements": self.supplements,
            "conditions": self.conditions,
            "checks_performed": self.checks_performed,
            "risk_score": round(self.risk_score, 3),
            "max_severity": self.max_severity.value if self.max_severity else None,
            "interaction_count": len(self.interactions),
            "by_category": {
                "drug_drug": len(self.drug_drug),
                "drug_food": len(self.drug_food),
                "drug_supplement": len(self.drug_supplement),
                "contraindications": len(self.contraindications),
            },
            "interactions": [
                {
                    "type": i.type.value,
                    "severity": i.severity.value,
                    "item1": i.item1,
                    "item2": i.item2,
                    "description": i.description,
                    "mechanism": i.mechanism,
                    "recommendation": i.recommendation,
                }
                for i in self.interactions
            ],
            "generated_at": self.generated_at.isoformat(),
            "icu_mode": self.icu_mode,
        }


# =============================================================================
# Interaction Engine Service
# =============================================================================

class InteractionEngineService:
    """
    Central service for interaction detection.
    
    Wraps InteractionDetector with:
    - Unified API
    - Risk scoring
    - ICU mode support
    - Cohort batch processing
    
    Usage:
        engine = InteractionEngineService()
        report = engine.check_all(
            medications=["warfarin", "aspirin"],
            foods=["grapefruit"],
            supplements=["vitamin E"]
        )
    """
    
    def __init__(
        self,
        config: Optional[InteractionEngineConfig] = None,
        contraindication_source: Optional[ContraindicationSource] = None,
    ):
        self.config = config or InteractionEngineConfig()
        self.detector = InteractionDetector()
        self._cache: Dict[str, Any] = {}
        
        # Pluggable contraindication source for clinical rules
        # Production: inject FDA-approved or institutional source
        self._contraindication_source = contraindication_source or DefaultContraindicationSource()
        
        logger.info(
            "InteractionEngineService initialized",
            extra={
                "icu_mode": self.config.icu_mode,
                "contraindication_source_version": self._contraindication_source.get_version(),
            }
        )
    
    # -------------------------------------------------------------------------
    # Primary Methods
    # -------------------------------------------------------------------------
    
    def check_all(
        self,
        medications: List[str],
        foods: Optional[List[str]] = None,
        supplements: Optional[List[str]] = None,
        conditions: Optional[List[str]] = None,
    ) -> InteractionReport:
        """
        Check all interactions for a given set of items.
        
        Args:
            medications: List of medication names
            foods: List of food items
            supplements: List of supplement names
            conditions: List of medical conditions (for contraindications)
        
        Returns:
            InteractionReport with all detected interactions
        """
        foods = foods or []
        supplements = supplements or []
        conditions = conditions or []
        
        report = InteractionReport(
            medications=medications,
            foods=foods,
            supplements=supplements,
            conditions=conditions,
            icu_mode=self.config.icu_mode,
        )
        
        all_interactions: List[Interaction] = []
        checks = 0
        
        # Drug-drug interactions
        for i, drug1 in enumerate(medications):
            for drug2 in medications[i+1:]:
                checks += 1
                interaction = self.check_drug_drug(drug1, drug2)
                if interaction:
                    all_interactions.append(interaction)
                    report.drug_drug.append(interaction)
        
        # Drug-food interactions
        for drug in medications:
            for food in foods:
                checks += 1
                interaction = self.check_drug_food(drug, food)
                if interaction:
                    all_interactions.append(interaction)
                    report.drug_food.append(interaction)
        
        # Drug-supplement interactions
        for drug in medications:
            for supplement in supplements:
                checks += 1
                interaction = self.check_drug_supplement(drug, supplement)
                if interaction:
                    all_interactions.append(interaction)
                    report.drug_supplement.append(interaction)
        
        # Drug-condition contraindications
        for drug in medications:
            for condition in conditions:
                checks += 1
                interaction = self.check_drug_condition(drug, condition)
                if interaction:
                    all_interactions.append(interaction)
                    report.contraindications.append(interaction)
        
        # Finalize report
        report.interactions = all_interactions
        report.checks_performed = checks
        report.risk_score = self._calculate_risk_score(all_interactions)
        report.max_severity = self._get_max_severity(all_interactions)
        
        return report
    
    def check_drug_drug(self, drug1: str, drug2: str) -> Optional[Interaction]:
        """
        Check for drug-drug interaction.
        
        Args:
            drug1: First drug name
            drug2: Second drug name
        
        Returns:
            Interaction if found, None otherwise
        """
        result = self.detector.check_drug_drug(drug1, drug2)
        if result:
            return Interaction(
                type=InteractionType.DRUG_DRUG,
                severity=InteractionSeverity(result["severity"]),
                item1=drug1,
                item2=drug2,
                description=result["description"],
                mechanism=result.get("mechanism", ""),
                recommendation=result.get("recommendation", ""),
            )
        return None
    
    def check_drug_food(self, drug: str, food: str) -> Optional[Interaction]:
        """
        Check for drug-food interaction.
        
        Args:
            drug: Drug name
            food: Food item
        
        Returns:
            Interaction if found, None otherwise
        """
        result = self.detector.check_drug_food(drug, food)
        if result:
            return Interaction(
                type=InteractionType.DRUG_FOOD,
                severity=InteractionSeverity(result["severity"]),
                item1=drug,
                item2=food,
                description=result["description"],
                mechanism=result.get("mechanism", ""),
                recommendation=result.get("recommendation", ""),
            )
        return None
    
    def check_drug_supplement(self, drug: str, supplement: str) -> Optional[Interaction]:
        """
        Check for drug-supplement interaction.
        
        Args:
            drug: Drug name
            supplement: Supplement name
        
        Returns:
            Interaction if found, None otherwise
        """
        result = self.detector.check_drug_supplement(drug, supplement)
        if result:
            return Interaction(
                type=InteractionType.DRUG_SUPPLEMENT,
                severity=InteractionSeverity(result["severity"]),
                item1=drug,
                item2=supplement,
                description=result["description"],
                mechanism=result.get("mechanism", ""),
                recommendation=result.get("recommendation", ""),
            )
        return None
    
    def check_drug_condition(self, drug: str, condition: str) -> Optional[Interaction]:
        """
        Check for drug-condition contraindication.
        
        Uses pluggable ContraindicationSource for clinical rules.
        All lookups are logged for audit compliance.
        
        Args:
            drug: Drug name
            condition: Medical condition
        
        Returns:
            Interaction (contraindication) if found, None otherwise
        """
        result = self._contraindication_source.lookup(drug, condition)
        
        if result:
            # Log for audit trail
            logger.info(
                "Drug-condition contraindication detected",
                extra={
                    "drug": drug,
                    "condition": condition,
                    "severity": result["severity"],
                    "source_reference": result.get("source_reference", "unknown"),
                    "database_version": result.get("database_version", "unknown"),
                }
            )
            
            return Interaction(
                type=InteractionType.DRUG_DRUG,  # Using as contraindication
                severity=InteractionSeverity(result["severity"]),
                item1=drug,
                item2=condition,
                description=result["description"],
                mechanism=result["mechanism"],
                recommendation=result["recommendation"],
            )
        
        return None
    
    # -------------------------------------------------------------------------
    # Batch Processing (Cohort Mode)
    # -------------------------------------------------------------------------
    
    def check_batch(
        self,
        patient_data: List[Dict[str, Any]],
    ) -> List[InteractionReport]:
        """
        Check interactions for multiple patients (cohort mode).
        
        Args:
            patient_data: List of dicts with keys:
                - patient_id
                - medications
                - foods (optional)
                - supplements (optional)
                - conditions (optional)
        
        Returns:
            List of InteractionReport for each patient
        """
        if len(patient_data) > self.config.max_batch_size:
            raise ValueError(
                f"Batch size {len(patient_data)} exceeds max {self.config.max_batch_size}"
            )
        
        reports = []
        for patient in patient_data:
            report = self.check_all(
                medications=patient.get("medications", []),
                foods=patient.get("foods"),
                supplements=patient.get("supplements"),
                conditions=patient.get("conditions"),
            )
            reports.append(report)
        
        return reports
    
    # -------------------------------------------------------------------------
    # ICU Mode
    # -------------------------------------------------------------------------
    
    def enable_icu_mode(self):
        """Enable ICU mode with heightened sensitivity."""
        self.config.icu_mode = True
    
    def disable_icu_mode(self):
        """Disable ICU mode."""
        self.config.icu_mode = False
    
    # -------------------------------------------------------------------------
    # Scoring
    # -------------------------------------------------------------------------
    
    def _calculate_risk_score(self, interactions: List[Interaction]) -> float:
        """
        Calculate aggregate risk score from interactions.
        
        Returns 0-1 score based on severity weights.
        """
        if not interactions:
            return 0.0
        
        severity_weights = {
            InteractionSeverity.MINOR: self.config.minor_weight,
            InteractionSeverity.MODERATE: self.config.moderate_weight,
            InteractionSeverity.MAJOR: self.config.major_weight,
            InteractionSeverity.CONTRAINDICATED: self.config.contraindicated_weight,
        }
        
        total_weight = sum(severity_weights.get(i.severity, 0.5) for i in interactions)
        
        # Normalize to 0-1 (cap at 1.0)
        score = min(1.0, total_weight / 3.0)
        
        # Apply ICU multiplier
        if self.config.icu_mode:
            score = min(1.0, score * self.config.icu_severity_multiplier)
        
        return score
    
    def _get_max_severity(self, interactions: List[Interaction]) -> Optional[InteractionSeverity]:
        """Get the maximum severity from a list of interactions."""
        if not interactions:
            return None
        
        severity_order = [
            InteractionSeverity.MINOR,
            InteractionSeverity.MODERATE,
            InteractionSeverity.MAJOR,
            InteractionSeverity.CONTRAINDICATED,
        ]
        
        max_idx = -1
        for interaction in interactions:
            try:
                idx = severity_order.index(interaction.severity)
                max_idx = max(max_idx, idx)
            except ValueError:
                pass
        
        return severity_order[max_idx] if max_idx >= 0 else None


# =============================================================================
# Factory Function
# =============================================================================

def create_interaction_engine(
    icu_mode: bool = False,
    cohort_mode: bool = False,
) -> InteractionEngineService:
    """
    Factory function to create configured InteractionEngineService.
    
    Args:
        icu_mode: Enable ICU mode with heightened sensitivity
        cohort_mode: Enable batch processing mode
    
    Returns:
        Configured InteractionEngineService
    """
    config = InteractionEngineConfig(
        icu_mode=icu_mode,
        cohort_mode=cohort_mode,
    )
    return InteractionEngineService(config)
