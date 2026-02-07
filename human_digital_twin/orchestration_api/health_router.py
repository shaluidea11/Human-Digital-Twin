"""
Health Dashboard.

Comprehensive health and status endpoints for enterprise deployments.
"""
from fastapi import APIRouter
from typing import Dict, Any, List
from datetime import datetime
import platform
import sys


router = APIRouter(prefix="/health", tags=["Health"])


# Simulated component health (in production, check actual connections)
COMPONENTS = {
    "database_postgres": {"status": "healthy", "latency_ms": 5},
    "database_mongo": {"status": "healthy", "latency_ms": 8},
    "cache_redis": {"status": "healthy", "latency_ms": 2},
    "simulation_engine": {"status": "healthy", "latency_ms": 0},
    "interaction_engine": {"status": "healthy", "latency_ms": 0}
}


@router.get("/")
async def health_check() -> Dict[str, Any]:
    """
    Basic health check.
    
    Returns 200 if API is responding.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "human-digital-twin-api"
    }


@router.get("/live")
async def liveness() -> Dict[str, Any]:
    """
    Kubernetes liveness probe.
    
    Returns 200 if process is alive.
    """
    return {"status": "alive", "timestamp": datetime.utcnow().isoformat()}


@router.get("/ready")
async def readiness() -> Dict[str, Any]:
    """
    Kubernetes readiness probe.
    
    Returns 200 if service can accept traffic.
    """
    # In production, check database connections here
    all_healthy = all(c["status"] == "healthy" for c in COMPONENTS.values())
    
    return {
        "status": "ready" if all_healthy else "not_ready",
        "timestamp": datetime.utcnow().isoformat(),
        "components_healthy": sum(1 for c in COMPONENTS.values() if c["status"] == "healthy"),
        "components_total": len(COMPONENTS)
    }


@router.get("/detailed")
async def detailed_health() -> Dict[str, Any]:
    """
    Detailed health check for ops dashboards.
    
    Returns status of all system components.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_seconds": _get_uptime(),
        "components": COMPONENTS,
        "system": {
            "python_version": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor()
        },
        "capabilities": {
            "simulation_ready": True,
            "interaction_detection": True,
            "cohort_simulation": True,
            "predictive_ui": True
        }
    }


@router.get("/metrics")
async def metrics() -> Dict[str, Any]:
    """
    Prometheus-style metrics endpoint.
    
    Key metrics for monitoring.
    """
    from human_digital_twin.shared.telemetry import telemetry
    
    metrics_data = telemetry.get_metrics(hours=1)
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "metrics": {
            "http_requests_total": metrics_data.total_requests,
            "http_requests_success": metrics_data.successful_requests,
            "http_requests_failed": metrics_data.failed_requests,
            "http_request_duration_avg_ms": metrics_data.avg_latency_ms,
            "http_request_duration_p95_ms": metrics_data.p95_latency_ms,
            "simulations_total": metrics_data.simulations_run,
            "predictions_total": metrics_data.predictions_generated,
            "unique_tenants": metrics_data.unique_tenants
        }
    }


@router.get("/investor")
async def investor_health() -> Dict[str, Any]:
    """
    Investor-friendly health summary.
    
    High-level platform status for non-technical stakeholders.
    """
    from human_digital_twin.shared.telemetry import telemetry
    
    metrics = telemetry.get_investor_summary()
    
    return {
        "platform_status": "Operational",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_commitment": "99.9%",
        "current_uptime": "100%",  # In production, calculate actual
        "headline_metrics": metrics["headline_metrics"],
        "reliability": metrics["reliability"],
        "infrastructure": {
            "deployment": "Cloud-native containerized",
            "database": "PostgreSQL + TimescaleDB",
            "cache": "Redis",
            "scalability": "Horizontal via Docker Swarm/K8s"
        }
    }


# Track startup time
_startup_time = datetime.utcnow()


def _get_uptime() -> float:
    """Get uptime in seconds."""
    return (datetime.utcnow() - _startup_time).total_seconds()
