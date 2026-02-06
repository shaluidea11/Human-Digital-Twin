import logging
import time
from datetime import datetime, timedelta
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..shared.models import WearableConnection, VitalsStream, VitalType
from ..shared.database import get_db
from .oauth import GoogleOAuthService

logger = logging.getLogger(__name__)

GOOGLE_FIT_AGGREGATE_URL = "https://www.googleapis.com/fitness/v1/users/me/dataset:aggregate"

class GoogleFitClient:
    def __init__(self, db: AsyncSession, user_id):
        self.db = db
        self.user_id = user_id
        self.oauth_service = GoogleOAuthService()
        self.connection = None # Load async

    async def initialize(self):
        """Asynchronously load the connection."""
        stmt = select(WearableConnection).where(
            WearableConnection.patient_id == self.user_id,
            WearableConnection.provider == 'google',
            WearableConnection.is_active == True
        )
        result = await self.db.execute(stmt)
        self.connection = result.scalar_one_or_none()

    async def _get_valid_token(self):
        if not self.connection:
            await self.initialize()
            
        if not self.connection:
            raise ValueError("No active Google Fit connection found")

        # Check expiry (add buffer)
        if self.connection.expires_at and self.connection.expires_at.timestamp() < time.time() + 60:
            logger.info(f"Token expired for user {self.user_id}, refreshing...")
            tokens = await self.oauth_service.refresh_access_token(self.connection.refresh_token)
            
            self.connection.access_token = tokens['access_token']
            self.connection.expires_at = datetime.utcnow() + timedelta(seconds=tokens['expires_in'])
            await self.db.commit()
            await self.db.refresh(self.connection)
            
        return self.connection.access_token

    async def fetch_aggregated_vitals(self, start_time: datetime, end_time: datetime):
        token = await self._get_valid_token()
        headers = {"Authorization": f"Bearer {token}"}
        
        # Convert to millis
        start_ms = int(start_time.timestamp() * 1000)
        end_ms = int(end_time.timestamp() * 1000)
        
        body = {
            "aggregateBy": [
                {"dataTypeName": "com.google.heart_rate.bpm"},
                {"dataTypeName": "com.google.step_count.delta"},
                {"dataTypeName": "com.google.calories.expended"},
                {"dataTypeName": "com.google.sleep.segment"}
            ],
            "bucketByTime": {"durationMillis": 60000}, # 1 minute buckets
            "startTimeMillis": start_ms,
            "endTimeMillis": end_ms
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(GOOGLE_FIT_AGGREGATE_URL, json=body, headers=headers)
            response.raise_for_status()
            return self._parse_response(response.json())

    def _parse_response(self, data: dict):
        parsed_data = []
        for bucket in data.get('bucket', []):
            start_ts = int(bucket['startTimeMillis']) / 1000
            timestamp = datetime.fromtimestamp(start_ts)
            
            # Initialize point
            point = {
                'time': timestamp,
                'heart_rate': None,
                'steps': None,
                'calories': None,
                'sleep_minutes': None
            }
            
            has_data = False
            for dataset in bucket.get('dataset', []):
                if not dataset.get('point'): continue
                
                source_id = dataset.get('dataSourceId', '')
                val_list = dataset['point'][0]['value']
                
                if 'heart_rate' in source_id and val_list:
                    point['heart_rate'] = int(val_list[0].get('fpVal', 0))
                    has_data = True
                elif 'step_count' in source_id and val_list:
                    point['steps'] = int(val_list[0].get('intVal', 0))
                    has_data = True
                elif 'calories' in source_id and val_list:
                    point['calories'] = float(val_list[0].get('fpVal', 0))
                    has_data = True
                elif 'sleep' in source_id and val_list:
                    # simplistic assumption for sleep segment duration
                    point['sleep_minutes'] = 1 # Placeholder logic, sleep usually segments not 1 min buckets
                    has_data = True
            
            if has_data:
                parsed_data.append(point)
                
        return parsed_data
