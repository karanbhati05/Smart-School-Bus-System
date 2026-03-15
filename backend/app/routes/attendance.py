from datetime import datetime
from pathlib import Path
import time
import re
from typing import Optional

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AttendanceRecord, Student
from ..schemas import AttendanceMarkRequest, AttendanceRecordResponse, StudentCreate
from ..services.face_recognition_service import FaceRecognitionService

router = APIRouter()
recognizer = FaceRecognitionService(known_faces_dir="data/known_faces")
browser_recently_marked: dict[str, float] = {}
browser_cooldown_seconds = 30


def _slugify_label(text: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower())
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    if not normalized:
        raise HTTPException(status_code=400, detail="Could not generate a valid face label")
    return normalized


def _resolve_student(payload: AttendanceMarkRequest, db: Session) -> Student:
    student = None
    if payload.student_id is not None:
        student = db.query(Student).filter(Student.id == payload.student_id).first()
    elif payload.face_label:
        student = db.query(Student).filter(func.lower(Student.face_label) == payload.face_label.lower()).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found for the provided ID/face label")

    return student


@router.post("/students")
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    existing = db.query(Student).filter(Student.roll_number == payload.roll_number).first()
    if existing:
        raise HTTPException(status_code=409, detail="Student with roll number already exists")

    student = Student(**payload.model_dump())
    db.add(student)
    db.commit()
    db.refresh(student)
    return {"message": "Student created", "student_id": student.id}


