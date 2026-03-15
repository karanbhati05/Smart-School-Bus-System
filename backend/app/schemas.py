from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class StudentCreate(BaseModel):
    name: str
    roll_number: str
    face_label: Optional[str] = None
    parent_name: str
    parent_contact: str


class AttendanceMarkRequest(BaseModel):
    student_id: Optional[int] = None
    face_label: Optional[str] = None
    status: str = "present"
    recognized_by: str = "laptop_webcam"
    confidence: Optional[float] = None
    image_path: Optional[str] = None


class AttendanceRecordResponse(BaseModel):
    id: int
    student_name: str
    roll_number: str
    status: str
    timestamp: datetime
    recognized_by: str
    confidence: Optional[float] = None


class LocationUpdateRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    speed_kmph: Optional[float] = None
    source: str = "neo_gps"


class CCTVConfigRequest(BaseModel):
    name: str = "ESP32-CAM"
    stream_url: str
    is_active: bool = True
