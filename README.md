# MAINBRAIN — Passive RF Situational Awareness Platform

> Real-time spectrum capture, AI-driven signal classification, geolocation, and visualization.

---

## Legal Disclaimer

**THIS SOFTWARE IS PROVIDED FOR EDUCATIONAL AND RESEARCH PURPOSES ONLY.**

- This platform is designed exclusively for **passive reception and monitoring** of radio frequency signals.
- It does **NOT** transmit, jam, spoof, or interfere with any radio signals.
- Users are solely responsible for ensuring compliance with all applicable local, national, and international laws and regulations regarding radio frequency monitoring, including but not limited to:
  - ITU Radio Regulations
  - FCC Part 15 (USA)
  - ETSI regulations (EU)
  - Local telecommunications and privacy laws
- Unauthorized interception of private communications is illegal in most jurisdictions.
- The authors and contributors assume **NO liability** for misuse of this software.
- By using this software, you agree that you will only use it in compliance with all applicable laws.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        MAINBRAIN Platform                             │
├─────────────┬──────────────┬────────────────┬───────────────────────┤
│  Hardware   │  Transport   │  Intelligence  │   Visualization       │
│  Abstraction│  Layer       │  Layer         │   & Interface         │
├─────────────┼──────────────┼────────────────┼───────────────────────┤
│ HackRF One  │ ZeroMQ (IQ)  │ TorchSig ML    │ FastAPI REST/WS       │
│ LimeSDR-USB │ Apache Kafka │ Spectrum FFT   │ Leaflet 2D Map        │
│ RTL-SDR     │ Redis Pub/Sub│ Peak Detection │ CesiumJS 3D Globe     │
│ KrakenSDR   │ sdrdaemon    │ RadioML Models │ Waterfall Display     │
│ File Replay │              │ Energy Detect  │ Real-time Dashboard   │
├─────────────┼──────────────┼────────────────┼───────────────────────┤
│  Monitoring │  Standards   │ Orchestration  │   Infrastructure      │
├─────────────┼──────────────┼────────────────┼───────────────────────┤
│ readsb/ADSB │ SigMF Archive│ Node-RED Flows │ Docker Compose        │
│ Kismet WiFi │              │ Event Pipeline │ Kafka + Zookeeper     │
│ rtl_433 ISM │              │ Alert Routing  │ Redis                 │
│ SatDump Sat │              │                │ Nginx Frontend        │
└─────────────┴──────────────┴────────────────┴───────────────────────┘
```

## Features

### 1. Hardware Abstraction (Receive-Only)
- Unified SoapySDR-based driver interface for HackRF One, LimeSDR-USB, RTL-SDR
- KrakenSDR 5-channel coherent receiver for Direction of Arrival (DoA)
- File-based IQ replay for testing and development
- Configurable center frequency, sample rate, and gain

### 2. Data Transport & Messaging
- **ZeroMQ**: Low-latency IQ sample streaming between processes
- **Apache Kafka**: Reliable detection/classification event streaming
- **Redis**: Real-time state cache, pub/sub for dashboard updates
- **sdrdaemon** compatible: receive IQ streams from remote SDR nodes

### 3. AI Signal Classification
- **TorchSig** deep learning models for automatic modulation recognition
- **RadioML** dataset support for training custom classifiers
- Energy-based detection fallback when no ML model is loaded
- 16+ modulation class recognition (OOK, BPSK, QPSK, QAM, OFDM, FM, etc.)

### 4. Spectrum Analysis
- Real-time FFT / Power Spectral Density (Welch's method)
- Automatic peak detection with bandwidth estimation
- Spectrogram generation for time-frequency analysis
- GPU acceleration ready (cuSignal / CuPy)

### 5. Passive Monitoring
- **ADS-B** (1090 MHz): Aircraft tracking via readsb/dump1090
- **Kismet**: Passive Wi-Fi/Bluetooth environment mapping
- **rtl_433**: ISM-band device monitoring (433/868/915 MHz sensors, remotes, etc.)
- **KrakenSDR**: Radio direction finding and emitter triangulation
- **SatDump**: Satellite signal reception and decoding

### 6. Visualization & Interface
- **Leaflet**: 2D dark-themed map with real-time detection overlay
- **CesiumJS**: 3D globe visualization (optional)
- **FastAPI**: REST API + WebSocket real-time streaming
- Spectrum waterfall canvas display
- Threat-level color coding and alerting

### 7. Data Archiving (SigMF)
- Record IQ captures in standard Signal Metadata Format
- Searchable archive with metadata indexing
- Replay archived recordings through the pipeline

### 8. Orchestration (Node-RED)
- Visual flow-based automation for detection routing
- Threat-level filtering and alert escalation
- Custom integration nodes for external systems

---

## Quick Start

### Prerequisites
- Python 3.10+
- Docker & Docker Compose (for infrastructure services)
- SDR hardware (HackRF, LimeSDR, RTL-SDR) OR sample IQ files for testing

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_ORG/mainbrain.git
cd mainbrain

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# For ML classification support:
pip install -e ".[ml]"

# For GPU acceleration:
pip install -e ".[gpu]"
```

### Start Infrastructure

```bash
# Start Redis, Kafka, Node-RED
docker-compose up -d redis kafka nodered
```

