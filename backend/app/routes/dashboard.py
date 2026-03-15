from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import AttendanceRecord, BusLocation, CCTVConfig, Student

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"app_name": settings.app_name})


@router.get("/admin", response_class=HTMLResponse)
def admin_dashboard(request: Request):
    return templates.TemplateResponse(request, "admin_dashboard.html", {"app_name": settings.app_name})


@router.get("/parent", response_class=HTMLResponse)
def parent_dashboard(request: Request):
    return templates.TemplateResponse(request, "parent_dashboard.html", {"app_name": settings.app_name})


@router.get("/api/overview/admin")
def admin_overview(db: Session = Depends(get_db)):
    total_students = db.query(func.count(Student.id)).scalar() or 0
    marked_today = (
        db.query(func.count(func.distinct(AttendanceRecord.student_id)))
        .filter(func.date(AttendanceRecord.timestamp) == func.current_date())
        .scalar()
        or 0
    )
    latest_location = db.query(BusLocation).order_by(BusLocation.timestamp.desc()).first()
    cctv = db.query(CCTVConfig).order_by(CCTVConfig.id.desc()).first()

    return {
        "total_students": total_students,
        "marked_today": marked_today,
        "attendance_percent": round((marked_today / total_students) * 100, 2) if total_students else 0.0,
        "latest_location": {
            "latitude": latest_location.latitude,
            "longitude": latest_location.longitude,
            "speed_kmph": latest_location.speed_kmph,
            "timestamp": latest_location.timestamp,
        }
        if latest_location
        else None,
        "cctv_stream_url": cctv.stream_url if cctv else settings.esp32_cam_stream_url,
    }


@router.get("/api/overview/parent")
def parent_overview(
    contact: str = Query(..., description="Parent contact number"),
    x_parent_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if settings.parent_access_token != "change-me" and x_parent_token != settings.parent_access_token:
        raise HTTPException(status_code=401, detail="Unauthorized parent token")

    student = db.query(Student).filter(Student.parent_contact == contact).first()
    if not student:
        raise HTTPException(status_code=404, detail="No student linked to this contact")

    records = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.student_id == student.id)
        .order_by(AttendanceRecord.timestamp.desc())
        .limit(30)
        .all()
    )
    latest_location = db.query(BusLocation).order_by(BusLocation.timestamp.desc()).first()

    return {
        "student": {
            "id": student.id,
            "name": student.name,
            "roll_number": student.roll_number,
            "parent_name": student.parent_name,
            "parent_contact": student.parent_contact,
        },
        "attendance": [
            {
                "status": row.status,
                "timestamp": row.timestamp,
                "recognized_by": row.recognized_by,
                "confidence": row.confidence,
            }
            for row in records
        ],
        "latest_location": {
            "latitude": latest_location.latitude,
            "longitude": latest_location.longitude,
            "speed_kmph": latest_location.speed_kmph,
            "timestamp": latest_location.timestamp,
        }
        if latest_location
        else None,
    }
