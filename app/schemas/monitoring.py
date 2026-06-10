from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class LocationCreate(BaseModel):
    latitude: float
    longitude: float
    accuracy: Optional[float] = None
    altitude: Optional[float] = None
    speed: Optional[float] = None
    provider: Optional[str] = None
    recorded_at: datetime


class LocationResponse(BaseModel):
    id: str
    device_id: str
    latitude: float
    longitude: float
    accuracy: Optional[float]
    altitude: Optional[float]
    speed: Optional[float]
    provider: Optional[str]
    recorded_at: datetime

    model_config = {"from_attributes": True}


class AppUsageCreate(BaseModel):
    package_name: str
    app_name: str
    duration_seconds: int
    last_used: Optional[datetime] = None
    recorded_at: datetime


class AppUsageResponse(BaseModel):
    id: str
    device_id: str
    package_name: str
    app_name: str
    duration_seconds: int
    last_used: Optional[datetime]
    recorded_at: datetime

    model_config = {"from_attributes": True}


class ScreenshotCreate(BaseModel):
    image_url: str
    thumbnail_url: Optional[str] = None
    app_package: Optional[str] = None
    app_name: Optional[str] = None
    ocr_text: Optional[str] = None
    file_size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    captured_at: datetime


class ScreenshotResponse(BaseModel):
    id: str
    device_id: str
    image_url: str
    thumbnail_url: Optional[str]
    app_package: Optional[str]
    app_name: Optional[str]
    ocr_text: Optional[str]
    file_size: Optional[int]
    width: Optional[int]
    height: Optional[int]
    captured_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class CameraImageCreate(BaseModel):
    image_url: str
    camera_type: str  # front, back
    captured_at: datetime


class CameraImageResponse(BaseModel):
    id: str
    device_id: str
    image_url: str
    camera_type: str
    captured_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class CallRecordCreate(BaseModel):
    phone_number: str
    contact_name: Optional[str] = None
    call_type: str  # incoming, outgoing, missed
    duration_seconds: int = 0
    recorded_at: datetime


class CallRecordResponse(BaseModel):
    id: str
    device_id: str
    phone_number: str
    contact_name: Optional[str]
    call_type: str
    duration_seconds: int
    recorded_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class BrowserHistoryCreate(BaseModel):
    url: str
    title: Optional[str] = None
    browser: Optional[str] = None
    visited_at: datetime


class BrowserHistoryResponse(BaseModel):
    id: str
    device_id: str
    url: str
    title: Optional[str]
    browser: Optional[str]
    visited_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