### Run the API Server

```bash
# Development mode
python -m uvicorn src.visualization.api:app --reload --port 8000

# Or via CLI:
mainbrain serve --reload
```

### Run the Signal Pipeline

```bash
# With file-based IQ source (for testing):
SDR_DEVICE_TYPE=file SDR_IQ_FILE_PATH=data/sample.iq mainbrain pipeline

# With HackRF hardware:
SDR_DEVICE_TYPE=hackrf SDR_CENTER_FREQ_HZ=433000000 mainbrain pipeline
```

### Access the Dashboard

Open `http://localhost:3000` (via Docker) or serve `frontend/index.html` directly.

---

## Project Structure

```
mainbrain/
├── src/
│   ├── core/              # Configuration, models, event bus
│   ├── hardware/          # SDR device drivers (receive-only)
│   ├── transport/         # ZeroMQ, Kafka, Redis transport
│   ├── classification/    # ML classifier, spectrum analysis
│   ├── monitoring/        # ADS-B, Kismet, rtl_433, KrakenSDR
│   ├── orchestration/     # Pipeline coordinator, Node-RED integration
│   └── visualization/     # FastAPI app, SigMF archiver
├── frontend/              # Dashboard (Leaflet + CesiumJS)
├── config/                # Node-RED flows, example env
├── tests/                 # Unit and integration tests
├── docker-compose.yml     # Infrastructure services
├── Dockerfile             # API server container
└── pyproject.toml         # Python project configuration
```

---

## Configuration

All settings are configurable via environment variables. See `config/example.env` for a complete reference.

| Variable | Default | Description |
|----------|---------|-------------|
| `SDR_DEVICE_TYPE` | `hackrf` | Device driver: hackrf, limesdr, rtlsdr, file |
| `SDR_CENTER_FREQ_HZ` | `433000000` | Tuned center frequency |
| `SDR_SAMPLE_RATE_HZ` | `2000000` | Sample rate |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | Kafka broker address |
| `REDIS_HOST` | `localhost` | Redis server address |
| `CLASSIFIER_MODEL_PATH` | `models/torchsig_classifier.pt` | Path to ML model |
| `CLASSIFIER_DEVICE` | `cpu` | Inference device (cpu/cuda) |

---

## Component References

| Component | Source | Role in MAINBRAIN |
|-----------|--------|-------------------|
| HackRF One | [greatscottgadgets/hackrf](https://github.com/greatscottgadgets/hackrf) | SDR receiver hardware |
| LimeSDR-USB | [myriadrf/LimeSDR-USB](https://github.com/myriadrf/LimeSDR-USB) | SDR receiver hardware |
| KrakenSDR | [krakenrf/krakensdr_docs](https://github.com/krakenrf/krakensdr_docs) | Direction finding |
| sdrdaemon | [f4exb/sdrdaemon](https://github.com/f4exb/sdrdaemon) | Remote IQ streaming |
| pyzmq | [zeromq/pyzmq](https://github.com/zeromq/pyzmq) | Low-latency IQ transport |
| Apache Kafka | [apache/kafka](https://github.com/apache/kafka) | Event streaming |
| Redis | [redis/redis](https://github.com/redis/redis) | State cache & pub/sub |
| SigMF | [sigmf/SigMF](https://github.com/sigmf/SigMF) | IQ recording standard |
| cuSignal | [rapidsai/cusignal](https://github.com/rapidsai/cusignal) | GPU DSP acceleration |
| Inspectrum | [miek/inspectrum](https://github.com/miek/inspectrum) | Signal visualization |
| IQEngine | [IQEngine/IQEngine](https://github.com/IQEngine/IQEngine) | IQ analysis tool |
| Leaflet | [Leaflet/Leaflet](https://github.com/Leaflet/Leaflet) | 2D map visualization |
| CesiumJS | [CesiumGS/cesium](https://github.com/CesiumGS/cesium) | 3D globe visualization |
| FastAPI | [tiangolo/fastapi](https://github.com/tiangolo/fastapi) | REST/WebSocket API |
| TorchSig | [TorchSig/TorchSig](https://github.com/TorchSig/TorchSig) | Signal classification ML |
| RadioML | [radioML/dataset](https://github.com/radioML/dataset) | Training datasets |
| readsb | [wiedehopf/readsb](https://github.com/wiedehopf/readsb) | ADS-B decoder |
| Kismet | [kismetwireless/kismet](https://github.com/kismetwireless/kismet) | Wireless monitoring |
| rtl_433 | [merbanan/rtl_433](https://github.com/merbanan/rtl_433) | ISM band decoder |
| Node-RED | [node-red/node-red](https://github.com/node-red/node-red) | Flow automation |
| SatDump | [SatDump/SatDump](https://github.com/SatDump/SatDump) | Satellite decoding |
| SDRangel | [f4exb/sdrangel](https://github.com/f4exb/sdrangel) | SDR GUI/processing |

---

## Testing

```bash
# Run unit tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=term-missing
```

---

## License

MIT License — See [LICENSE](LICENSE) for details.

---

## Contributing

Contributions welcome! Please read the architecture overview above and ensure any additions:
1. Are **receive-only** (no transmission capabilities)
2. Follow the existing code patterns
3. Include unit tests
4. Update documentation
