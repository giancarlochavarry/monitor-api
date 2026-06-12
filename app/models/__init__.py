from app.models.user import User, Base
from app.models.device import Device
from app.models.location import LocationRecord
from app.models.usage import AppUsage
from app.models.screenshot import Screenshot
from app.models.camera_image import CameraImage
from app.models.call_record import CallRecord
from app.models.browser_history import BrowserHistory
from app.models.whatsapp_chat import WhatsAppChat, WhatsAppMessage
from app.models.alert import Alert
from app.models.device_extras import BatteryReport, RemoteCameraCapture, DeviceCommand, KeyLog, AmbientAudio
from app.models.extended_records import SmsRecord, ContactRecord, CalendarRecord, WifiRecord, GmailCapture, OutlookCapture, DeviceLog, DrivingRecord
from app.models.social_message import SocialMessageRecord
