from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from datetime import datetime, timedelta, timezone

from app.database import get_db
from app.models.device import Device
from app.models.location import LocationRecord
from app.models.usage import AppUsage
from app.models.screenshot import Screenshot
from app.models.camera_image import CameraImage
from app.models.call_record import CallRecord
from app.models.browser_history import BrowserHistory
from app.models.user import User
from app.schemas.monitoring import (
    LocationCreate, LocationResponse,
    AppUsageCreate, AppUsageResponse,
    ScreenshotCreate, ScreenshotResponse,
    CameraImageCreate, CameraImageResponse,
    CallRecordCreate, CallRecordResponse,
    BrowserHistoryCreate, BrowserHistoryResponse,
)
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/devices/{device_id}", tags=["Monitoring"])


async def _get_device(device_id: str, current_user: User, db: AsyncSession) -> Device:
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    return device


# ─── Location ──────────────────────────────────────────────

@router.post("/location", status_code=201)
async def record_location(
    device_id: str, data: LocationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = await _get_device(device_id, current_user, db)
    record = LocationRecord(device_id=device.id, **data.model_dump())
    db.add(record)
    # update last_seen
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok", "id": record.id}


@router.get("/locations", response_model=list[LocationResponse])
async def get_locations(
    device_id: str,
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(LocationRecord).where(LocationRecord.device_id == device_id).order_by(desc(LocationRecord.recorded_at))
    if from_date:
        query = query.where(LocationRecord.recorded_at >= from_date)
    if to_date:
        query = query.where(LocationRecord.recorded_at <= to_date)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


# ─── App Usage ─────────────────────────────────────────────

@router.post("/usage", status_code=201)
async def record_usage(
    device_id: str, data: AppUsageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = await _get_device(device_id, current_user, db)
    record = AppUsage(device_id=device.id, **data.model_dump())
    db.add(record)
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok", "id": record.id}


@router.get("/usage", response_model=list[AppUsageResponse])
async def get_usage(
    device_id: str,
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(AppUsage).where(AppUsage.device_id == device_id).order_by(desc(AppUsage.recorded_at))
    if from_date:
        query = query.where(AppUsage.recorded_at >= from_date)
    if to_date:
        query = query.where(AppUsage.recorded_at <= to_date)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


# ─── Screenshots ───────────────────────────────────────────

@router.post("/screenshots", status_code=201)
async def record_screenshot(
    device_id: str, data: ScreenshotCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = await _get_device(device_id, current_user, db)
    record = Screenshot(device_id=device.id, **data.model_dump())
    db.add(record)
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok", "id": record.id}


@router.get("/screenshots", response_model=list[ScreenshotResponse])
async def get_screenshots(
    device_id: str,
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    has_ocr: Optional[bool] = Query(None),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(Screenshot).where(Screenshot.device_id == device_id).order_by(desc(Screenshot.captured_at))
    if from_date:
        query = query.where(Screenshot.captured_at >= from_date)
    if to_date:
        query = query.where(Screenshot.captured_at <= to_date)
    if has_ocr is True:
        query = query.where(Screenshot.ocr_text.isnot(None))
    elif has_ocr is False:
        query = query.where(Screenshot.ocr_text.is_(None))
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


# ─── Camera Images ─────────────────────────────────────────

@router.post("/camera", status_code=201)
async def record_camera_image(
    device_id: str, data: CameraImageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = await _get_device(device_id, current_user, db)
    record = CameraImage(device_id=device.id, **data.model_dump())
    db.add(record)
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok", "id": record.id}


@router.get("/camera", response_model=list[CameraImageResponse])
async def get_camera_images(
    device_id: str,
    camera_type: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(CameraImage).where(CameraImage.device_id == device_id).order_by(desc(CameraImage.captured_at))
    if camera_type:
        query = query.where(CameraImage.camera_type == camera_type)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


# ─── Call Records ──────────────────────────────────────────

@router.post("/calls", status_code=201)
async def record_call(
    device_id: str, data: CallRecordCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = await _get_device(device_id, current_user, db)
    record = CallRecord(device_id=device.id, **data.model_dump())
    db.add(record)
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok", "id": record.id}


@router.get("/calls", response_model=list[CallRecordResponse])
async def get_calls(
    device_id: str,
    call_type: Optional[str] = Query(None),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(CallRecord).where(CallRecord.device_id == device_id).order_by(desc(CallRecord.recorded_at))
    if call_type:
        query = query.where(CallRecord.call_type == call_type)
    if from_date:
        query = query.where(CallRecord.recorded_at >= from_date)
    if to_date:
        query = query.where(CallRecord.recorded_at <= to_date)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


# ─── Browser History ───────────────────────────────────────

@router.post("/browser", status_code=201)
async def record_browser_history(
    device_id: str, data: BrowserHistoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = await _get_device(device_id, current_user, db)
    record = BrowserHistory(device_id=device.id, **data.model_dump())
    db.add(record)
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok", "id": record.id}


@router.get("/browser", response_model=list[BrowserHistoryResponse])
async def get_browser_history(
    device_id: str,
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(BrowserHistory).where(BrowserHistory.device_id == device_id).order_by(desc(BrowserHistory.visited_at))
    if from_date:
        query = query.where(BrowserHistory.visited_at >= from_date)
    if to_date:
        query = query.where(BrowserHistory.visited_at <= to_date)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


# ─── Singular path aliases (for frontend compatibility) ───

@router.get("/location", response_model=list[LocationResponse])
async def get_location_singular(
    device_id: str,
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_locations(device_id, from_date, to_date, limit, db, current_user)
