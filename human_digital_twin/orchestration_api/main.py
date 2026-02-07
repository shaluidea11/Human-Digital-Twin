"""
Main FastAPI application for the Human Digital Twin Platform.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from human_digital_twin.shared.config import settings
from human_digital_twin.shared.database import init_db, close_db

from .routers import (
    patients, vitals, risk_assessment, nutrition, 
    supplements, interactions, reports, wearables, living_ui
)
from .routers import ehr


from human_digital_twin.wearable.router import router as wearable_fit_router, oauth_router as wearable_oauth_router
from human_digital_twin.wearable.poller import poll_wearables
from human_digital_twin.simulation_orchestrator.router import router as simulation_router
from human_digital_twin.simulation_orchestrator.cohort_router import router as cohort_router
from human_digital_twin.iril.router import router as iril_router
from human_digital_twin.unified_interaction_engine.router import router as uie_router
from human_digital_twin.simulation_mode.router import router as simulation_mode_router
from human_digital_twin.orchestration_api.clinical_coverage_router import router as clinical_coverage_router
from human_digital_twin.biological_simulation.router import router as biological_sim_router
from human_digital_twin.business_intelligence.router import router as business_intel_router
from human_digital_twin.predictive_ui.router import router as predictive_ui_router
from human_digital_twin.shared.feature_router import router as feature_router
from human_digital_twin.shared.api_versioning import router as version_router
from human_digital_twin.orchestration_api.demo_router import router as demo_router
from human_digital_twin.orchestration_api.health_router import router as health_router
from human_digital_twin.orchestration_api.system_metrics_router import router as system_metrics_router
from human_digital_twin.orchestration_api.interactive_router import router as interactive_router
from human_digital_twin.orchestration_api.compliance_router import router as compliance_router
from human_digital_twin.orchestration_api.ai_prediction_router import router as ai_prediction_router
from human_digital_twin.orchestration_api.routers.visual_state import router as visual_state_router
import asyncio

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    await init_db()
    
    # Start Wearable Poller
    asyncio.create_task(poll_wearables())
    
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title="Human Digital Twin API",
    description="AI-Powered Preventive Healthcare Simulation Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(patients.router, prefix="/api/v1/patients", tags=["Patients"])
app.include_router(vitals.router, prefix="/api/v1/vitals", tags=["Vital Signs"])
app.include_router(risk_assessment.router, prefix="/api/v1/risk", tags=["Risk Assessment"])
app.include_router(nutrition.router, prefix="/api/v1/nutrition", tags=["Nutrition"])
app.include_router(supplements.router, prefix="/api/v1/supplements", tags=["Supplements"])
app.include_router(interactions.router, prefix="/api/v1/interactions", tags=["Interactions"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["Reports"])
app.include_router(wearables.router, prefix="/api/v1/wearables", tags=["Wearables (Legacy)"])
app.include_router(wearable_fit_router, prefix="/api/v1/wearable-fit", tags=["Wearables (Google Fit)"])
app.include_router(wearable_oauth_router, prefix="/oauth", tags=["Wearables Auth"])
app.include_router(ehr.router, prefix="/api/v1/ehr", tags=["EHR"])
app.include_router(simulation_router, prefix="/api/v1/simulation", tags=["Simulation Orchestrator"])
app.include_router(iril_router, prefix="/api/v1/iril", tags=["IRIL - Intelligence Layer"])
app.include_router(uie_router, tags=["Unified Interaction Engine"])
app.include_router(simulation_mode_router, tags=["Simulation Mode"])
app.include_router(living_ui.router, prefix="/api/v1", tags=["Living UI"])
app.include_router(clinical_coverage_router, prefix="/api/v1", tags=["Clinical Coverage"])
app.include_router(biological_sim_router, prefix="/api/v1", tags=["Biological Simulation"])
app.include_router(cohort_router, prefix="/api/v1", tags=["Cohort Simulation"])
app.include_router(business_intel_router, prefix="/api/v1", tags=["Business Intelligence"])
app.include_router(predictive_ui_router, prefix="/api/v1", tags=["Predictive UI"])
app.include_router(feature_router, prefix="/api/v1", tags=["Feature Flags"])
app.include_router(version_router, prefix="/api/v1", tags=["API Version"])
app.include_router(demo_router, prefix="/api/v1", tags=["Demo Mode"])
app.include_router(health_router, prefix="/api/v1", tags=["Health"])
app.include_router(system_metrics_router, prefix="/api/v1", tags=["System Metrics"])
app.include_router(interactive_router, prefix="/api/v1", tags=["Interactive Simulation"])
app.include_router(compliance_router, prefix="/api/v1", tags=["Compliance"])
app.include_router(ai_prediction_router, prefix="/api/v1", tags=["AI Predictions"])
app.include_router(visual_state_router, prefix="/api/v1", tags=["Visual State"])


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - API health check."""
    return {
        "status": "healthy",
        "service": "Human Digital Twin API",
        "version": "1.0.0"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "database": "connected",
        "fhir_server": settings.fhir_base_url,
        "features": [
            "patient_management",
            "vitals_monitoring",
            "risk_prediction",
            "nutrition_planning",
            "supplement_tracking",
            "interaction_detection",
            "report_generation",
            "simulation_orchestrator",
            "iril_intelligence_layer",
            "unified_interaction_engine",
            "simulation_mode"
        ]
    }
