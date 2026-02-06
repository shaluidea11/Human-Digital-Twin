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
    supplements, interactions, reports, wearables
)
from .routers import ehr


from human_digital_twin.wearable.router import router as wearable_fit_router, oauth_router as wearable_oauth_router
from human_digital_twin.wearable.poller import poll_wearables
from human_digital_twin.simulation_orchestrator.router import router as simulation_router
from human_digital_twin.iril.router import router as iril_router
from human_digital_twin.unified_interaction_engine.router import router as uie_router
from human_digital_twin.simulation_mode.router import router as simulation_mode_router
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
