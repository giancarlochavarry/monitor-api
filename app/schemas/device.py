from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class DeviceRegister(BaseModel):
    device_name: str
    device_model: str
    android_version: str
    device_id: str  # IMEI / Android ID
    phone_number: Optional[str] = None
    fcm_token: Optional[str] = None
    employee_name: Optional[str] = None
    employee_department: Optional[str] = None


class DeviceUpdate(BaseModel):
    device_name: Optional[str] = None
    employee_name: Optional[str] = None
    employee_department: Optional[str] = None
    is_active: Optional[bool] = None


class DeviceResponse(BaseModel):
    id: str
    device_name: str
    device_model: str
    android_version: str
    device_id: str
    phone_number: Optional[str]
    is_active: bool
    last_seen: Optional[datetime]
    employee_name: Optional[str]
    employee_department: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class DeviceDetailResponse(DeviceResponse):
    total_locations: int = 0
    total_screenshots: int = 0
    total_alerts: int = 0
    last_location: "Optional[LocationResponse]" = None


from app.schemas.monitoring import LocationResponse  # noqa
DeviceDetailResponse.model_rebuild()
