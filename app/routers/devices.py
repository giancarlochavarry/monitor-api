from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.device import Device
from app.models.user import User
from app.schemas.device import DeviceRegister, DeviceUpdate, DeviceResponse, DeviceDetailResponse
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/devices", tags=["Devices"])


@router.get("", response_model=list[DeviceResponse])
async def list_devices(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.is_admin:
        result = await db.execute(select(Device).order_by(Device.created_at.desc()))
    else:
        result = await db.execute(
            select(Device).where(Device.owner_id == current_user.id).order_by(Device.created_at.desc())
        )
    return result.scalars().all()


@router.get("/{device_id}", response_model=DeviceDetailResponse)
async def get_device(device_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(
        select(Device)
        .options(
            selectinload(Device.locations),
            selectinload(Device.screenshots),
            selectinload(Device.alerts),
        )
        .where(Device.id == device_id)
    )
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso denegado")

    return DeviceDetailResponse(
        **{c: getattr(device, c) for c in Device.__table__.columns.keys()},
        total_locations=len(device.locations),
        total_screenshots=len(device.screenshots),
        total_alerts=len(device.alerts),
        last_location=device.locations[-1] if device.locations else None,
    )


@router.post("/register", response_model=DeviceResponse)
async def register_device(req: DeviceRegister, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Check if device already exists - update it instead of rejecting
    result = await db.execute(select(Device).where(Device.device_id == req.device_id))
    existing = result.scalar_one_or_none()
    if existing:
        existing.device_name = req.device_name or existing.device_name
        existing.device_model = req.device_model or existing.device_model
        existing.android_version = req.android_version or existing.android_version
        existing.owner_id = current_user.id
        if req.phone_number: existing.phone_number = req.phone_number
        if req.fcm_token: existing.fcm_token = req.fcm_token
        if req.employee_name: existing.employee_name = req.employee_name
        if req.employee_department: existing.employee_department = req.employee_department
        await db.commit()
        await db.refresh(existing)
        return existing

    device = Device(
        owner_id=current_user.id,
        device_name=req.device_name,
        device_model=req.device_model,
        android_version=req.android_version,
        device_id=req.device_id,
        phone_number=req.phone_number,
        fcm_token=req.fcm_token,
        employee_name=req.employee_name,
        employee_department=req.employee_department,
    )
    db.add(device)
    await db.commit()
    await db.refresh(device)
    return device


@router.patch("/{device_id}", response_model=DeviceResponse)
async def update_device(device_id: str, req: DeviceUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso denegado")

    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(device, field, value)

    await db.commit()
    await db.refresh(device)
    return device


@router.delete("/{device_id}")
async def delete_device(device_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso denegado")
    await db.delete(device)
    await db.commit()
    return {"status": "ok", "message": "Dispositivo eliminado"}


@router.post("/{device_id}/heartbeat")
async def device_heartbeat(device_id: str, db: AsyncSession = Depends(get_db)):
    """Called by the device itself to report it's alive"""
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    from datetime import datetime, timezone
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok"}
