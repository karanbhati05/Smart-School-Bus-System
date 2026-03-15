const map = L.map("map").setView([20.5937, 78.9629], 5);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap"
}).addTo(map);

let locationMarker = null;
let browserStream = null;
let browserCaptureTimer = null;

function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

function clearOverlay() {
    const overlay = document.getElementById("webcamOverlayCanvas");
    const ctx = overlay.getContext("2d");
    ctx.clearRect(0, 0, overlay.width || 0, overlay.height || 0);
}

function drawDetections(detections, sourceWidth, sourceHeight) {
    const overlay = document.getElementById("webcamOverlayCanvas");
    const video = document.getElementById("browserWebcam");
    if (!overlay || !video || !sourceWidth || !sourceHeight) {
        return;
    }

    overlay.width = sourceWidth;
    overlay.height = sourceHeight;

    const ctx = overlay.getContext("2d");
    ctx.clearRect(0, 0, overlay.width, overlay.height);
    ctx.lineWidth = 2;
    ctx.font = "16px Trebuchet MS";

    for (const det of detections || []) {
        const loc = det.location || {};
        const left = Number(loc.left || 0);
        const top = Number(loc.top || 0);
        const right = Number(loc.right || 0);
        const bottom = Number(loc.bottom || 0);
        const width = Math.max(0, right - left);
        const height = Math.max(0, bottom - top);

        const isKnown = det.label && det.label !== "unknown";
        const score = Number(det.confidence || 0);
        const scorePct = `${(score * 100).toFixed(1)}%`;
        const text = `${det.label || "unknown"} | ${scorePct}`;

        ctx.strokeStyle = isKnown ? "#00d26a" : "#ff4d4d";
        ctx.fillStyle = isKnown ? "#00d26a" : "#ff4d4d";
        ctx.strokeRect(left, top, width, height);

        const textY = Math.max(18, top - 8);
        const textWidth = ctx.measureText(text).width;
        ctx.fillRect(left, textY - 16, textWidth + 10, 20);
        ctx.fillStyle = "#0b0b0b";
        ctx.fillText(text, left + 5, textY - 1);
    }
}

async function diagnoseCameraEnvironment() {
    if (!window.isSecureContext) {
        setWebcamStatus("Camera blocked: page is not in a secure context (use http://127.0.0.1:8000).", true);
        logWebcamEvent("Secure context missing");
        return;
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setWebcamStatus("Camera API unavailable in this browser. Open dashboard in Chrome or Edge.", true);
        logWebcamEvent("getUserMedia not supported");
        return;
    }

    if (navigator.permissions && navigator.permissions.query) {
        try {
            const state = await navigator.permissions.query({ name: "camera" });
            if (state.state === "denied") {
                setWebcamStatus("Camera permission is blocked in browser site settings.", true);
                logWebcamEvent("Camera permission state: denied");
            } else if (state.state === "granted") {
                setWebcamStatus("Camera permission already granted. Click Start Webcam.");
                logWebcamEvent("Camera permission state: granted");
            } else {
                setWebcamStatus("Click Start Webcam to request camera permission.");
                logWebcamEvent("Camera permission state: prompt");
            }
        } catch {
            setWebcamStatus("Click Start Webcam to request camera permission.");
        }
    } else {
        setWebcamStatus("Click Start Webcam to request camera permission.");
    }
}

function logWebcamEvent(message) {
    const list = document.getElementById("webcamEvents");
    const li = document.createElement("li");
    li.textContent = `${new Date().toLocaleTimeString()} - ${message}`;
    list.prepend(li);
    while (list.children.length > 8) {
        list.removeChild(list.lastChild);
    }
}

function setWebcamStatus(message, isError = false) {
    const status = document.getElementById("webcamStatus");
    status.textContent = message;
    status.style.color = isError ? "#b42318" : "#1f2a1f";
}

function setRegistrationStatus(message, isError = false) {
    const status = document.getElementById("registrationStatus");
    if (!status) {
        return;
    }
    status.textContent = message;
    status.style.color = isError ? "#b42318" : "#1f2a1f";
}

async function ensureWebcamActive() {
    if (!browserStream) {
        await startBrowserWebcam();
    }

    const video = document.getElementById("browserWebcam");
    const start = Date.now();
    while ((!video.videoWidth || !video.videoHeight) && Date.now() - start < 5000) {
        await sleep(120);
    }

    if (!video.videoWidth || !video.videoHeight) {
        throw new Error("Webcam did not become ready");
    }
}

