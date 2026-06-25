/**
 * MAINBRAIN Dashboard — real-time RF situational awareness visualization.
 * Connects to the FastAPI WebSocket for live detection updates.
 */

// ─── Configuration ──────────────────────────────────────────────────────────

const API_BASE = window.location.hostname === 'localhost'
    ? 'http://localhost:8000'
    : `${window.location.protocol}//${window.location.host}`;

const WS_URL = API_BASE.replace('http', 'ws') + '/ws/stream';

// ─── Map Setup (Leaflet) ────────────────────────────────────────────────────

const map = L.map('map', {
    center: [39.9, 32.8],  // Default: Ankara
    zoom: 6,
    zoomControl: false,
    preferCanvas: true,
});

L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; OpenStreetMap &copy; CARTO',
    subdomains: 'abcd',
    maxZoom: 19,
}).addTo(map);

L.control.zoom({ position: 'bottomright' }).addTo(map);

// Detection markers layer
const detectionsLayer = L.layerGroup().addTo(map);
const sensorLayer = L.layerGroup().addTo(map);

// ─── State ──────────────────────────────────────────────────────────────────

let detections = [];
let ws = null;
let pingInterval = null;

// ─── WebSocket ──────────────────────────────────────────────────────────────

function connectWebSocket() {
    if (pingInterval) {
        clearInterval(pingInterval);
        pingInterval = null;
    }

    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
        document.getElementById('ws-status').className = 'status-dot online';
        pingInterval = setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ type: 'ping' }));
            }
        }, 30000);
    };

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === 'detection') {
            handleDetection(msg.data);
        } else if (msg.type === 'spectrum') {
            updateSpectrum(msg.data);
        }
    };

    ws.onclose = () => {
        document.getElementById('ws-status').className = 'status-dot offline';
        if (pingInterval) {
            clearInterval(pingInterval);
            pingInterval = null;
        }
        setTimeout(connectWebSocket, 3000);
    };

    ws.onerror = () => ws.close();
}

// ─── Detection Handling ─────────────────────────────────────────────────────

function handleDetection(detection) {
    detections.unshift(detection);
    if (detections.length > 500) detections = detections.slice(0, 500);

    updateDetectionList();
    updateMap(detection);
    document.getElementById('detection-count').textContent = `${detections.length} detections`;
}

function updateDetectionList() {
    const container = document.getElementById('detection-list');
    const header = '<h3>Recent Detections</h3>';
    const items = detections.slice(0, 50).map(d => `
        <div class="detection-item" onclick="focusDetection('${d.id}')">
            <div class="freq">${(d.center_freq_hz / 1e6).toFixed(3)} MHz</div>
            <div class="type">${d.signal_type} · <span class="power">${d.power_dbm.toFixed(1)} dBm</span></div>
            <span class="threat-badge threat-${d.threat_level}">${d.threat_level.toUpperCase()}</span>
        </div>
    `).join('');
    container.innerHTML = header + items;
}

function updateMap(detection) {
    if (!detection.location) return;

    const { latitude, longitude } = detection.location;
    const color = getThreatColor(detection.threat_level);

    const marker = L.circleMarker([latitude, longitude], {
        radius: 6,
        fillColor: color,
        color: color,
        weight: 1,
        opacity: 0.8,
        fillOpacity: 0.6,
    });

    marker.bindPopup(`
        <b>${(detection.center_freq_hz / 1e6).toFixed(3)} MHz</b><br>
        Type: ${detection.signal_type}<br>
        Power: ${detection.power_dbm.toFixed(1)} dBm<br>
        Confidence: ${(detection.confidence * 100).toFixed(0)}%<br>
        Threat: ${detection.threat_level}
    `);

    detectionsLayer.addLayer(marker);

    // Keep only last 200 markers
    const layers = detectionsLayer.getLayers();
    if (layers.length > 200) {
        detectionsLayer.removeLayer(layers[0]);
    }
}

