from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime

from app.database import get_db
from app.models.device import Device
from app.models.extended_records import *
from app.schemas.extended import *
from app.models.user import User
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/devices/{device_id}", tags=["Extended Monitoring"])


async def _get_device(device_id: str, current_user: User, db: AsyncSession) -> Device:
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    return device


# ─── SMS ──────────────────────────────────────────────

@router.post("/sms", status_code=201)
async def record_sms(device_id: str, data: SmsCreate, db: AsyncSession = Depends(get_db),
                     current_user: User = Depends(get_current_user)):
    device = await _get_device(device_id, current_user, db)
    record = SmsRecord(device_id=device.id, **data.model_dump())
    db.add(record)
    await db.commit()
    return {"status": "ok", "id": record.id}

@router.get("/sms", response_model=list[SmsResponse])
async def get_sms(device_id: str, limit: int = Query(200, le=1000),
                  db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(SmsRecord).where(SmsRecord.device_id == device_id)
        .order_by(desc(SmsRecord.date)).limit(limit)
    )
    return result.scalars().all()

# ─── Contacts ─────────────────────────────────────────

@router.post("/contacts", status_code=201)
async def record_contacts(device_id: str, data: list[ContactCreate],
                          db: AsyncSession = Depends(get_db),
                          current_user: User = Depends(get_current_user)):
    device = await _get_device(device_id, current_user, db)
    records = [ContactRecord(device_id=device.id, **d.model_dump()) for d in data]
    db.add_all(records)
    await db.commit()
    return {"status": "ok", "count": len(records)}

@router.get("/contacts", response_model=list[ContactResponse])
async def get_contacts(device_id: str, limit: int = Query(500, le=1000),
                       db: AsyncSession = Depends(get_db),
                       current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(ContactRecord).where(ContactRecord.device_id == device_id)
        .order_by(ContactRecord.name).limit(limit)
    )
    return result.scalars().all()

# ─── Calendar ─────────────────────────────────────────

@router.post("/calendar", status_code=201)
async def record_calendar(device_id: str, data: list[CalendarCreate],
                          db: AsyncSession = Depends(get_db),
                          current_user: User = Depends(get_current_user)):
    device = await _get_device(device_id, current_user, db)
    records = [CalendarRecord(device_id=device.id, **d.model_dump()) for d in data]
    db.add_all(records)
    await db.commit()
    return {"status": "ok", "count": len(records)}

@router.get("/calendar", response_model=list[CalendarResponse])
async def get_calendar(device_id: str, from_date: Optional[datetime] = Query(None),
                       limit: int = Query(200, le=1000),
                       db: AsyncSession = Depends(get_db),
                       current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    query = select(CalendarRecord).where(CalendarRecord.device_id == device_id).order_by(desc(CalendarRecord.start_time))
    if from_date:
        query = query.where(CalendarRecord.start_time >= from_date)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()

# ─── WiFi ─────────────────────────────────────────────

@router.post("/wifi", status_code=201)
async def record_wifi(device_id: str, data: list[WifiCreate],
                      db: AsyncSession = Depends(get_db),
                      current_user: User = Depends(get_current_user)):
    device = await _get_device(device_id, current_user, db)
    records = [WifiRecord(device_id=device.id, **d.model_dump()) for d in data]
    db.add_all(records)
    await db.commit()
    return {"status": "ok", "count": len(records)}

@router.get("/wifi", response_model=list[WifiResponse])
async def get_wifi(device_id: str, limit: int = Query(100, le=500),
                   db: AsyncSession = Depends(get_db),
                   current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(WifiRecord).where(WifiRecord.device_id == device_id)
        .order_by(desc(WifiRecord.recorded_at)).limit(limit)
    )
    return result.scalars().all()

# ─── Gmail ────────────────────────────────────────────

@router.post("/gmail", status_code=201)
async def record_gmail(device_id: str, data: GmailCreate,
                       db: AsyncSession = Depends(get_db),
                       current_user: User = Depends(get_current_user)):
    device = await _get_device(device_id, current_user, db)
    record = GmailCapture(device_id=device.id, **data.model_dump())
    db.add(record)
    await db.commit()
    return {"status": "ok", "id": record.id}

@router.get("/gmail", response_model=list[GmailResponse])
async def get_gmail(device_id: str, limit: int = Query(200, le=1000),
                    db: AsyncSession = Depends(get_db),
                    current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(GmailCapture).where(GmailCapture.device_id == device_id)
        .order_by(desc(GmailCapture.timestamp)).limit(limit)
    )
    return result.scalars().all()

@router.get("/outlook", response_model=list[OutlookResponse])
async def get_outlook(device_id: str, limit: int = Query(200, le=1000),
                      db: AsyncSession = Depends(get_db),
                      current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(OutlookCapture).where(OutlookCapture.device_id == device_id)
        .order_by(desc(OutlookCapture.timestamp)).limit(limit)
    )
    return result.scalars().all()

# ─── Device Log (generic) ─────────────────────────────

@router.post("/logs", status_code=201)
async def record_log(device_id: str, data: DeviceLogCreate,
                     db: AsyncSession = Depends(get_db),
                     current_user: User = Depends(get_current_user)):
    device = await _get_device(device_id, current_user, db)
    record = DeviceLog(device_id=device.id, **data.model_dump())
    db.add(record)
    await db.commit()
    return {"status": "ok", "id": record.id}

@router.get("/logs", response_model=list[DeviceLogResponse])
async def get_logs(device_id: str, log_type: Optional[str] = Query(None),
                   limit: int = Query(200, le=1000),
                   db: AsyncSession = Depends(get_db),
                   current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    query = select(DeviceLog).where(DeviceLog.device_id == device_id).order_by(desc(DeviceLog.recorded_at))
    if log_type:
        query = query.where(DeviceLog.log_type == log_type)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()
