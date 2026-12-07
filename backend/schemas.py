from pydantic import BaseModel, Field
from typing import Optional

class AgentRunRequest(BaseModel):
    peak_factor: float = Field(default=1.25, ge=1.0, le=3.0)
    horizon_minutes: int = Field(default=90, ge=15, le=360)
    include_weather_traffic: bool = True

class DispatchResponse(BaseModel):
    status: str
    transfer_id: int
    message: str