function getThreatColor(level) {
    const colors = {
        none: '#6b7280',
        low: '#34d399',
        medium: '#fbbf24',
        high: '#f87171',
        critical: '#fb7185',
    };
    return colors[level] || '#6b7280';
}

function focusDetection(id) {
    const d = detections.find(det => det.id === id);
    if (d && d.location) {
        map.setView([d.location.latitude, d.location.longitude], 14);
    }
}

// ─── Spectrum Waterfall ─────────────────────────────────────────────────────

const specCanvas = document.getElementById('spectrum-canvas');
const specCtx = specCanvas.getContext('2d');
let waterfallData = [];

function resizeCanvas() {
    const parent = specCanvas.parentElement;
    specCanvas.width = parent.clientWidth;
    specCanvas.height = parent.clientHeight;
}

function updateSpectrum(data) {
    if (!data || !data.power_db) return;

    waterfallData.push(data.power_db);
    if (waterfallData.length > specCanvas.height) {
        waterfallData.shift();
    }
    drawWaterfall();
}

function drawWaterfall() {
    const { width, height } = specCanvas;
    specCtx.clearRect(0, 0, width, height);

    for (let row = 0; row < waterfallData.length; row++) {
        const psd = waterfallData[row];
        const binWidth = width / psd.length;
        for (let col = 0; col < psd.length; col++) {
            const normalized = Math.max(0, Math.min(1, (psd[col] + 80) / 60));
            specCtx.fillStyle = viridisColor(normalized);
            specCtx.fillRect(col * binWidth, row, binWidth + 1, 1);
        }
    }
}

function viridisColor(t) {
    // Simplified viridis colormap
    const r = Math.round(255 * Math.min(1, Math.max(0, 1.5 * t - 0.5)));
    const g = Math.round(255 * Math.min(1, Math.max(0, t < 0.5 ? 2 * t : 2 - 2 * t)));
    const b = Math.round(255 * Math.min(1, Math.max(0, 1 - 1.5 * t)));
    return `rgb(${68 + r * 0.5}, ${1 + g * 0.8}, ${84 + b * 0.6})`;
}

// ─── Fetch initial data ─────────────────────────────────────────────────────

async function fetchInitialData() {
    try {
        const resp = await fetch(`${API_BASE}/api/detections?limit=100`);
        if (resp.ok) {
            const data = await resp.json();
            data.forEach(handleDetection);
        }
    } catch (e) {
        console.warn('Could not fetch initial detections:', e);
    }

    try {
        const resp = await fetch(`${API_BASE}/api/sensors`);
        if (resp.ok) {
            const sensors = await resp.json();
            document.getElementById('sensor-count').textContent = `${sensors.length} sensors`;
            sensors.forEach(renderSensor);
        }
    } catch (e) {
        console.warn('Could not fetch sensors:', e);
    }
}

function renderSensor(sensor) {
    const container = document.getElementById('sensor-list');
    const card = document.createElement('div');
    card.className = 'sensor-card';
    card.innerHTML = `
        <div class="name">${sensor.sensor_id}</div>
        <div>${sensor.device_type} · ${(sensor.center_freq_hz / 1e6).toFixed(1)} MHz</div>
        <div>${sensor.is_online ? '🟢 Online' : '🔴 Offline'}</div>
    `;
    container.appendChild(card);

    if (sensor.location) {
        const marker = L.marker([sensor.location.latitude, sensor.location.longitude], {
            icon: L.divIcon({
                className: 'sensor-icon',
                html: '<div style="width:12px;height:12px;background:#58a6ff;border-radius:50%;border:2px solid #0d1117;"></div>',
            }),
        });
        marker.bindPopup(`<b>Sensor: ${sensor.sensor_id}</b><br>${sensor.device_type}`);
        sensorLayer.addLayer(marker);
    }
}

// ─── Init ───────────────────────────────────────────────────────────────────

window.addEventListener('resize', resizeCanvas);
window.addEventListener('load', () => {
    resizeCanvas();
    fetchInitialData();
    connectWebSocket();
});

// Expose for onclick handlers
window.focusDetection = focusDetection;
