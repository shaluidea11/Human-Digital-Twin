"""
Feature Flags API Router.

Exposes roadmap and feature flag management.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Dict, Any, Optional

from human_digital_twin.shared.feature_flags import (
    feature_manager, FeatureGate, Feature
)


router = APIRouter(prefix="/features", tags=["Feature Flags"])


@router.get("/roadmap")
async def get_roadmap() -> Dict[str, Any]:
    """
    Get feature roadmap.
    
    Returns features grouped by status.
    """
    return feature_manager.get_roadmap()


@router.get("/all")
async def get_all_features() -> Dict[str, Any]:
    """Get all feature flags."""
    return feature_manager.get_all_features()


@router.get("/ml")
async def get_ml_features() -> Dict[str, Any]:
    """Get ML upgrade features."""
    return {"ml_features": feature_manager.get_ml_features()}


@router.get("/genomics")
async def get_genomics_features() -> Dict[str, Any]:
    """Get genomics features."""
    return {"genomics_features": feature_manager.get_genomics_features()}


@router.get("/icu")
async def get_icu_features() -> Dict[str, Any]:
    """Get ICU mode features."""
    return {"icu_features": feature_manager.get_icu_features()}


@router.get("/{feature_key}")
async def get_feature(feature_key: str) -> Dict[str, Any]:
    """Get specific feature details."""
    feature = feature_manager.get_feature(feature_key)
    if not feature:
        raise HTTPException(404, f"Feature '{feature_key}' not found")
    return feature.to_dict()


@router.get("/{feature_key}/enabled")
async def check_feature_enabled(
    feature_key: str,
    user_gate: str = Query("everyone", description="User access level")
) -> Dict[str, Any]:
    """Check if feature is enabled for user."""
    try:
        gate = FeatureGate(user_gate)
    except ValueError:
        raise HTTPException(400, f"Invalid gate. Valid: {[g.value for g in FeatureGate]}")
    
    enabled = feature_manager.is_enabled(feature_key, gate)
    feature = feature_manager.get_feature(feature_key)
    
    return {
        "feature_key": feature_key,
        "enabled": enabled,
        "status": feature.status.value if feature else None,
        "gate_required": feature.gate.value if feature else None,
        "user_gate": user_gate
    }