async function captureRegistrationSamples(sampleCount = 6, intervalMs = 500) {
    await ensureWebcamActive();
    const video = document.getElementById("browserWebcam");
    const canvas = document.getElementById("browserCaptureCanvas");
    const ctx = canvas.getContext("2d");
    const samples = [];

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    for (let i = 0; i < sampleCount; i += 1) {
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
        if (blob) {
            samples.push(new File([blob], `sample_${i + 1}.jpg`, { type: "image/jpeg" }));
        }
        setRegistrationStatus(`Capturing samples: ${i + 1}/${sampleCount}`);
        await sleep(intervalMs);
    }

    return samples;
}

async function registerStudentFromWebcam(event) {
    event.preventDefault();

    const name = document.getElementById("regName")?.value.trim() || "";
    const roll = document.getElementById("regRoll")?.value.trim() || "";
    const parentName = document.getElementById("regParentName")?.value.trim() || "";
    const parentContact = document.getElementById("regParentContact")?.value.trim() || "";

    if (!name || !roll || !parentName || !parentContact) {
        setRegistrationStatus("Please fill all registration fields.", true);
        return;
    }

    const button = document.getElementById("registerFromWebcamBtn");
    if (button) {
        button.disabled = true;
    }

    try {
        setRegistrationStatus("Preparing webcam and capturing samples...");
        const files = await captureRegistrationSamples(6, 500);
        if (files.length < 3) {
            setRegistrationStatus("Could not capture enough valid samples. Try again.", true);
            return;
        }

        const body = new FormData();
        body.append("name", name);
        body.append("roll_number", roll);
        body.append("parent_name", parentName);
        body.append("parent_contact", parentContact);

        for (const file of files) {
            body.append("sample_images", file);
        }

        setRegistrationStatus("Uploading samples and training model...");
        const response = await fetch("/api/attendance/register-student-webcam", {
            method: "POST",
            body
        });

        let payload = null;
        try {
            payload = await response.json();
        } catch {
            payload = null;
        }

        if (!response.ok) {
            const detail = payload?.detail || "Registration failed";
            setRegistrationStatus(detail, true);
            logWebcamEvent(`Registration failed: ${detail}`);
            return;
        }

        setRegistrationStatus(`Student registered: ${payload.face_label} (${payload.sample_count} samples).`);
        logWebcamEvent(`Registered ${name} with label ${payload.face_label}`);
        await tick();
    } catch (error) {
        setRegistrationStatus(`Registration error: ${error.message || "Unknown error"}`, true);
    } finally {
        if (button) {
            button.disabled = false;
        }
    }
}

async function sendBrowserFrame() {
    const video = document.getElementById("browserWebcam");
    if (!video.videoWidth || !video.videoHeight) {
        return;
    }

    const canvas = document.getElementById("browserCaptureCanvas");
    const ctx = canvas.getContext("2d");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
    if (!blob) {
        return;
    }

    const body = new FormData();
    body.append("image", blob, "browser_frame.jpg");

    try {
        const response = await fetch("/api/attendance/recognize-image?min_confidence=0.20", {
            method: "POST",
            body
        });
        if (!response.ok) {
            setWebcamStatus("Webcam processing failed", true);
            return;
        }

        const data = await response.json();
        drawDetections(data.detections, canvas.width, canvas.height);

        if (Array.isArray(data.detections) && data.detections.length === 0) {
            setWebcamStatus("No face detected. Move closer and improve lighting.", true);
            return;
        }

        if ((data.known_count ?? 0) === 0) {
            setWebcamStatus("Face seen, but not confidently matched yet.", true);
            return;
        }

        if (data.marked && data.marked.length > 0) {
            const names = data.marked.map((row) => `${row.label} (${Number(row.confidence).toFixed(2)})`);
            logWebcamEvent(`Marked: ${names.join(", ")}`);
            setWebcamStatus("Webcam running and marking attendance.");
            await tick();
        } else {
            const recognized = (data.detections || [])
                .filter((row) => row.label && row.label !== "unknown")
                .map((row) => `${row.label} (${Number(row.confidence || 0).toFixed(2)})`);
            if (recognized.length > 0) {
                logWebcamEvent(`Recognized: ${recognized.join(", ")} (already marked/cooldown)`);
            }
            setWebcamStatus("Recognized face detected. Waiting for cooldown or already marked.");
        }
    } catch (error) {
        setWebcamStatus("Webcam request error", true);
    }
}

