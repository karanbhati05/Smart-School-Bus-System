const parentMap = L.map("parentMap").setView([20.5937, 78.9629], 5);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap"
}).addTo(parentMap);

let parentMarker = null;

function setMessage(text, isError = false) {
    const el = document.getElementById("parentMessage");
    el.textContent = text;
    el.style.color = isError ? "#b42318" : "#1f2a1f";
}

function renderAttendance(items) {
    const body = document.getElementById("parentAttendanceRows");
    body.innerHTML = "";

    for (const row of items) {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td>${row.status}</td>
            <td>${new Date(row.timestamp).toLocaleString()}</td>
            <td>${row.recognized_by}</td>
            <td>${row.confidence ? row.confidence.toFixed(2) : "N/A"}</td>
        `;
        body.appendChild(tr);
    }
}

function renderStudent(student) {
    const el = document.getElementById("studentProfile");
    el.innerHTML = `
        <p><strong>Name:</strong> ${student.name}</p>
        <p><strong>Roll Number:</strong> ${student.roll_number}</p>
        <p><strong>Parent:</strong> ${student.parent_name}</p>
        <p><strong>Contact:</strong> ${student.parent_contact}</p>
    `;
}

function renderLocation(location) {
    if (!location) {
        document.getElementById("parentLocationInfo").textContent = "Location unavailable";
        return;
    }

    const lat = location.latitude;
    const lng = location.longitude;
    const speed = location.speed_kmph ?? 0;
    document.getElementById("parentLocationInfo").textContent = `Lat: ${lat.toFixed(6)}, Lng: ${lng.toFixed(6)}, Speed: ${speed} km/h`;

    if (!parentMarker) {
        parentMarker = L.marker([lat, lng]).addTo(parentMap);
    } else {
        parentMarker.setLatLng([lat, lng]);
    }
    parentMap.setView([lat, lng], 15);
}

async function loadParentOverview(contact) {
    setMessage("Loading data...");
    const response = await fetch(`/api/overview/parent?contact=${encodeURIComponent(contact)}`);

    if (!response.ok) {
        const err = await response.json();
        setMessage(err.detail ?? "Could not load parent data", true);
        return;
    }

    const data = await response.json();
    renderStudent(data.student);
    renderAttendance(data.attendance);
    renderLocation(data.latest_location);
    setMessage("Data refreshed.");
}

document.getElementById("parentLookupForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const contact = document.getElementById("contactInput").value.trim();
    if (!contact) {
        setMessage("Contact number is required", true);
        return;
    }

    await loadParentOverview(contact);
});
