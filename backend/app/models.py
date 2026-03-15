from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .database import Base


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    roll_number = Column(String(30), unique=True, nullable=False)
    face_label = Column(String(80), unique=True, nullable=True)
    parent_name = Column(String(120), nullable=False)
    parent_contact = Column(String(20), nullable=False)
    is_active = Column(Boolean, default=True)

    attendance_records = relationship("AttendanceRecord", back_populates="student")


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(20), default="present")
    recognized_by = Column(String(40), default="manual")
    confidence = Column(Float, nullable=True)
    image_path = Column(String(255), nullable=True)

    student = relationship("Student", back_populates="attendance_records")


class BusLocation(Base):
    __tablename__ = "bus_locations"

    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmph = Column(Float, nullable=True)
    source = Column(String(30), default="neo_gps")
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


class CCTVConfig(Base):
    __tablename__ = "cctv_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), default="ESP32-CAM")
    stream_url = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    last_seen = Column(DateTime, default=datetime.utcnow)
