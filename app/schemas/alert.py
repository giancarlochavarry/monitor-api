from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class AlertCreate(BaseModel):
    alert_type: str
    severity: str = "info"
    title: str
    description: Optional[str] = None
    extra_data: Optional[str] = None


class AlertResponse(BaseModel):
    id: str
    device_id: str
    alert_type: str
    severity: str
    title: str
    description: Optional[str]
    extra_data: Optional[str]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertUpdate(BaseModel):
    is_read: Optional[bool] = None
