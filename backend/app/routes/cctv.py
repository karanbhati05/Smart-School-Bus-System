from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import CCTVConfig
from ..schemas import CCTVConfigRequest

router = APIRouter()


@router.post("/config")
def set_cctv_config(payload: CCTVConfigRequest, db: Session = Depends(get_db)):
    config = db.query(CCTVConfig).first()
    if not config:
        config = CCTVConfig(**payload.model_dump(), last_seen=datetime.utcnow())
        db.add(config)
    else:
        config.name = payload.name
        config.stream_url = payload.stream_url
        config.is_active = payload.is_active
        config.last_seen = datetime.utcnow()

    db.commit()
    db.refresh(config)
    return {
        "message": "CCTV config saved",
        "name": config.name,
        "stream_url": config.stream_url,
        "is_active": config.is_active,
    }


@router.get("/active")
def get_active_cctv(db: Session = Depends(get_db)):
    config = db.query(CCTVConfig).filter(CCTVConfig.is_active == True).first()  # noqa: E712
    if not config:
        return {
            "name": "ESP32-CAM",
            "stream_url": settings.esp32_cam_stream_url,
            "is_active": False,
            "fallback": True,
        }

    return {
        "name": config.name,
        "stream_url": config.stream_url,
        "is_active": config.is_active,
        "last_seen": config.last_seen,
    }
