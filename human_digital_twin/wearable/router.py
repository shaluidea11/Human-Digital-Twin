import logging
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from ..shared.database import get_db
from ..shared.models import WearableConnection, VitalsStream, Patient
from .schemas import GoogleAuthURL, WearableStatus, VitalsDataPoint, VitalsHistoryResponse
from .oauth import GoogleOAuthService

router = APIRouter(tags=["Wearable Integration"])
oauth_router = APIRouter()
logger = logging.getLogger(__name__)

# OAUTH ENDPOINTS

@router.get("/auth/google", response_model=GoogleAuthURL)
async def google_login_url():
    """Get the Google OAuth 2.0 consent URL."""
    service = GoogleOAuthService()
    return GoogleAuthURL(url=service.get_auth_url())

@oauth_router.get("/google/callback")
async def google_callback(code: str, state: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    """Handle Google OAuth callback code."""
    service = GoogleOAuthService()
    try:
        token_data = await service.exchange_code(code)
    except Exception as e:
        logger.error(f"Token exchange failed: {e}")
        raise HTTPException(status_code=400, detail="Token exchange failed")

    # MVP Hack: Get first patient or create default
    result = await db.execute(select(Patient))
    patient = result.scalar_one_or_none()
    if not patient:
        patient = Patient(
            first_name="Default", last_name="User",
            date_of_birth=datetime(1990, 1, 1)
        )
        db.add(patient)
        await db.commit()
        await db.refresh(patient)
    
    # Upsert connection
    result = await db.execute(select(WearableConnection).where(
        WearableConnection.patient_id == patient.id,
        WearableConnection.provider == 'google'
    ))
    conn = result.scalar_one_or_none()
    
    if not conn:
        conn = WearableConnection(
            patient_id=patient.id,
            provider='google'
        )
        db.add(conn)
    
    conn.access_token = token_data['access_token']
    conn.refresh_token = token_data.get('refresh_token', conn.refresh_token)
    conn.expires_at = datetime.utcnow() + timedelta(seconds=token_data['expires_in'])
    conn.scopes = token_data.get('scope', '')
    conn.is_active = True
    
    await db.commit()
    
    # Redirect back to frontend dashboard
    return RedirectResponse("http://localhost:3000/dashboard?wearable_connected=true")

# DATA ENDPOINTS

@router.get("/status", response_model=WearableStatus)
async def get_wearable_status(db: AsyncSession = Depends(get_db)):
    """Get connection status for the current user."""
    result = await db.execute(select(Patient))
    patient = result.scalar_one_or_none()
    if not patient:
        return WearableStatus(is_connected=False, provider="none")
        
    result = await db.execute(select(WearableConnection).where(
        WearableConnection.patient_id == patient.id,
        WearableConnection.provider == 'google',
        WearableConnection.is_active == True
    ))
    conn = result.scalar_one_or_none()
    
    if conn:
        return WearableStatus(
            is_connected=True, 
            provider="google",
            last_sync=conn.last_sync_at
        )
    return WearableStatus(is_connected=False, provider="none")

@router.get("/vitals/history", response_model=VitalsHistoryResponse)
async def get_vitals_history(
    hours: int = 24,
    db: AsyncSession = Depends(get_db)
):
    """Get historical high-frequency data."""
    result = await db.execute(select(Patient))
    patient = result.scalar_one_or_none()
    if not patient:
        return VitalsHistoryResponse(data=[])

    cutoff = datetime.utcnow() - timedelta(hours=hours)
    
    result = await db.execute(
        select(VitalsStream)
        .where(
            VitalsStream.patient_id == patient.id,
            VitalsStream.time >= cutoff
        )
        .order_by(desc(VitalsStream.time))
    )
    streams = result.scalars().all()
    
    return VitalsHistoryResponse(data=streams)

# WEBSOCKET
@router.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        from ..shared.database import AsyncSessionLocal
        while True:
            async with AsyncSessionLocal() as db:
                result = await db.execute(select(Patient))
                patient = result.scalar_one_or_none()
                if patient:
                    result = await db.execute(
                        select(VitalsStream)
                        .where(VitalsStream.patient_id == patient.id)
                        .order_by(desc(VitalsStream.time))
                        .limit(1)
                    )
                    latest = result.scalar_one_or_none()
                    if latest:
                        await websocket.send_json({
                            "heart_rate": latest.heart_rate,
                            "steps": latest.steps,
                            "calories": float(latest.calories) if latest.calories else 0,
                            "time": latest.time.isoformat()
                        })
            
            await asyncio.sleep(1)
    except Exception as e:
        logger.warning(f"WS disconnect: {e}")
