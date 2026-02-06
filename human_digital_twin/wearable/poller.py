import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ..shared.database import AsyncSessionLocal
from ..shared.models import WearableConnection, VitalsStream
from .google_fit import GoogleFitClient

logger = logging.getLogger(__name__)

async def poll_wearables():
    """Background task to poll all connected wearables."""
    while True:
        try:
            logger.info("Starting wearable poll cycle...")
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(WearableConnection).where(
                        WearableConnection.is_active == True,
                        WearableConnection.provider == 'google'
                    )
                )
                connections = result.scalars().all()

                for conn in connections:
                    try:
                        client = GoogleFitClient(db, conn.patient_id)
                        await client.initialize()
                        
                        # Poll last 5 minutes just in case
                        end_time = datetime.utcnow()
                        start_time = end_time - timedelta(minutes=5)
                        
                        data_points = await client.fetch_aggregated_vitals(start_time, end_time)
                        
                        for point in data_points:
                            vitals = VitalsStream(
                                patient_id=conn.patient_id,
                                time=point['time'],
                                heart_rate=point['heart_rate'],
                                steps=point['steps'],
                                calories=point['calories'],
                                sleep_minutes=point['sleep_minutes'],
                                source='google_fit',
                                raw_data=point
                            )
                            db.add(vitals)
                        
                        conn.last_sync_at = datetime.utcnow()
                        await db.commit()
                        logger.info(f"Synced {len(data_points)} points for user {conn.patient_id}")
                        
                    except Exception as e:
                        logger.error(f"Failed to sync user {conn.patient_id}: {e}")
                        await db.rollback()

        except Exception as e:
            logger.error(f"Global poller error: {e}")
            
        await asyncio.sleep(60) # Poll every 60s
