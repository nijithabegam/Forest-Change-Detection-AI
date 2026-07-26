# 🚀 Deployment Guide — Streamlit Community Cloud

This guide covers deploying Forest Change Detection AI to Streamlit
Community Cloud (free tier) using a Google Earth Engine **service account**
for non-interactive authentication.

## 1. Prepare a Service Account (required for cloud deployment)

Interactive `ee.Authenticate()` will not work on Streamlit Cloud since there
is no browser session tied to your Google account. Instead:

1. Create a service account in Google Cloud Console (see `docs/installation.md`
   section 5.4).
2. Register it for Earth Engine access at
   https://signup.earthengine.google.com/#!/service_accounts
3. Generate a JSON key and keep it handy (you will paste its contents into
   Streamlit secrets, not commit it to the repo).

## 2. Update `ee_functions.py` initialization for service accounts (optional)

The default `initialize_earth_engine()` function supports normal
authentication. For a pure service-account deployment, you can adapt the
call site in `app.py` like so:

```python
import json
import ee
import streamlit as st

def initialize_earth_engine_cloud():
    service_account_info = json.loads(st.secrets["GEE_SERVICE_ACCOUNT_JSON"])
    credentials = ee.ServiceAccountCredentials(
        email=service_account_info["client_email"],
        key_data=json.dumps(service_account_info),
    )
    ee.Initialize(credentials, project=st.secrets["GEE_PROJECT_ID"])
```

## 3. Push Your Repository to GitHub

```bash
git init
git add .
git commit -m "Initial commit: Forest Change Detection AI"
git branch -M main
git remote add origin https://github.com/<your-username>/Forest-Change-Detection-AI.git
git push -u origin main
```

## 4. Deploy on Streamlit Community Cloud

1. Go to https://share.streamlit.io/ and sign in with GitHub.
2. Click **New app**.
3. Select your repository, branch (`main`), and set the main file path to
   `app.py`.
4. Click **Advanced settings** → **Secrets**, and add:

```toml
GEE_PROJECT_ID = "your-gcp-project-id"

GEE_SERVICE_ACCOUNT_JSON = """
{
  "type": "service_account",
  "project_id": "your-gcp-project-id",
  "private_key_id": "...",
  "private_key": "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n",
  "client_email": "your-service-account@your-project.iam.gserviceaccount.com",
  "client_id": "...",
  "token_uri": "https://oauth2.googleapis.com/token"
}
"""
```

5. Click **Deploy**. The build will install `requirements.txt` and launch
   `app.py` automatically.

## 5. Post-Deployment Checks

- Open the deployed app URL and confirm the sidebar loads without errors.
- Run a small test analysis (e.g., a small city over a short date range) to
  confirm Earth Engine authentication succeeds in the cloud environment.
- Check the **Manage app → Logs** panel in Streamlit Cloud if you encounter
  `EarthEngineError` — it usually indicates a malformed secrets block or a
  service account missing Earth Engine registration.

## 6. Alternative Deployment Targets

| Platform | Notes |
|---|---|
| **Streamlit Community Cloud** | Easiest, free tier, recommended for demos |
| **Docker + Cloud Run / AWS ECS** | Best for production workloads; package `app.py` + `requirements.txt` into a container with `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0` |
| **Hugging Face Spaces (Streamlit SDK)** | Similar secrets mechanism via Space "Settings → Repository secrets" |
| **Self-hosted VM** | Use `systemd` + `nginx` reverse proxy in front of `streamlit run` for a persistent service |

## 7. Example Minimal Dockerfile (for container-based deployment)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

Build and run:

```bash
docker build -t forest-change-detection-ai .
docker run -p 8501:8501 --env-file .env forest-change-detection-ai
```

## 8. Continuous Deployment

Since Streamlit Community Cloud auto-redeploys on every push to the tracked
branch, combine this with the included `.github/workflows/test.yml` CI
pipeline so that broken code never silently reaches production — merge only
after CI passes on your pull requests.
