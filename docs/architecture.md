# Architecture Overview

## 1) Data Flow
1. ESP32 + Neo GPS sends location to `POST /api/location/update`
2. ESP32-CAM provides MJPEG stream URL shown in admin dashboard iframe
3. Laptop webcam worker recognizes face and calls `POST /api/attendance/mark`
4. Admin and parent dashboards poll backend endpoints for live updates

## 2) Backend Modules
- `app/routes/attendance.py`: student and attendance APIs
- `app/routes/location.py`: location update/history APIs
- `app/routes/cctv.py`: CCTV stream config APIs
- `app/routes/dashboard.py`: HTML pages + dashboard aggregate APIs
- `app/services/face_recognition_service.py`: known-face encoding + recognition

## 3) Database Tables
- `students`
- `attendance_records`
- `bus_locations`
- `cctv_configs`

## 4) Parent/Admin Access
- Admin: full overview and all attendance records
- Parent: contact-based lookup for student-specific attendance and live bus location

## 5) Future Improvements
- JWT login for admins and parents
- Push notifications for pickup/drop ETA
- Geofencing alerts
- Route optimization and driver scoring
