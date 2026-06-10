from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime, timezone

from app.database import get_db
from app.models.device import Device
from app.models.alert import Alert
from app.models.user import User
from app.schemas.alert import AlertCreate, AlertResponse, AlertUpdate
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/devices/{device_id}/alerts", tags=["Alerts"])


async def _get_device(device_id: str, current_user: User, db: AsyncSession) -> Device:
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    return device


@router.post("", status_code=201)
async def create_alert(device_id: str, data: AlertCreate, db: AsyncSession = Depends(get_db)):
    """Device-side endpoint (no auth required - device token)"""
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Dispositivo no encontrado")
    alert = Alert(device_id=device.id, **data.model_dump())
    db.add(alert)
    await db.commit()
    return {"status": "ok", "id": alert.id}


@router.get("", response_model=list[AlertResponse])
async def get_alerts(
    device_id: str,
    severity: Optional[str] = Query(None),
    alert_type: Optional[str] = Query(None),
    unread_only: bool = Query(False),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(Alert).where(Alert.device_id == device_id).order_by(desc(Alert.created_at))
    if severity:
        query = query.where(Alert.severity == severity)
    if alert_type:
        query = query.where(Alert.alert_type == alert_type)
    if unread_only:
        query = query.where(Alert.is_read == False)
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


@router.patch("/{alert_id}", response_model=AlertResponse)
async def update_alert(device_id: str, alert_id: str, data: AlertUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    await _get_device(device_id, current_user, db)
    result = await db.execute(select(Alert).where(Alert.id == alert_id, Alert.device_id == device_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(alert, field, value)
    if data.is_read is not None:
        import json
        alert.extra_data = json.dumps({"read_by": current_user.full_name, "read_at": datetime.now(timezone.utc).isoformat()})
    await db.commit()
    await db.refresh(alert)
    return alert
