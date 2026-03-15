# Hardware Integration Guide

This guide explains how to integrate:
- ESP32-CAM for live CCTV feed
- ESP32 + Neo GPS for live location updates

It assumes your backend is running on your laptop with this project.

## 1) Target Architecture

1. Backend (FastAPI) runs on laptop: `http://<LAPTOP_IP>:8000`
2. ESP32-CAM connects to same Wi-Fi and exposes stream: `http://<ESP32CAM_IP>:81/stream`
3. ESP32 (GPS uploader) reads Neo GPS and posts to backend:
   - `POST /api/location/update`
4. Admin/Parent dashboard reads live location + stream from backend.

All devices must be on the same Wi-Fi network.

## 2) Backend Preparation

From `backend` folder:

```powershell
cd "d:\Study\Projects\smart school bus\backend"
& "d:/Study/Projects/smart school bus/.venv/Scripts/python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Why `0.0.0.0`:
- It allows ESP32 devices on LAN to call your backend.

Find laptop LAN IP (Windows):

```powershell
ipconfig
```

Use IPv4 address of your active Wi-Fi adapter, for example `192.168.1.10`.

## 3) ESP32-CAM (Live Feed)

File: `iot/esp32_cam_stream/esp32_cam_stream.ino`

### 3.1 Configure Wi-Fi
Set in sketch:

```cpp
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
```

### 3.2 Flash to board
- Board: AI Thinker ESP32-CAM
- Select correct COM port
- Upload sketch

### 3.3 Get stream URL
Open Serial Monitor (115200 baud), read:

- `http://<ESP32CAM_IP>:81/stream`

### 3.4 Save stream URL in backend

```powershell
curl -Method Post -Uri http://127.0.0.1:8000/api/cctv/config -ContentType "application/json" -Body '{"name":"ESP32-CAM","stream_url":"http://192.168.1.50:81/stream","is_active":true}'
```

### 3.5 Verify
- Open admin dashboard: `http://127.0.0.1:8000/admin`
- CCTV panel should show feed.

## 4) Neo GPS + ESP32 (Live Location)

File: `iot/esp32_gps_uploader/esp32_gps_uploader.ino`

### 4.1 Wiring (recommended)

Neo GPS -> ESP32
- VCC -> 3V3 (or 5V if your module board requires it)
- GND -> GND
- TX -> GPIO16 (ESP32 RX2)
- RX -> GPIO17 (ESP32 TX2)

The sketch already uses:

```cpp
gpsSerial.begin(9600, SERIAL_8N1, 16, 17);
```

### 4.2 Configure sketch

```cpp
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* API_URL = "http://<LAPTOP_IP>:8000/api/location/update";
```

Example:

```cpp
const char* API_URL = "http://192.168.1.10:8000/api/location/update";
```

### 4.3 Flash and run
- Upload to ESP32
- Open Serial Monitor (115200)
- You should see HTTP POST status values (200 expected)

### 4.4 Verify in backend

```powershell
curl http://127.0.0.1:8000/api/location/latest
```

Also verify on dashboard map.

## 5) Quick End-to-End Test Checklist

1. Backend running on `0.0.0.0:8000`
2. Laptop, ESP32-CAM, and ESP32 GPS on same Wi-Fi
3. ESP32-CAM stream URL reachable in browser
4. `POST /api/cctv/config` successful
5. GPS uploader posts `200` to `/api/location/update`
6. Admin dashboard shows:
   - CCTV stream
   - live map location updates

## 6) Common Problems and Fixes

### 6.1 ESP32 cannot reach backend
- Cause: wrong API URL (`127.0.0.1` used in ESP32 sketch)
- Fix: use laptop LAN IP in `API_URL`

### 6.2 No CCTV image
- Cause: wrong stream URL or ESP32-CAM power issues
- Fix:
  - confirm URL in browser directly
  - stable 5V supply
  - update URL via `/api/cctv/config`

### 6.3 GPS always invalid/no movement
- Cause: no satellite lock
- Fix:
  - test near window/open sky
  - wait 1-5 minutes for first fix

### 6.4 Dashboard map not changing
- Cause: no recent GPS posts
- Fix:
  - check ESP32 serial HTTP status
  - call `/api/location/latest`

### 6.5 Firewall blocks incoming API
- Cause: Windows firewall blocks port 8000
- Fix:
  - allow Python/port 8000 on private network

## 7) Demo Mode Without Hardware

If hardware is unavailable during presentation:

```powershell
curl -Method Post -Uri http://127.0.0.1:8000/api/location/update -ContentType "application/json" -Body '{"latitude":28.6139,"longitude":77.2090,"speed_kmph":18.0,"source":"neo_gps"}'
```

Use any public MJPEG URL or local camera URL for CCTV config.

## 8) Final Push Checklist

1. Verify `.env` is not committed
2. Verify stream URL/IP in docs is example only
3. Run backend once and open dashboards
4. Commit docs + code
5. Push to remote
