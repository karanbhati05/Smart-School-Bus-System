# API Endpoints

## Attendance
- `POST /api/attendance/students` - register student
- `POST /api/attendance/register-student-webcam` - register student with multiple webcam samples and train model immediately
- `GET /api/attendance/students` - list students
- `POST /api/attendance/mark` - mark attendance by `student_id` or `face_label`
- `POST /api/attendance/recognize-image` - process browser frame and auto-mark recognized students
- `POST /api/attendance/reset-records?scope=today|all` - clear attendance records for retesting
- `GET /api/attendance/records?limit=25` - recent attendance
- `GET /api/attendance/summary/today` - daily attendance summary

## Location
- `POST /api/location/update` - push GPS coordinates from Neo GPS module
- `GET /api/location/latest` - latest bus location
- `GET /api/location/history?limit=100` - location history

## CCTV
- `POST /api/cctv/config` - set ESP32-CAM stream URL
- `GET /api/cctv/active` - current stream info

## Dashboard Data
- `GET /api/overview/admin` - all values for admin dashboard
- `GET /api/overview/parent?contact=9876543210` - parent view data
