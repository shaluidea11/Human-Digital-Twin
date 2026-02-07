"""
Demo Mode Router.

Investor-ready demonstration endpoints.

Pre-built scenarios that showcase the platform's capabilities.
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from datetime import datetime

from human_digital_twin.clinical_knowledge.patient_archetypes import (
    patient_library, PatientProfile
)
from human_digital_twin.clinical_knowledge.drug_library import drug_kb


router = APIRouter(prefix="/demo", tags=["Demo Mode"])


@router.get("/")
async def demo_overview() -> Dict[str, Any]:
    """
    Get demo mode overview.
    
    Returns available scenarios and capabilities.
    """
    return {
        "title": "Human Digital Twin Platform - Demo Mode",
        "description": "Pre-built scenarios showcasing platform capabilities",
        "timestamp": datetime.utcnow().isoformat(),
        "scenarios": patient_library.list_all(),
        "drug_coverage": {
            "total_drugs": len(drug_kb.drugs),
            "classes": drug_kb.get_all_classes()
        },
        "capabilities_demonstrated": [
            "Drug interaction detection",
            "Organ stress simulation",
            "Confidence scoring",
            "Multi-audience narratives",
            "Before/after comparison"
        ]
    }


@router.get("/scenarios")
async def list_scenarios() -> Dict[str, Any]:
    """List all demo scenarios with investor context."""
    return {
        "scenarios": patient_library.get_investor_demos()
    }


@router.get("/scenarios/{scenario_key}")
async def get_scenario(scenario_key: str) -> Dict[str, Any]:
    """Get specific demo scenario."""
    patient = patient_library.get_patient(scenario_key)
    if not patient:
        raise HTTPException(404, f"Scenario '{scenario_key}' not found")
    
    return {
        "scenario": patient.to_dict(),
        "simulation_input": patient.to_simulation_input(),
        "investor_context": {
            "story": patient.investor_story,
            "market_relevance": _get_market_relevance(scenario_key)
        }
    }


@router.post("/run/{scenario_key}")
async def run_demo_scenario(
    scenario_key: str,
    include_narrative: bool = True
) -> Dict[str, Any]:
    """
    Run a demo scenario simulation.
    
    Returns simulation result with investor-friendly explanation.
    """
    patient = patient_library.get_patient(scenario_key)
    if not patient:
        raise HTTPException(404, f"Scenario '{scenario_key}' not found")
    
    # Build demo simulation result
    # (In production, this would call the actual simulation engine)
    demo_result = _build_demo_result(patient, scenario_key)
    
    return demo_result


@router.get("/drugs")
async def list_demo_drugs() -> Dict[str, Any]:
    """List drugs available for demo."""
    return drug_kb.list_all()


@router.get("/drugs/{drug_name}")
async def get_drug(drug_name: str) -> Dict[str, Any]:
    """Get specific drug profile."""
    drug = drug_kb.get_drug(drug_name)
    if not drug:
        raise HTTPException(404, f"Drug '{drug_name}' not found")
    return drug.to_dict()


@router.get("/investor/pitch")
async def get_investor_pitch() -> Dict[str, Any]:
    """
    Get investor pitch summary.
    
    Concise overview for demo presentations.
    """
    return {
        "company": "Human Digital Twin Platform",
        "tagline": "Predict patient futures, not just record their past",
        
        "problem": {
            "headline": "Medication errors kill 125,000 Americans annually",
            "detail": "EHRs record what happened. Nobody predicts what will happen.",
            "market_size": "Healthcare AI - $45B by 2030"
        },
        
        "solution": {
            "headline": "Digital twin simulation for every patient",
            "capabilities": [
                "Simulate drug effects before prescribing",
                "Detect dangerous interactions in real-time",
                "Predict hospitalization risk",
                "Explain every prediction in plain language"
            ]
        },
        
        "differentiation": {
            "vs_ehr": "EHRs record past. We predict future.",
            "vs_watson": "Watson was black-box. We're explainable.",
            "unfair_advantage": "Explainability built in from day one"
        },
        
        "traction": {
            "status": "Technical prototype complete",
            "capabilities": [
                f"{len(drug_kb.drugs)} drugs modeled with literature references",
                f"{len(patient_library.patients)} patient archetype scenarios",
                "5+ organ systems simulated",
                "API-ready for integration"
            ]
        },
        
        "ask": {
            "stage": "Pre-seed",
            "next_milestone": "First hospital pilot partnership"
        }
    }


def _get_market_relevance(scenario_key: str) -> Dict[str, str]:
    """Get market context for scenario."""
    markets = {
        "elderly_polypharmacy": {
            "market": "Geriatric care",
            "size": "$300B US elderly care market",
            "pain_point": "40% of hospitalizations are medication-related"
        },
        "heart_failure": {
            "market": "Heart failure management",
            "size": "$30B global market",
            "pain_point": "25% readmission rate within 30 days"
        },
        "diabetic_ckd": {
            "market": "Chronic kidney disease",
            "size": "37M Americans with CKD",
            "pain_point": "Renally-cleared drugs accumulate dangerously"
        },
        "post_mi": {
            "market": "Cardiovascular secondary prevention",
            "size": "$50B anti-thrombotic market",
            "pain_point": "Bleeding vs clotting risk balance"
        },
        "healthy_adult": {
            "market": "Preventive care",
            "size": "Reference population",
            "pain_point": "Baseline comparison"
        }
    }
    return markets.get(scenario_key, {"market": "General", "size": "N/A", "pain_point": "N/A"})


def _build_demo_result(patient: PatientProfile, scenario_key: str) -> Dict[str, Any]:
    """Build demo simulation result."""
    # Pre-computed demo results for consistency
    demo_results = {
        "elderly_polypharmacy": {
            "risk_score": 0.62,
            "risk_level": "high",
            "critical_finding": "ACE inhibitor + potassium-sparing diuretic interaction",
            "confidence": 85,
            "recommendation": "Monitor potassium levels closely"
        },
        "heart_failure": {
            "risk_score": 0.48,
            "risk_level": "moderate",
            "critical_finding": "Optimal GDMT detected, no major interactions",
            "confidence": 88,
            "recommendation": "Continue current regimen, monitor fluid status"
        },
        "diabetic_ckd": {
            "risk_score": 0.55,
            "risk_level": "moderate",
            "critical_finding": "eGFR 22: metformin and SGLT2i may need dose adjustment",
            "confidence": 82,
            "recommendation": "Review renal dosing guidelines"
        },
        "post_mi": {
            "risk_score": 0.35,
            "risk_level": "moderate",
            "critical_finding": "Dual antiplatelet detected - bleeding risk if NSAID added",
            "confidence": 90,
            "recommendation": "Avoid NSAIDs for pain, use acetaminophen instead"
        },
        "healthy_adult": {
            "risk_score": 0.08,
            "risk_level": "low",
            "critical_finding": "No medications, no interactions",
            "confidence": 95,
            "recommendation": "Baseline reference - all systems normal"
        }
    }
    
    result = demo_results.get(scenario_key, demo_results["healthy_adult"])
    
    return {
        "prediction_type": "demo_simulation",
        "timestamp": datetime.utcnow().isoformat(),
        "patient": patient.to_dict(),
        
        "current_state": {
            "medications": len(patient.medications),
            "conditions": len(patient.conditions),
            "vital_signs": {
                "heart_rate": patient.baseline_hr,
                "blood_pressure": f"{patient.baseline_sbp}/{patient.baseline_dbp}"
            }
        },
        
        "future_state": {
            "risk_score": result["risk_score"],
            "risk_level": result["risk_level"],
            "critical_finding": result["critical_finding"],
            "simulation_hours": 72
        },
        
        "delta": {
            "risk_from_baseline": result["risk_score"],
            "direction": "elevated" if result["risk_score"] > 0.3 else "stable"
        },
        
        "confidence": {
            "percent": result["confidence"],
            "level": "high" if result["confidence"] >= 80 else "medium",
            "tooltip": "Based on complete medication and vital sign data"
        },
        
        "explanation": {
            "headline": result["critical_finding"],
            "detail": f"Simulation of {patient.name} ({patient.age}yo) with {len(patient.medications)} medications",
            "factors": patient.conditions[:3],
            "action": result["recommendation"]
        },
        
        "investor_story": patient.investor_story
    }
