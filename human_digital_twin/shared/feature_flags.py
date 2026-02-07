"""
Roadmap-as-Code: Feature Flags.

Controls future capabilities that are ready but gated.

Feature flags enable:
- Gradual rollout
- A/B testing
- Customer-specific features
- Safety controls for advanced features
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from enum import Enum
from datetime import datetime
import os


class FeatureStatus(str, Enum):
    """Feature lifecycle status."""
    PLANNED = "planned"           # On roadmap, not started
    IN_DEVELOPMENT = "in_development"  # Being built
    ALPHA = "alpha"               # Internal testing
    BETA = "beta"                 # Limited external testing
    GA = "ga"                     # Generally available
    DEPRECATED = "deprecated"     # Being phased out


class FeatureGate(str, Enum):
    """Gate conditions for feature access."""
    EVERYONE = "everyone"               # All users
    STAFF = "staff"                     # Internal users only
    BETA_TESTERS = "beta_testers"       # Enrolled beta testers
    ENTERPRISE = "enterprise"           # Enterprise customers
    PILOT_PARTNERS = "pilot_partners"   # Pilot program partners
    RESEARCH = "research"               # Research institutions
    DISABLED = "disabled"               # No access


@dataclass
class Feature:
    """A feature flag definition."""
    key: str
    name: str
    description: str
    status: FeatureStatus
    gate: FeatureGate
    
    # Dependencies
    requires_features: List[str] = field(default_factory=list)
    requires_data: List[str] = field(default_factory=list)
    
    # Rollout tracking
    rollout_percent: int = 0  # 0-100
    target_ga_date: Optional[str] = None
    
    # Safety controls
    requires_review: bool = False
    max_daily_uses: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "gate": self.gate.value,
            "rollout_percent": self.rollout_percent,
            "target_ga_date": self.target_ga_date,
            "requires": {
                "features": self.requires_features,
                "data": self.requires_data
            },
            "safety": {
                "requires_review": self.requires_review,
                "max_daily_uses": self.max_daily_uses
            }
        }


# ============================================================================
# FEATURE FLAG DEFINITIONS
# ============================================================================

FEATURE_FLAGS: Dict[str, Feature] = {
    
    # =========================================================================
    # ML UPGRADE FLAGS
    # =========================================================================
    
    "ml_risk_prediction": Feature(
        key="ml_risk_prediction",
        name="ML-Based Risk Prediction",
        description="Replace rule-based risk scoring with trained ML models",
        status=FeatureStatus.PLANNED,
        gate=FeatureGate.DISABLED,
        requires_data=["training_dataset_10k_patients"],
        target_ga_date="2026-Q4",
        requires_review=True
    ),
    
    "ml_drug_interaction": Feature(
        key="ml_drug_interaction",
        name="ML Drug Interaction Discovery",
        description="Discover novel drug interactions from patient data",
        status=FeatureStatus.PLANNED,
        gate=FeatureGate.DISABLED,
        requires_features=["ml_risk_prediction"],
        requires_data=["adverse_event_dataset"],
        target_ga_date="2027-Q1"
    ),
    
    "ml_treatment_recommendation": Feature(
        key="ml_treatment_recommendation",
        name="ML Treatment Recommendations",
        description="Suggest treatment modifications based on outcomes data",
        status=FeatureStatus.PLANNED,
        gate=FeatureGate.DISABLED,
        requires_features=["ml_risk_prediction", "ml_drug_interaction"],
        requires_data=["treatment_outcomes_dataset"],
        target_ga_date="2027-Q2",
        requires_review=True
    ),
    
    # =========================================================================
    # GENOMICS FLAGS
    # =========================================================================
    
    "genomics_basic": Feature(
        key="genomics_basic",
        name="Basic Pharmacogenomics",
        description="Adjust drug dosing based on common PGx variants",
        status=FeatureStatus.IN_DEVELOPMENT,
        gate=FeatureGate.RESEARCH,
        requires_data=["patient_pgx_panel"],
        target_ga_date="2026-Q3"
    ),
    
    "genomics_cyp450": Feature(
        key="genomics_cyp450",
        name="CYP450 Metabolizer Status",
        description="Account for CYP450 enzyme variants in drug metabolism",
        status=FeatureStatus.IN_DEVELOPMENT,
        gate=FeatureGate.RESEARCH,
        requires_features=["genomics_basic"],
        requires_data=["cyp450_genotype"],
        target_ga_date="2026-Q3"
    ),
    
    "genomics_full_wgs": Feature(
        key="genomics_full_wgs",
        name="Full Genome Integration",
        description="Incorporate whole genome sequencing data",
        status=FeatureStatus.PLANNED,
        gate=FeatureGate.DISABLED,
        requires_features=["genomics_basic", "genomics_cyp450"],
        requires_data=["wgs_data"],
        target_ga_date="2027-Q4"
    ),
    
    # =========================================================================
    # ICU MODE FLAGS
    # =========================================================================
    
    "icu_mode": Feature(
        key="icu_mode",
        name="ICU Real-Time Mode",
        description="Real-time simulation with live vitals integration",
        status=FeatureStatus.ALPHA,
        gate=FeatureGate.PILOT_PARTNERS,
        requires_data=["real_time_vitals_stream"],
        target_ga_date="2026-Q4",
        max_daily_uses=100  # Safety limit during alpha
    ),
    
    "icu_hemodynamic": Feature(
        key="icu_hemodynamic",
        name="ICU Hemodynamic Modeling",
        description="Advanced cardiovascular simulation for critical care",
        status=FeatureStatus.PLANNED,
        gate=FeatureGate.DISABLED,
        requires_features=["icu_mode"],
        requires_data=["arterial_line_data", "cvp_data"],
        target_ga_date="2027-Q1"
    ),
    
    "icu_ventilator": Feature(
        key="icu_ventilator",
        name="ICU Ventilator Integration",
        description="Model respiratory mechanics and ventilator settings",
        status=FeatureStatus.PLANNED,
        gate=FeatureGate.DISABLED,
        requires_features=["icu_mode"],
        requires_data=["ventilator_settings", "abg_data"],
        target_ga_date="2027-Q2"
    ),
    
    # =========================================================================
    # CORE ENHANCEMENT FLAGS
    # =========================================================================
    
    "cohort_simulation": Feature(
        key="cohort_simulation",
        name="Cohort Simulation",
        description="Run parallel simulations on patient populations",
        status=FeatureStatus.GA,
        gate=FeatureGate.EVERYONE,
        rollout_percent=100
    ),
    
    "wearable_integration": Feature(
        key="wearable_integration",
        name="Wearable Device Integration",
        description="Incorporate data from wearable devices",
        status=FeatureStatus.BETA,
        gate=FeatureGate.BETA_TESTERS,
        rollout_percent=30
    ),
    
    "multi_tenant": Feature(
        key="multi_tenant",
        name="Multi-Tenant Support",
        description="Support for multiple organizations",
        status=FeatureStatus.BETA,
        gate=FeatureGate.ENTERPRISE,
        rollout_percent=50
    ),
}


class FeatureFlagManager:
    """
    Manages feature flag evaluation.
    
    Checks if a feature is enabled for a given context.
    """
    
    def __init__(self, features: Optional[Dict[str, Feature]] = None):
        self.features = features or FEATURE_FLAGS
        
        # Override flags from environment
        self._load_env_overrides()
    
    def _load_env_overrides(self):
        """Load feature flag overrides from environment variables."""
        for key in self.features:
            env_key = f"FEATURE_{key.upper()}"
            env_value = os.getenv(env_key)
            if env_value is not None:
                if env_value.lower() == "enabled":
                    self.features[key].gate = FeatureGate.EVERYONE
                elif env_value.lower() == "disabled":
                    self.features[key].gate = FeatureGate.DISABLED
    
    def is_enabled(
        self,
        feature_key: str,
        user_gate: FeatureGate = FeatureGate.EVERYONE,
        user_id: Optional[str] = None
    ) -> bool:
        """
        Check if a feature is enabled.
        
        Args:
            feature_key: Feature flag key
            user_gate: User's access level
            user_id: Optional user ID for rollout %
            
        Returns:
            True if feature is accessible
        """
        feature = self.features.get(feature_key)
        if not feature:
            return False
        
        # Check if disabled
        if feature.gate == FeatureGate.DISABLED:
            return False
        
        # Check gate access
        if not self._has_gate_access(feature.gate, user_gate):
            return False
        
        # Check rollout percentage
        if feature.rollout_percent < 100:
            if user_id:
                # Hash user_id for consistent rollout
                hash_val = hash(f"{feature_key}:{user_id}") % 100
                return hash_val < feature.rollout_percent
            return False
        
        # Check dependencies
        for dep in feature.requires_features:
            if not self.is_enabled(dep, user_gate, user_id):
                return False
        
        return True
    
    def _has_gate_access(
        self,
        required: FeatureGate,
        user_gate: FeatureGate
    ) -> bool:
        """Check if user gate has access to required gate."""
        # Gate hierarchy: EVERYONE < BETA < ENTERPRISE < PILOT < RESEARCH < STAFF
        hierarchy = {
            FeatureGate.EVERYONE: 0,
            FeatureGate.BETA_TESTERS: 1,
            FeatureGate.ENTERPRISE: 2,
            FeatureGate.PILOT_PARTNERS: 3,
            FeatureGate.RESEARCH: 4,
            FeatureGate.STAFF: 5,
        }
        
        if required == FeatureGate.EVERYONE:
            return True
        
        return hierarchy.get(user_gate, 0) >= hierarchy.get(required, 99)
    
    def get_feature(self, feature_key: str) -> Optional[Feature]:
        """Get feature by key."""
        return self.features.get(feature_key)
    
    def get_all_features(self) -> Dict[str, Any]:
        """Get all features as dict."""
        return {k: v.to_dict() for k, v in self.features.items()}
    
    def get_roadmap(self) -> Dict[str, Any]:
        """Get feature roadmap grouped by status."""
        roadmap = {
            "current": [],
            "upcoming": [],
            "planned": []
        }
        
        for feature in self.features.values():
            entry = {
                "key": feature.key,
                "name": feature.name,
                "description": feature.description,
                "target_date": feature.target_ga_date
            }
            
            if feature.status == FeatureStatus.GA:
                roadmap["current"].append(entry)
            elif feature.status in [FeatureStatus.ALPHA, FeatureStatus.BETA]:
                roadmap["upcoming"].append(entry)
            else:
                roadmap["planned"].append(entry)
        
        return roadmap
    
    def get_ml_features(self) -> List[Dict[str, Any]]:
        """Get ML-related features."""
        return [
            f.to_dict() for f in self.features.values()
            if f.key.startswith("ml_")
        ]
    
    def get_genomics_features(self) -> List[Dict[str, Any]]:
        """Get genomics-related features."""
        return [
            f.to_dict() for f in self.features.values()
            if f.key.startswith("genomics_")
        ]
    
    def get_icu_features(self) -> List[Dict[str, Any]]:
        """Get ICU-related features."""
        return [
            f.to_dict() for f in self.features.values()
            if f.key.startswith("icu_")
        ]


# Global instance
feature_manager = FeatureFlagManager()


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def is_feature_enabled(feature_key: str, user_gate: FeatureGate = FeatureGate.EVERYONE) -> bool:
    """Quick check if feature is enabled."""
    return feature_manager.is_enabled(feature_key, user_gate)


def require_feature(feature_key: str):
    """Decorator to require a feature flag."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if not is_feature_enabled(feature_key):
                raise FeatureDisabledError(f"Feature '{feature_key}' is not enabled")
            return func(*args, **kwargs)
        return wrapper
    return decorator


class FeatureDisabledError(Exception):
    """Raised when a disabled feature is accessed."""
    pass
