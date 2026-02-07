"""
Clinical Coverage API Router.

Exposes clinical knowledge coverage statistics.

All outputs include simulation disclaimers.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Dict, List, Any, Optional

from human_digital_twin.clinical_knowledge.knowledge_base import (
    clinical_kb,
    SIMULATION_DISCLAIMER
)
from human_digital_twin.clinical_knowledge.top_200_drugs import (
    TOP_200_DRUGS,
    get_drugs_by_class,
    get_all_drug_classes
)


router = APIRouter(prefix="/clinical_coverage", tags=["Clinical Coverage"])


# ============================================================================
# Request Models
# ============================================================================

class DrugRecognitionRequest(BaseModel):
    """Request to recognize drugs."""
    drugs: List[str]


class InteractionCheckRequest(BaseModel):
    """Request to check interactions."""
    drugs: List[str]


# ============================================================================
# Coverage Endpoints
# ============================================================================

@router.get("/")
async def get_coverage_summary() -> Dict[str, Any]:
    """
    Get clinical knowledge coverage summary.
    
    Returns:
    - % drugs recognized (Top 200)
    - % interactions supported
    - Known limitations
    
    NOTE: This is a simulation, not a clinical recommendation.
    """
    stats = clinical_kb.get_coverage_stats()
    
    return {
        "summary": {
            "drugs_recognized_percent": stats["drug_coverage"]["top_200_coverage_percent"],
            "drugs_simulation_ready_percent": stats["drug_coverage"]["simulation_ready_percent"],
            "interaction_rules_count": stats["interaction_coverage"]["total_rules"],
            "major_interactions_covered": stats["interaction_coverage"]["major_interactions"]
        },
        "coverage_details": stats,
        "disclaimer": SIMULATION_DISCLAIMER
    }


@router.get("/limitations")
async def get_limitations() -> Dict[str, Any]:
    """
    Get known limitations of clinical knowledge.
    
    Transparent about what the system cannot do.
    """
    return clinical_kb.get_known_limitations()


@router.get("/drugs")
async def list_covered_drugs(
    drug_class: Optional[str] = Query(None, description="Filter by drug class")
) -> Dict[str, Any]:
    """
    List all covered drugs.
    
    Optionally filter by drug class.
    """
    if drug_class:
        drugs = get_drugs_by_class(drug_class)
        if not drugs:
            raise HTTPException(400, f"Unknown drug class: {drug_class}")
    else:
        drugs = TOP_200_DRUGS[:50]  # Return top 50 by default
    
    return {
        "count": len(drugs),
        "drugs": [
            {
                "rxnorm_cui": d["rxnorm_cui"],
                "name": d["name"],
                "generic": d["generic"],
                "class": d["class"],
                "rank": d["rank"]
            }
            for d in drugs
        ],
        "total_available": len(TOP_200_DRUGS),
        "disclaimer": SIMULATION_DISCLAIMER
    }


@router.get("/drugs/classes")
async def list_drug_classes() -> Dict[str, Any]:
    """List all drug classes with counts."""
    classes = get_all_drug_classes()
    class_counts = {}
    for drug in TOP_200_DRUGS:
        c = drug["class"]
        class_counts[c] = class_counts.get(c, 0) + 1
    
    return {
        "total_classes": len(classes),
        "classes": dict(sorted(class_counts.items(), key=lambda x: -x[1])),
        "disclaimer": SIMULATION_DISCLAIMER
    }


@router.post("/recognize")
async def recognize_drugs(request: DrugRecognitionRequest) -> Dict[str, Any]:
    """
    Recognize drugs from input list.
    
    Returns recognition rate and details for each drug.
    """
    return clinical_kb.recognize_drugs(request.drugs)


@router.get("/recognize/{drug_name}")
async def recognize_single_drug(drug_name: str) -> Dict[str, Any]:
    """Recognize a single drug by name or RxNorm CUI."""
    return clinical_kb.recognize_drug(drug_name)


@router.post("/interactions")
async def check_interactions(request: InteractionCheckRequest) -> Dict[str, Any]:
    """
    Check for interactions between drugs.
    
    Returns all known interactions in the drug list.
    """
    return clinical_kb.check_all_interactions(request.drugs)


@router.get("/interactions/{drug1}/{drug2}")
async def check_single_interaction(drug1: str, drug2: str) -> Dict[str, Any]:
    """Check for interaction between two specific drugs."""
    return clinical_kb.check_interaction(drug1, drug2)


@router.get("/stats")
async def get_detailed_stats() -> Dict[str, Any]:
    """
    Get detailed coverage statistics.
    
    For investor/technical due diligence.
    """
    stats = clinical_kb.get_coverage_stats()
    
    # Add investor-friendly metrics
    return {
        **stats,
        "investor_summary": {
            "headline": f"Top 200 prescribed drugs with {stats['interaction_coverage']['total_rules']} curated interaction rules",
            "coverage_type": "Recognition-level with selective simulation depth",
            "rxnorm_integrated": True,
            "transparency": "Full limitations disclosed"
        }
    }
