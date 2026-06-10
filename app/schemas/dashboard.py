from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_devices: int = 0
    active_devices: int = 0
    total_alerts: int = 0
    unread_alerts: int = 0
    today_screenshots: int = 0
    today_locations: int = 0
    top_apps: list[dict] = []
    recent_alerts: list[dict] = []
