<div align="center">

# 🌳 Forest Change Detection AI

**Satellite-powered deforestation & reforestation monitoring, anywhere on Earth.**

Detect forest gain and loss between any two dates using Sentinel-2 imagery
processed through Google Earth Engine — with an interactive map, AI-generated
insights, and downloadable PDF reports.

*An original project inspired by the concepts behind Google's Earth AI initiative.*

[![CI](https://github.com/<your-username>/Forest-Change-Detection-AI/actions/workflows/test.yml/badge.svg)](https://github.com/<your-username>/Forest-Change-Detection-AI/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io/)
[![Google Earth Engine](https://img.shields.io/badge/powered%20by-Google%20Earth%20Engine-34a853.svg)](https://earthengine.google.com/)

</div>

---

## 📖 Overview

Forest Change Detection AI lets you search for **any location on Earth**,
choose a **before** and **after** date, and instantly visualize how forest
cover has changed in that region using free, publicly available **Sentinel-2**
satellite imagery. The app computes **NDVI (vegetation health index)** for
both periods, classifies forest vs. non-forest, detects **gain and loss**
zones, and generates a plain-language AI summary plus a professional PDF
report — all from your browser.

## ✨ Features

| Feature | Description |
|---|---|
| 🔎 Location Search | Search any place name worldwide via geocoding |
| 📅 Before / After Dates | Pick any two dates since Sentinel-2 launched (2015) |
| 🛰️ Sentinel-2 Retrieval | Cloud-masked, median composites via Google Earth Engine |
| 🌿 NDVI Computation | Vegetation index computed from NIR/Red bands |
| 🌲 Forest Gain/Loss Detection | Threshold + delta-based change classification |
| 🗺️ Interactive Map | Folium map with togglable layers, legend, fullscreen & measuring tools |
| 📊 Statistics Dashboard | Area breakdowns, percentages, NDVI deltas |
| 🧠 AI Summary | Auto-generated narrative, key findings & recommendations |
| 📄 PDF Report | Multi-page report with charts, tables & methodology |
| 🌙 Dark Mode | Toggle-able dark theme |
| 📱 Mobile Friendly | Responsive layout for phones & tablets |
| ⚠️ Error Handling | Friendly messages for bad locations, dates, or EE failures |
| ⏳ Loading Animations | Progress bar with step-by-step status updates |

## 🖼️ Screenshots

> Place your own screenshots in the `screenshots/` folder and reference them here.

```
screenshots/
├── dashboard.png
├── map-view.png
└── pdf-report.png
```

## 🏗️ Architecture

See [`docs/architecture.md`](docs/architecture.md) for full system, data-flow,
and sequence diagrams (Mermaid).

```
┌─────────────┐     ┌──────────────────┐     ┌────────────────────┐
│  Streamlit  │────▶│  app.py Pipeline │────▶│  utils/*.py Modules │
│     UI      │◀────│   Orchestrator   │◀────│  (EE, Map, AI, PDF) │
└─────────────┘     └──────────────────┘     └──────────┬──────────┘
                                                         │
                                              ┌──────────▼──────────┐
                                              │ Google Earth Engine │
                                              │  (Sentinel-2 SR)    │
                                              └─────────────────────┘
```

## 📁 Project Structure

```
Forest-Change-Detection-AI/
│
├── app.py                     # Main Streamlit application
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── LICENSE                    # MIT License
├── .gitignore
├── .env.example                # Environment variable template
│
├── assets/
│   ├── logo.png               # App logo
│   └── styles.css             # Custom CSS (dark mode, responsive design)
│
├── utils/
│   ├── __init__.py
│   ├── ee_functions.py        # Earth Engine: imagery, NDVI, change detection
│   ├── map_utils.py           # Folium interactive map builder
│   ├── ai_summary.py          # AI-style narrative summary generator
│   ├── report_generator.py    # FPDF2 PDF report builder
│   └── helpers.py             # Geocoding, validation, formatting utilities
│
├── tests/
│   └── test_helpers.py        # Unit tests for pure utility functions
│
├── screenshots/                # App screenshots for documentation
│
├── docs/
│   ├── architecture.md        # System architecture + Mermaid diagrams
│   ├── installation.md        # Setup & Google Earth Engine auth guide
│   └── deployment.md          # Streamlit Cloud deployment guide
│
└── .github/
    └── workflows/
        └── test.yml            # CI: lint + unit tests on every push/PR
```

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/<your-username>/Forest-Change-Detection-AI.git
cd Forest-Change-Detection-AI

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Authenticate Google Earth Engine (one-time)
python -c "import ee; ee.Authenticate()"

# 5. Run the app
streamlit run app.py
```

Then open **http://localhost:8501** in your browser.

📘 For full setup details (including service-account auth for servers/CI),
see [`docs/installation.md`](docs/installation.md).

## ☁️ Deployment

Ready-to-use guide for Streamlit Community Cloud, Docker, and other targets:
see [`docs/deployment.md`](docs/deployment.md).

```bash
# Example: Docker
docker build -t forest-change-detection-ai .
docker run -p 8501:8501 --env-file .env forest-change-detection-ai
```

## 🧪 Running Tests

```bash
pip install pytest pytest-cov
pytest tests/ -v --cov=utils
```

CI automatically lints and tests every push/PR via
[`.github/workflows/test.yml`](.github/workflows/test.yml).

## 🧠 How It Works (Methodology)

1. **Geocoding** — the location query is resolved to coordinates via Nominatim/OpenStreetMap.
2. **AOI Construction** — a square bounding box is built around the coordinates.
3. **Imagery Retrieval** — Sentinel-2 Level-2A Surface Reflectance images are
   queried for a configurable window around each date, filtered by cloud
   cover, and masked using the `s2cloudless` probability collection.
4. **Compositing** — a median composite is built per period to reduce noise
   and residual cloud artifacts.
5. **NDVI** — computed as `(NIR - Red) / (NIR + Red)` using Sentinel-2 bands
   B8 and B4.
6. **Forest Classification** — pixels are classified as forest/non-forest
   using an NDVI threshold (default `0.4`).
7. **Change Detection** — gain/loss are flagged where classification differs
   between periods **and** the NDVI delta exceeds a noise-filtering threshold.
8. **Statistics** — `ee.Reducer.sum()`/`mean()` over `ee.Image.pixelArea()`
   compute real-world areas (m² → ha → km²) for each category.
9. **AI Summary** — a deterministic narrative engine converts statistics into
   plain-language findings and recommendations (extensible to a true LLM API).
10. **PDF Report** — `fpdf2` + `matplotlib` render a professional, multi-page
    report for download.

## ⚠️ Disclaimer

This tool is intended for preliminary environmental monitoring and
educational purposes. Always validate results against ground-truth data,
higher-resolution imagery, or official government/NGO sources before making
legal, regulatory, or policy decisions.

## 🤝 Contributing

Contributions are welcome! Please open an issue or pull request. Ensure new
code includes type hints, docstrings, and (where applicable) unit tests in
`tests/`.

## 📄 License

This project is licensed under the [MIT License](LICENSE).

## 🔮 Future Improvements

- Support for user-drawn custom polygon AOIs (instead of only square bounding boxes)
- Time-series charting across many dates (not just two snapshots)
- Integration with a real generative LLM API for richer AI summaries
- Support for additional satellite sources (Landsat, PlanetScope) for longer historical baselines
- Automated alerting (email/Slack webhook) when loss exceeds a configurable threshold
- Export to GeoTIFF / Shapefile for GIS professionals
- User accounts with saved analysis history
