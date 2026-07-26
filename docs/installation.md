# 🛠️ Installation Guide — Forest Change Detection AI

This guide walks through setting up the project locally, including Google
Earth Engine authentication.

## 1. Prerequisites

- Python 3.10 or 3.11
- A Google account with access to [Google Earth Engine](https://earthengine.google.com/)
- A Google Cloud Project (free tier is sufficient) with the Earth Engine API enabled
- Git

## 2. Clone the Repository

```bash
git clone https://github.com/<your-username>/Forest-Change-Detection-AI.git
cd Forest-Change-Detection-AI
```

## 3. Create a Virtual Environment

```bash
# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# Windows (PowerShell)
python -m venv venv
venv\Scripts\Activate.ps1
```

## 4. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## 5. Google Earth Engine Setup & Authentication

### 5.1 Sign up for Earth Engine access

1. Go to https://earthengine.google.com/signup/ and request/confirm access
   with your Google account (approval is usually instant for most accounts
   as of the current non-commercial/commercial tiers).
2. Go to https://console.cloud.google.com/ and create a new project
   (e.g. `forest-change-detection-ai`).
3. In the Cloud Console, enable the **Earth Engine API** for that project:
   `APIs & Services` → `Enable APIs and Services` → search "Earth Engine API" → Enable.

### 5.2 Authenticate locally (interactive, recommended for development)

The app calls `ee.Initialize()` on first run and will automatically fall
back to `ee.Authenticate()` if no valid credentials are found. You can also
trigger this manually:

```bash
python -c "import ee; ee.Authenticate()"
```

This opens a browser window (or prints a URL if running headless) asking you
to log in with your Google account and paste back an authorization code.
Credentials are cached locally (typically under `~/.config/earthengine/`)
so you only need to do this once per machine.

### 5.3 Set your Google Cloud Project ID

The app requires a project ID for Earth Engine API quota tracking. You can
supply it in two ways:

**Option A — via the sidebar UI** (simplest): paste your project ID directly
into the "Google Cloud Project ID" field in the running app.

**Option B — via environment variable:**

```bash
cp .env.example .env
# then edit .env and set:
# GEE_PROJECT_ID=your-gcp-project-id
```

### 5.4 Service Account Authentication (for servers / CI / Streamlit Cloud)

For non-interactive environments, use a service account instead:

1. In Cloud Console: `IAM & Admin` → `Service Accounts` → `Create Service Account`.
2. Grant it the **Earth Engine Resource Viewer** (or Editor, if you need write
   access to Earth Engine assets) role.
3. Register the service account for Earth Engine at
   https://signup.earthengine.google.com/#!/service_accounts
4. Create and download a JSON key for the service account.
5. Store the key securely (e.g., as a Streamlit secret — see `docs/deployment.md`)
   and initialize Earth Engine with it:

```python
import ee

credentials = ee.ServiceAccountCredentials(
    email="your-service-account@your-project.iam.gserviceaccount.com",
    key_file="path/to/service-account-key.json",
)
ee.Initialize(credentials)
```

> ⚠️ Never commit service account key files to version control. They are
> already excluded via `.gitignore`.

## 6. Run the Application

```bash
streamlit run app.py
```

The app will open automatically at `http://localhost:8501`.

## 7. Verify the Installation

1. Enter a location such as `Rondônia, Brazil` in the sidebar.
2. Set a "before" date (e.g. `2018-01-01`) and "after" date (e.g. `2023-01-01`).
3. Click **Run Forest Change Analysis**.
4. You should see KPI metrics, an interactive map, an AI summary, and a
   PDF download button appear.

## 8. Troubleshooting

| Issue | Likely Cause | Fix |
|---|---|---|
| `EarthEngineError: Failed to initialize...` | Not authenticated / wrong project ID | Re-run `ee.Authenticate()` and confirm the project has Earth Engine enabled |
| `No Sentinel-2 images found...` | Date range too narrow or extremely cloudy region | Widen the date range or increase "Max cloud cover" slider |
| `LocationNotFoundError` | Typo or overly obscure place name | Try a broader or differently-spelled query |
| Map does not render | Browser blocking iframes / ad-blocker | Disable ad-blocker for localhost or try a different browser |
| `ModuleNotFoundError` | Virtual environment not activated | Re-activate venv and reinstall requirements |