async function startBrowserWebcam() {
    if (browserStream) {
        return;
    }

    try {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            setWebcamStatus("Camera API unavailable. Open in Chrome/Edge external browser.", true);
            logWebcamEvent("Cannot request camera: getUserMedia unavailable");
            return;
        }

        try {
            browserStream = await navigator.mediaDevices.getUserMedia({
                video: { facingMode: "user", width: { ideal: 960 }, height: { ideal: 540 } },
                audio: false
            });
        } catch {
            // Fallback for devices that fail with detailed constraints.
            browserStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        }

        const video = document.getElementById("browserWebcam");
        video.srcObject = browserStream;
        video.onloadedmetadata = () => {
            const overlay = document.getElementById("webcamOverlayCanvas");
            overlay.width = video.videoWidth;
            overlay.height = video.videoHeight;
            clearOverlay();
        };
        setWebcamStatus("Webcam running. Capturing frames every 2 seconds.");
        logWebcamEvent("Webcam started");
        browserCaptureTimer = setInterval(sendBrowserFrame, 2000);
    } catch (error) {
        const errorName = error && error.name ? error.name : "UnknownError";
        const errorMessage = error && error.message ? error.message : "No details";
        setWebcamStatus(`Webcam start failed: ${errorName}`, true);
        logWebcamEvent(`Webcam start failed: ${errorName} - ${errorMessage}`);
    }
}

function stopBrowserWebcam() {
    if (browserCaptureTimer) {
        clearInterval(browserCaptureTimer);
        browserCaptureTimer = null;
    }

    if (browserStream) {
        for (const track of browserStream.getTracks()) {
            track.stop();
        }
        browserStream = null;
    }

    const video = document.getElementById("browserWebcam");
    video.srcObject = null;
    clearOverlay();
    setWebcamStatus("Webcam is off.");
    logWebcamEvent("Webcam stopped");
}

async function resetAttendanceToday() {
    const confirmReset = window.confirm("Reset today's attendance records?");
    if (!confirmReset) {
        return;
    }

    try {
        const response = await fetch("/api/attendance/reset-records?scope=today", { method: "POST" });
        if (!response.ok) {
            logWebcamEvent("Failed to reset attendance records");
            return;
        }

        const data = await response.json();
        logWebcamEvent(`Reset done: deleted ${data.deleted_count} record(s)`);
        await tick();
    } catch {
        logWebcamEvent("Reset request failed");
    }
}

async function loadOverview() {
    const response = await fetch("/api/overview/admin");
    if (!response.ok) {
        return;
    }

    const data = await response.json();
    document.getElementById("totalStudents").textContent = data.total_students;
    document.getElementById("markedToday").textContent = data.marked_today;
    document.getElementById("attendancePercent").textContent = `${data.attendance_percent}%`;

    document.getElementById("cctvFrame").src = data.cctv_stream_url;

    if (data.latest_location) {
        const lat = data.latest_location.latitude;
        const lng = data.latest_location.longitude;
        const speed = data.latest_location.speed_kmph ?? 0;
        const info = `Lat: ${lat.toFixed(6)}, Lng: ${lng.toFixed(6)}, Speed: ${speed} km/h`;
        document.getElementById("locationInfo").textContent = info;

        if (!locationMarker) {
            locationMarker = L.marker([lat, lng]).addTo(map);
        } else {
            locationMarker.setLatLng([lat, lng]);
        }
        map.setView([lat, lng], 15);
    }
}

async function loadAttendance() {
    const response = await fetch("/api/attendance/records?limit=25");
    if (!response.ok) {
        return;
    }

    const rows = await response.json();
    const body = document.getElementById("attendanceRows");
    body.innerHTML = "";

    for (const item of rows) {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td>${item.student_name}</td>
            <td>${item.roll_number}</td>
            <td>${item.status}</td>
            <td>${new Date(item.timestamp).toLocaleString()}</td>
            <td>${item.recognized_by}</td>
        `;
        body.appendChild(tr);
    }
}

async function tick() {
    await Promise.all([loadOverview(), loadAttendance()]);
}

tick();
setInterval(tick, 5000);
diagnoseCameraEnvironment();

document.getElementById("startWebcamBtn")?.addEventListener("click", startBrowserWebcam);
document.getElementById("stopWebcamBtn")?.addEventListener("click", stopBrowserWebcam);
document.getElementById("resetAttendanceBtn")?.addEventListener("click", resetAttendanceToday);
document.getElementById("registerStudentForm")?.addEventListener("submit", registerStudentFromWebcam);
window.addEventListener("beforeunload", stopBrowserWebcam);