@router.post("/register-student-webcam")
async def register_student_webcam(
    name: str = Form(...),
    roll_number: str = Form(...),
    parent_name: str = Form(...),
    parent_contact: str = Form(...),
    face_label: Optional[str] = Form(default=None),
    sample_images: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    existing_roll = db.query(Student).filter(Student.roll_number == roll_number).first()
    if existing_roll:
        raise HTTPException(status_code=409, detail="Student with roll number already exists")

    chosen_label = _slugify_label(face_label if face_label else name)

    existing_label = db.query(Student).filter(func.lower(Student.face_label) == chosen_label.lower()).first()
    if existing_label:
        raise HTTPException(status_code=409, detail="Face label already exists. Use a different name/label")

    if len(sample_images) < 3:
        raise HTTPException(status_code=400, detail="Capture at least 3 sample images for training")

    known_faces_dir = Path("data/known_faces")
    known_faces_dir.mkdir(parents=True, exist_ok=True)

    saved_files: list[str] = []
    for idx, upload in enumerate(sample_images, start=1):
        if not upload.content_type or not upload.content_type.startswith("image/"):
            continue

        content = await upload.read()
        np_arr = np.frombuffer(content, dtype=np.uint8)
        image_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if image_bgr is None:
            continue

        # Normalize training images to a stable size for LBPH fallback mode.
        image_bgr = cv2.resize(image_bgr, (640, 480))
        file_path = known_faces_dir / f"{chosen_label}_{idx}.jpg"
        cv2.imwrite(str(file_path), image_bgr)
        saved_files.append(str(file_path).replace("\\", "/"))

    if len(saved_files) < 3:
        raise HTTPException(status_code=400, detail="Could not parse enough valid images. Try again with better light")

    student = Student(
        name=name.strip(),
        roll_number=roll_number.strip(),
        face_label=chosen_label,
        parent_name=parent_name.strip(),
        parent_contact=parent_contact.strip(),
        is_active=True,
    )
    db.add(student)
    db.commit()
    db.refresh(student)

    recognizer.load_known_faces()

    return {
        "message": "Student registered and face model updated",
        "student_id": student.id,
        "face_label": chosen_label,
        "saved_samples": saved_files,
        "sample_count": len(saved_files),
    }


@router.get("/students")
def list_students(db: Session = Depends(get_db)):
    students = db.query(Student).order_by(Student.name.asc()).all()
    return [
        {
            "id": st.id,
            "name": st.name,
            "roll_number": st.roll_number,
            "face_label": st.face_label,
            "parent_name": st.parent_name,
            "parent_contact": st.parent_contact,
            "is_active": st.is_active,
        }
        for st in students
    ]


@router.post("/mark")
def mark_attendance(payload: AttendanceMarkRequest, db: Session = Depends(get_db)):
    student = _resolve_student(payload, db)

    already_marked = (
        db.query(AttendanceRecord)
        .filter(
            AttendanceRecord.student_id == student.id,
            func.date(AttendanceRecord.timestamp) == datetime.utcnow().date(),
            AttendanceRecord.status == "present",
        )
        .first()
    )
    if already_marked:
        return {"message": "Already marked today", "attendance_id": already_marked.id}

    entry = AttendanceRecord(
        student_id=student.id,
        status=payload.status,
        recognized_by=payload.recognized_by,
        confidence=payload.confidence,
        image_path=payload.image_path,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    return {"message": "Attendance marked", "attendance_id": entry.id}


@router.post("/recognize-image")
async def recognize_and_mark_from_image(
    image: UploadFile = File(...),
    min_confidence: float = Query(default=0.20, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
):
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Upload a valid image file")

    image_bytes = await image.read()
    np_arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Could not decode image")

    recognizer.load_known_faces()
    detections = recognizer.recognize_frame(frame)

    known_detections = [
        item for item in detections if item["label"] != "unknown" and float(item.get("confidence", 0.0)) >= min_confidence
    ]
    known_detections.sort(key=lambda item: float(item.get("confidence", 0.0)), reverse=True)

    capture_dir = Path("data/captures")
    capture_dir.mkdir(parents=True, exist_ok=True)

    marked: list[dict[str, object]] = []
    now = time.time()

    for item in known_detections:
        label = item["label"]

        # Prevent rapid duplicate marks from browser frame loop.
        if label in browser_recently_marked and (now - browser_recently_marked[label]) < browser_cooldown_seconds:
            continue

        image_name = f"browser_{label}_{int(now)}.jpg"
        image_path = capture_dir / image_name
        cv2.imwrite(str(image_path), frame)

        payload = AttendanceMarkRequest(
            face_label=label,
            status="present",
            recognized_by="browser_webcam",
            confidence=float(item.get("confidence", 0.0)),
            image_path=str(image_path).replace("\\", "/"),
        )

        result = mark_attendance(payload, db)
        browser_recently_marked[label] = now
        marked.append(
            {
                "label": label,
                "confidence": item.get("confidence", 0.0),
                "message": result.get("message", "Attendance marked"),
                "attendance_id": result.get("attendance_id"),
            }
        )

    return {
        "detections": detections,
        "marked": marked,
        "known_count": len(known_detections),
    }


@router.get("/records")
def get_attendance_records(
    limit: int = Query(default=100, ge=1, le=1000),
    student_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(AttendanceRecord, Student).join(Student, Student.id == AttendanceRecord.student_id)
    if student_id is not None:
        query = query.filter(AttendanceRecord.student_id == student_id)

    rows = query.order_by(AttendanceRecord.timestamp.desc()).limit(limit).all()
    records: list[AttendanceRecordResponse] = []
    for attendance, student in rows:
        records.append(
            AttendanceRecordResponse(
                id=attendance.id,
                student_name=student.name,
                roll_number=student.roll_number,
                status=attendance.status,
                timestamp=attendance.timestamp,
                recognized_by=attendance.recognized_by,
                confidence=attendance.confidence,
            )
        )

    return records


@router.get("/summary/today")
def attendance_summary_today(db: Session = Depends(get_db)):
    today = datetime.utcnow().date()

    total_students = db.query(func.count(Student.id)).scalar() or 0
    present_students = (
        db.query(func.count(func.distinct(AttendanceRecord.student_id)))
        .filter(func.date(AttendanceRecord.timestamp) == today, AttendanceRecord.status == "present")
        .scalar()
        or 0
    )

    absent_students = max(0, total_students - present_students)
    percentage = round((present_students / total_students) * 100, 2) if total_students else 0.0

    return {
        "date": str(today),
        "total_students": total_students,
        "present_students": present_students,
        "absent_students": absent_students,
        "attendance_percentage": percentage,
    }


@router.post("/reset-records")
def reset_attendance_records(
    scope: str = Query(default="today", pattern="^(today|all)$"),
    db: Session = Depends(get_db),
):
    if scope == "all":
        deleted = db.query(AttendanceRecord).delete(synchronize_session=False)
    else:
        today = datetime.utcnow().date()
        deleted = (
            db.query(AttendanceRecord)
            .filter(func.date(AttendanceRecord.timestamp) == today)
            .delete(synchronize_session=False)
        )

    db.commit()
    return {
        "message": f"Attendance records reset for scope={scope}",
        "deleted_count": deleted,
    }
