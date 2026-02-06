from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict

class GoogleAuthURL(BaseModel):
    url: str

class TokenExchangeRequest(BaseModel):
    code: str

class WearableStatus(BaseModel):
    is_connected: bool
    provider: str
    last_sync: Optional[datetime] = None

class VitalsDataPoint(BaseModel):
    time: datetime
    heart_rate: Optional[int] = None
    steps: Optional[int] = None
    calories: Optional[float] = None
    sleep_minutes: Optional[int] = None
    source: str
    
    model_config = ConfigDict(from_attributes=True)

class VitalsHistoryResponse(BaseModel):
    data: List[VitalsDataPoint]
