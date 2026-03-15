# Smart School Bus System (Final Year Project)

A full starter project for a **Smart School Bus** platform with:
- Facial-recognition-based attendance (laptop webcam for prototype)
- CCTV live feed integration (ESP32-CAM)
- Live bus location monitoring (Neo GPS module)
- Separate dashboard experience for admin and parents
- Attendance records and history

## Tech Stack
- Backend: FastAPI + SQLAlchemy + SQLite
- Face Recognition: `face_recognition` + OpenCV
- Dashboards: Jinja2 templates + vanilla JavaScript + Leaflet map
- IoT: ESP32-CAM, ESP32 + Neo GPS module

## Project Structure
```text
smart school bus/
  backend/
    app/
      routes/
      services/
      static/
      templates/
    data/
      known_faces/
      captures/
    capture_and_recognize.py
    seed_data.py
    requirements.txt
  docs/
    api_endpoints.md
    hardware_integration.md
  iot/
    esp32_cam_stream/
      esp32_cam_stream.ino
    esp32_gps_uploader/
      esp32_gps_uploader.ino
```

## Setup (Windows PowerShell)
1. Go to backend folder:
```powershell
cd "d:\Study\Projects\smart school bus\backend"
```

2. Create and activate virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:
```powershell
pip install -r requirements.txt
```

4. Create `.env` file from example:
```powershell
copy .env.example .env
```

5. Start backend:
```powershell
uvicorn app.main:app --reload
```

For hardware integration on same Wi-Fi (ESP32 devices), run:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

6. Seed sample data (in another terminal):
```powershell
python seed_data.py
```

## Dashboards
- Admin dashboard: `http://127.0.0.1:8000/admin`
- Parent dashboard: `http://127.0.0.1:8000/parent`

## Facial Recognition Attendance Setup
1. Add known face images (multiple photos per person recommended):
- Option A (recommended):
  - `backend/data/known_faces/karan/1.jpg`
  - `backend/data/known_faces/karan/2.jpg`
  - `backend/data/known_faces/divyesh/1.jpg`
- Option B (flat naming):
  - `backend/data/known_faces/karan__1.jpg`
  - `backend/data/known_faces/karan__2.jpg`
  - `backend/data/known_faces/nikita_mam__1.jpg`
- Option C (also supported):
  - `backend/data/known_faces/karan_1.jpg`
  - `backend/data/known_faces/karan_2.jpg`
  - `backend/data/known_faces/nikita_mam_1.jpg`

Current face labels in seeded students:
- `karan`
- `divyesh`
- `abhishek`
- `dev`
- `nikita_mam`

2. Ensure `face_label` in student record matches folder name or label prefix.

3. Start webcam attendance worker:
```powershell
cd "d:\Study\Projects\smart school bus\backend"
python capture_and_recognize.py --api-base http://127.0.0.1:8000
```

4. Press `q` in webcam window to stop.

## CCTV (ESP32-CAM)
- Flash `iot/esp32_cam_stream/esp32_cam_stream.ino`.
- Get stream URL from serial monitor, usually: `http://<esp32-ip>:81/stream`
- Save it via API:
```powershell
curl -Method Post -Uri http://127.0.0.1:8000/api/cctv/config -ContentType "application/json" -Body '{"name":"ESP32-CAM","stream_url":"http://192.168.1.50:81/stream","is_active":true}'
```

## GPS (Neo Module + ESP32)
- Flash `iot/esp32_gps_uploader/esp32_gps_uploader.ino`
- Set `API_URL` to your backend IP
- GPS updates appear in admin and parent dashboards map

## Hardware Guide
- Full hardware wiring, flashing, network setup, and troubleshooting:
  - `docs/hardware_integration.md`

## Useful API Examples
Mark attendance by face label:
```powershell
curl -Method Post -Uri http://127.0.0.1:8000/api/attendance/mark -ContentType "application/json" -Body '{"face_label":"aarav_singh","recognized_by":"laptop_webcam","status":"present","confidence":0.93}'
```

Push GPS point manually:
```powershell
curl -Method Post -Uri http://127.0.0.1:8000/api/location/update -ContentType "application/json" -Body '{"latitude":28.6139,"longitude":77.2090,"speed_kmph":22.4,"source":"neo_gps"}'
```

## Notes for Final Year Demo
- For a live demo without hardware, use API calls above to simulate GPS and attendance.
- Keep webcam active and show automatic attendance updates on admin dashboard.
- Use parent contact `9876543210` from seeded data for parent dashboard test.
- For production, add authentication, HTTPS, and message notifications (SMS/WhatsApp).
