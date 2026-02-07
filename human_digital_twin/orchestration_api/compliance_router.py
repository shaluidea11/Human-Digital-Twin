"""
Compliance API Router.

Exposes compliance status for regulators and investors.
"""
from fastapi import APIRouter
from typing import Dict, Any

from human_digital_twin.compliance.scaffolding import (
    get_compliance_summary,
    DATA_RETENTION_POLICIES,
    AUDIT_LOG_SQL_SCHEMA,
    ADVERSE_EVENT_WORKFLOW
)


router = APIRouter(prefix="/compliance", tags=["Compliance"])


@router.get("/")
async def get_compliance_overview() -> Dict[str, Any]:
    """
    Get compliance infrastructure overview.
    
    For regulators and investors.
    """
    return get_compliance_summary()


@router.get("/audit-schema")
async def get_audit_schema() -> Dict[str, Any]:
    """Get audit log schema definition."""
    return {
        "status": "schema_defined",
        "sql_schema": AUDIT_LOG_SQL_SCHEMA,
        "note": "Ready for database implementation"
    }


@router.get("/retention-policies")
async def get_retention_policies() -> Dict[str, Any]:
    """Get data retention policies."""
    return {
        "status": "policies_drafted",
        "disclaimer": "TEMPLATE - Requires legal review before implementation",
        "policies": [p.to_dict() for p in DATA_RETENTION_POLICIES]
    }


@router.get("/adverse-events")
async def get_adverse_event_workflow() -> Dict[str, Any]:
    """Get adverse event workflow."""
    return {
        "status": "placeholder",
        "workflow": ADVERSE_EVENT_WORKFLOW,
        "note": "NOT for actual regulatory submission"
    }


@router.get("/investor-summary")
async def get_investor_compliance_summary() -> Dict[str, Any]:
    """Investor-friendly compliance summary."""
    summary = get_compliance_summary()
    
    return {
        "headline": summary["headline"],
        "key_points": [
            "HIPAA audit trail architecture defined",
            f"{len(DATA_RETENTION_POLICIES)} data retention policies drafted",
            "Adverse event workflow outlined",
            "Clear implementation pathway"
        ],
        "readiness": summary["regulatory_readiness"],
        "message": "Compliance infrastructure scales with business needs"
    }
