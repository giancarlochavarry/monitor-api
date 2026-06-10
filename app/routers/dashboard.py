from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from datetime import datetime, timedelta, timezone

from app.database import get_db
from app.models.device import Device
from app.models.alert import Alert
from app.models.screenshot import Screenshot
from app.models.location import LocationRecord
from app.models.usage import AppUsage
from app.models.user import User
from app.schemas.dashboard import DashboardSummary
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    # devices
    if current_user.is_admin:
        total_devices_result = await db.execute(select(func.count(Device.id)))
        total_devices = total_devices_result.scalar() or 0

        active_devices_result = await db.execute(
            select(func.count(Device.id)).where(Device.is_active == True)
        )
        active_devices = active_devices_result.scalar() or 0
    else:
        total_devices_result = await db.execute(
            select(func.count(Device.id)).where(Device.owner_id == current_user.id)
        )
        total_devices = total_devices_result.scalar() or 0

        active_devices_result = await db.execute(
            select(func.count(Device.id)).where(
                Device.owner_id == current_user.id,
                Device.is_active == True,
            )
        )
        active_devices = active_devices_result.scalar() or 0

    # alerts
    if current_user.is_admin:
        total_alerts_result = await db.execute(select(func.count(Alert.id)))
        total_alerts = total_alerts_result.scalar() or 0
        unread_alerts_result = await db.execute(select(func.count(Alert.id)).where(Alert.is_read == False))
        unread_alerts = unread_alerts_result.scalar() or 0
    else:
        total_alerts_result = await db.execute(
            select(func.count(Alert.id))
            .join(Device, Alert.device_id == Device.id)
            .where(Device.owner_id == current_user.id)
        )
        total_alerts = total_alerts_result.scalar() or 0
        unread_alerts_result = await db.execute(
            select(func.count(Alert.id))
            .join(Device, Alert.device_id == Device.id)
            .where(Device.owner_id == current_user.id, Alert.is_read == False)
        )
        unread_alerts = unread_alerts_result.scalar() or 0

    # today's activity
    if current_user.is_admin:
        today_ss_result = await db.execute(
            select(func.count(Screenshot.id)).where(Screenshot.captured_at >= today_start)
        )
        today_ss = today_ss_result.scalar() or 0
        today_loc_result = await db.execute(
            select(func.count(LocationRecord.id)).where(LocationRecord.recorded_at >= today_start)
        )
        today_loc = today_loc_result.scalar() or 0
    else:
        today_ss_result = await db.execute(
            select(func.count(Screenshot.id))
            .join(Device, Screenshot.device_id == Device.id)
            .where(Device.owner_id == current_user.id, Screenshot.captured_at >= today_start)
        )
        today_ss = today_ss_result.scalar() or 0
        today_loc_result = await db.execute(
            select(func.count(LocationRecord.id))
            .join(Device, LocationRecord.device_id == Device.id)
            .where(Device.owner_id == current_user.id, LocationRecord.recorded_at >= today_start)
        )
        today_loc = today_loc_result.scalar() or 0

    # top apps
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    if current_user.is_admin:
        top_apps_result = await db.execute(
            select(AppUsage.app_name, func.sum(AppUsage.duration_seconds).label("total_time"))
            .where(AppUsage.recorded_at >= week_ago)
            .group_by(AppUsage.app_name)
            .order_by(desc("total_time"))
            .limit(10)
        )
    else:
        top_apps_result = await db.execute(
            select(AppUsage.app_name, func.sum(AppUsage.duration_seconds).label("total_time"))
            .join(Device, AppUsage.device_id == Device.id)
            .where(Device.owner_id == current_user.id, AppUsage.recorded_at >= week_ago)
            .group_by(AppUsage.app_name)
            .order_by(desc("total_time"))
            .limit(10)
        )
    top_apps = [{"app_name": r[0] or "Unknown", "total_seconds": r[1] or 0} for r in top_apps_result.all()]

    # recent alerts
    if current_user.is_admin:
        recent_alerts_result = await db.execute(
            select(Alert).order_by(desc(Alert.created_at)).limit(5)
        )
    else:
        recent_alerts_result = await db.execute(
            select(Alert)
            .join(Device, Alert.device_id == Device.id)
            .where(Device.owner_id == current_user.id)
            .order_by(desc(Alert.created_at)).limit(5)
        )
    recent_alerts = [
        {"id": a.id, "title": a.title, "severity": a.severity, "device_id": a.device_id, "created_at": a.created_at.isoformat()}
        for a in recent_alerts_result.scalars().all()
    ]

    return DashboardSummary(
        total_devices=total_devices,
        active_devices=active_devices,
        total_alerts=total_alerts,
        unread_alerts=unread_alerts,
        today_screenshots=today_ss,
        today_locations=today_loc,
        top_apps=top_apps,
        recent_alerts=recent_alerts,
    )
