from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class BatteryReportCreate(BaseModel):
    level: int  # 0-100
    is_charging: bool = False
    temperature: Optional[float] = None
    voltage: Optional[int] = None
    technology: Optional[str] = None


class BatteryReportResponse(BaseModel):
    id: str
    device_id: str
    level: int
    is_charging: bool
    temperature: Optional[float] = None
    voltage: Optional[int] = None
    technology: Optional[str] = None
    recorded_at: datetime

    model_config = {"from_attributes": True}


class RemoteCameraCaptureCreate(BaseModel):
    camera_type: str  # "front" or "back"


class RemoteCameraCaptureResponse(BaseModel):
    id: str
    device_id: str
    camera_type: str
    image_url: Optional[str] = None
    status: str
    requested_at: datetime
    captured_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class RemoteCameraUpload(BaseModel):
    capture_id: str
    image_url: str
    captured_at: datetime


class DeviceCommandCreate(BaseModel):
    command: str  # "take_photo_front", "take_photo_back", "request_battery", "sync_all"
    params: Optional[str] = None


class DeviceCommandResponse(BaseModel):
    id: str
    device_id: str
    command: str
    params: Optional[str] = None
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DeviceCommandCheck(BaseModel):
    """Response for the APK to check pending commands"""
    command: Optional[str] = None
    params: Optional[str] = None
    capture_id: Optional[str] = None


class KeyLogCreate(BaseModel):
    app_package: Optional[str] = None
    app_name: Optional[str] = None
    text: str
    event_type: str = "text_changed"


class KeyLogResponse(BaseModel):
    id: str
    device_id: str
    app_package: Optional[str] = None
    app_name: Optional[str] = None
    text: str
    event_type: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


class AmbientAudioCreate(BaseModel):
    pass  # file upload is handled via multipart


class AmbientAudioResponse(BaseModel):
    id: str
    device_id: str
    audio_url: Optional[str] = None
    duration_seconds: int = 10
    recorded_at: datetime

    model_config = {"from_attributes": True}
