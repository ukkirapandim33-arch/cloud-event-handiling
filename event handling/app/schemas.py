from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    source: str = Field(..., example="auth")
    type: str = Field(..., example="user_login")
    data: Optional[Dict[str, Any]] = Field(default=None, example={"user_id": 123, "ip": "127.0.0.1"})
    payload: Optional[Dict[str, Any]] = Field(default=None, example={"user_id": 123})

    def get_effective_payload(self) -> Dict[str, Any]:
        """Returns payload if provided, otherwise data, or empty dict."""
        if self.payload is not None:
            return self.payload
        if self.data is not None:
            return self.data
        return {}


class EventResponse(BaseModel):
    id: str
    source: str
    type: str
    payload: Dict[str, Any]
    status: str
    created_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class HealthCheckResponse(BaseModel):
    status: str
    postgres: str
    redis: str
