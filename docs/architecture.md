# 🏗️ Project Architecture — Forest Change Detection AI

This document describes the system architecture, data flow, and sequence of
operations for the Forest Change Detection AI application.

## 1. High-Level Architecture

```mermaid
graph TB
    subgraph Client["🖥️ Client Layer"]
        UI[Streamlit Web UI]
        Sidebar[Sidebar Controls<br/>Location, Dates, Settings]
        Map[Folium Interactive Map]
        PDF[PDF Download]
    end

    subgraph App["⚙️ Application Layer - app.py"]
        Pipeline[Analysis Pipeline Orchestrator]
        State[Session State Manager]
    end

    subgraph Core["🧩 Core Utility Modules"]
        Helpers[helpers.py<br/>Geocoding, Validation]
        EE[ee_functions.py<br/>Earth Engine Operations]
        MapUtils[map_utils.py<br/>Folium Map Builder]
        AISummary[ai_summary.py<br/>Narrative Generator]
        Report[report_generator.py<br/>FPDF2 Report Builder]
    end

    subgraph External["☁️ External Services"]
        GEE[Google Earth Engine API]
        Sentinel2[(Sentinel-2 SR<br/>Image Collection)]
        CloudProb[(s2cloudless<br/>Cloud Probability)]
        Nominatim[Nominatim / OpenStreetMap<br/>Geocoding Service]
    end

    UI --> Sidebar
    Sidebar --> Pipeline
    Pipeline --> State
    Pipeline --> Helpers
    Pipeline --> EE
    Pipeline --> AISummary
    Pipeline --> Report

    Helpers --> Nominatim
    EE --> GEE
    GEE --> Sentinel2
    GEE --> CloudProb

    EE --> MapUtils
    MapUtils --> Map
    Map --> UI

    AISummary --> UI
    Report --> PDF
    PDF --> UI

    style Client fill:#0f172a,color:#f1f5f9
    style App fill:#166534,color:#ffffff
    style Core fill:#1e293b,color:#f1f5f9
    style External fill:#334155,color:#f1f5f9
```

## 2. Module Responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | Streamlit UI, session state, pipeline orchestration, error handling |
| `utils/helpers.py` | Geocoding (geopy/Nominatim), date validation, area formatting, bounding box math |
| `utils/ee_functions.py` | Earth Engine auth, Sentinel-2 retrieval + cloud masking, NDVI computation, forest gain/loss detection, area statistics |
| `utils/map_utils.py` | Builds the interactive Folium map with EE tile overlays, legend, layer control |
| `utils/ai_summary.py` | Converts raw statistics into a structured, human-readable narrative summary |
| `utils/report_generator.py` | Builds a multi-page PDF report (cover page, executive summary, charts, methodology) using fpdf2 + matplotlib |

## 3. API / Data Flow Diagram

```mermaid
flowchart LR
    A[User Input:<br/>Location + Dates] --> B[Geocode Location<br/>geopy/Nominatim]
    B --> C[Build Bounding Box<br/>AOI Geometry]
    C --> D[Query Sentinel-2 SR<br/>Before Period]
    C --> E[Query Sentinel-2 SR<br/>After Period]
    D --> F[Cloud Mask<br/>s2cloudless]
    E --> G[Cloud Mask<br/>s2cloudless]
    F --> H[Median Composite<br/>Before Image]
    G --> I[Median Composite<br/>After Image]
    H --> J[Compute NDVI<br/>Before]
    I --> K[Compute NDVI<br/>After]
    J --> L[Forest Classification<br/>Threshold NDVI]
    K --> L
    L --> M[Change Detection<br/>Gain / Loss / Stable Masks]
    M --> N[Area Statistics<br/>reduceRegion sum]
    N --> O[AI Summary Generation]
    N --> P[Interactive Map Rendering]
    O --> Q[PDF Report Generation]
    P --> R[Streamlit UI Display]
    O --> R
    Q --> R
```

## 4. Sequence Diagram — Single Analysis Run

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant Pipeline as app.py Pipeline
    participant Geo as helpers.geocode_location
    participant EE as ee_functions
    participant GEE as Google Earth Engine
    participant Map as map_utils
    participant AI as ai_summary
    participant Report as report_generator

    User->>UI: Enter location, dates, click "Run Analysis"
    UI->>Pipeline: run_pipeline()
    Pipeline->>EE: initialize_earth_engine(project_id)
    EE->>GEE: ee.Initialize()
    GEE-->>EE: Session ready
    Pipeline->>Geo: geocode_location(query)
    Geo-->>Pipeline: (lat, lon, display_name)
    Pipeline->>EE: get_sentinel2_composite(aoi, before_dates)
    EE->>GEE: Filter + Join + Mask + Median
    GEE-->>EE: before_image
    Pipeline->>EE: get_sentinel2_composite(aoi, after_dates)
    EE->>GEE: Filter + Join + Mask + Median
    GEE-->>EE: after_image
    Pipeline->>EE: compute_ndvi(before_image / after_image)
    EE-->>Pipeline: ndvi_before, ndvi_after
    Pipeline->>EE: detect_forest_change(ndvi_before, ndvi_after)
    EE-->>Pipeline: change_masks (gain/loss/stable)
    Pipeline->>EE: compute_area_statistics(...)
    EE->>GEE: reduceRegion(sum/mean)
    GEE-->>EE: area values
    EE-->>Pipeline: ChangeStatistics
    Pipeline->>AI: generate_ai_summary(stats)
    AI-->>Pipeline: SummaryResult
    Pipeline->>Map: build_comparison_map(...)
    Map-->>Pipeline: folium.Map object
    Pipeline-->>UI: Render KPIs, Map, Summary
    User->>UI: Click "Generate PDF Report"
    UI->>Report: generate_pdf_report(stats, summary)
    Report-->>UI: PDF bytes
    UI-->>User: Download PDF Report
```

## 5. Design Principles

- **Separation of concerns**: Earth Engine logic, mapping, AI narrative, and
  PDF generation each live in their own module with no cross-cutting UI code.
- **Fail-safe error handling**: Every external call (geocoding, Earth Engine
  queries) is wrapped in typed exceptions (`LocationNotFoundError`,
  `InvalidDateRangeError`, `EarthEngineError`) that the UI layer converts into
  friendly messages instead of raw stack traces.
- **Cacheable initialization**: Earth Engine authentication is cached via
  `st.cache_resource` so it only runs once per session, not on every rerun.
- **Extensibility**: The `ai_summary.py` module is deliberately deterministic
  (template-based) but documents a clear extension point for swapping in a
  real generative LLM API call without touching the UI or PDF layers.
