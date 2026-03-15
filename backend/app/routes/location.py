from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import BusLocation
from ..schemas import LocationUpdateRequest

router = APIRouter()


@router.post("/update")
def update_location(payload: LocationUpdateRequest, db: Session = Depends(get_db)):
    point = BusLocation(**payload.model_dump())
    db.add(point)
    db.commit()
    db.refresh(point)

    return {
        "message": "Location updated",
        "location_id": point.id,
        "latitude": point.latitude,
        "longitude": point.longitude,
    }


@router.get("/latest")
def latest_location(db: Session = Depends(get_db)):
    point = db.query(BusLocation).order_by(BusLocation.timestamp.desc()).first()
    if not point:
        return {"message": "No location found"}

    return {
        "id": point.id,
        "latitude": point.latitude,
        "longitude": point.longitude,
        "speed_kmph": point.speed_kmph,
        "source": point.source,
        "timestamp": point.timestamp,
    }


@router.get("/history")
def location_history(limit: int = Query(default=200, ge=1, le=2000), db: Session = Depends(get_db)):
    rows = db.query(BusLocation).order_by(BusLocation.timestamp.desc()).limit(limit).all()
    return [
        {
            "id": row.id,
            "latitude": row.latitude,
            "longitude": row.longitude,
            "speed_kmph": row.speed_kmph,
            "source": row.source,
            "timestamp": row.timestamp,
        }
        for row in rows
    ]
