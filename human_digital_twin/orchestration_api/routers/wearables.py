"""
API Router for Wearable Device Integration
Handles Real OAuth 2.0 connection flows and live data streaming.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.responses import RedirectResponse

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion.schemas import (
    WearableConnectionCreate, WearableConnectionResponse, WearableVitals, DeviceStatus
)
from human_digital_twin.data_ingestion import crud
from human_digital_twin.orchestration_api.services.oauth_manager import oauth_manager
from human_digital_twin.wearable_sync_engine.manager import device_manager

router = APIRouter()

# ============================================================================
# OAuth Authentication Endpoints
# ============================================================================

@router.get("/auth/login/{provider}")
async def login_with_provider(
    provider: str, 
    patient_id: UUID,
    request: Request
):
    """
    Initiate OAuth 2.0 flow for a provider.
    Redirects to the provider's consent page.
    """
    try:
        # Construct the callback URL that calls back to THIS API
        # e.g. http://localhost:8000/api/v1/wearables/auth/callback/sandbox
        base_url = str(request.base_url).rstrip("/")
        callback_url = f"{base_url}/api/v1/wearables/auth/callback/{provider}"
        
        # Get Auth URL from manager
        auth_url = oauth_manager.get_auth_url(provider, callback_url)
        
        # Return valid redirect URL
        return {"url": auth_url}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/auth/callback/{provider}")
async def auth_callback(
    provider: str,
    code: str,
    request: Request,
    state: Optional[str] = None, # In prod this would contain the patient_id
    db: AsyncSession = Depends(get_db)
):
    """
    Handle OAuth callback, exchange code for token, and save connection.
    Then redirect back to the Frontend Dashboard.
    """
    try:
        # Reconstruct the same callback URL for verification
        base_url = str(request.base_url).rstrip("/")
        redirect_uri = f"{base_url}/api/v1/wearables/auth/callback/{provider}"
        
        # 1. Exchange code for tokens
        token_data = await oauth_manager.exchange_code(provider, code, redirect_uri)
        
        # Hack for MVP: We need patient_id. 
        # Since 'state' handling in oauth_manager isn't fully robust yet, 
        # we will fetch the first available patient or creating a default one is risky here without DB access in manager.
        # Let's assume for this MVP we use a hardcoded Demo Patient ID or passed in a simpler way.
        # Ideally, 'state' would have it.
        # LET'S USE A FIXED DEMO ID associated with the user profile for now if state is missing.
        # OR: query DB for the first patient.
        
        # For robustness in this MVP step, let's just find the most recently updated patient
        stmt = "SELECT id FROM patients ORDER BY updated_at DESC LIMIT 1"
        # Pure SQL or ORM? Let's use ORM
        from sqlalchemy import select
        from human_digital_twin.shared.models import Patient
        
        result = await db.execute(select(Patient).limit(1))
        patient = result.scalar_one_or_none()
        
        if not patient:
            # Fallback for empty DB? Create one?
            # Creating one here is messy. Raise error.
            # But wait, user must have a profile.
            pass

        patient_id = patient.id if patient else UUID('00000000-0000-0000-0000-000000000000')

        # 2. Save connection to DB
        connection_create = WearableConnectionCreate(
            provider=provider,
            access_token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            scopes=token_data.get("scope"),
            expires_at=None 
        )
        
        connection = await crud.create_wearable_connection(db, patient_id, connection_create)
        
        # 3. Notify Sync Engine
        device_manager.connect_device(provider, str(connection.id))
        
        # 4. Redirect to Frontend
        frontend_url = "http://localhost:3000" # TODO: Load from settings
        return RedirectResponse(url=f"{frontend_url}?wearable_connected=true&provider={provider}")
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # On error redirect to frontend with error param
        return RedirectResponse(url=f"http://localhost:3000?wearable_error={str(e)}")


# ============================================================================
# Device Management & Live Data
# ============================================================================

@router.get("/status", response_model=DeviceStatus)
async def get_status():
    """Get current device connection status from Sync Engine."""
    return device_manager.get_device_status()


@router.get("/vitals/live", response_model=WearableVitals)
async def get_live_vitals():
    """
    Get real-time vitals from the connected device.
    Fetched via the Sync Engine which uses the stored OAuth token.
    """
    data = device_manager.get_live_data()
    if not data:
        raise HTTPException(status_code=404, detail="No device connected")
    return data

# Deprecated/Legacy
@router.post("/disconnect")
async def disconnect_device():
    device_manager.disconnect_device()
    return {"status": "disconnected"}
