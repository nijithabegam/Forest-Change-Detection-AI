# Forest Change Detection AI

## About the Project

Forest Change Detection AI is a web application that helps monitor changes in forest cover using satellite imagery. Users can search for any location, compare two different dates, and visualize changes in vegetation using the Normalized Difference Vegetation Index (NDVI).

I developed this project after attending a Google Developer Groups session on Earth AI. The project helped me explore geospatial analysis, remote sensing, and Google Earth Engine while building a practical web application with Python.

---

## Features

- Search any location worldwide
- Compare satellite imagery between two dates
- Detect forest gain and forest loss using NDVI
- Interactive map visualization
- AI-assisted analysis summary
- Downloadable PDF report
- Google Earth Engine integration
- Responsive Streamlit interface

---

## Tech Stack

- Python
- Streamlit
- Google Earth Engine
- Sentinel-2
- Folium
- Plotly
- OpenCV
- Matplotlib
- FPDF

---

# Screenshots

## Dashboard

The dashboard allows users to search for a location, choose the comparison dates, and configure the analysis before running the application.

![Dashboard]

<img width="1822" height="800" alt="dashboard" src="https://github.com/user-attachments/assets/f6c68c4d-bbe1-4285-be32-8753426b66be" />



---

## Interactive Map

The application displays an interactive map showing the selected location together with satellite imagery and detected forest changes.

![Interactive Map]
<img width="1432" height="780" alt="maps" src="https://github.com/user-attachments/assets/62916c7e-eadb-440a-8aac-5dc81b61827f" />


---

## Analysis Results

After processing the selected area, the application presents forest statistics, charts, and an automatically generated summary of the detected changes.

![Analysis Results]
<img width="1352" height="777" alt="analysis" src="https://github.com/user-attachments/assets/28d479d4-f1ef-4396-a79c-fdcfe6f20344" />


---

## Project Structure

```text
Forest-Change-Detection-AI/
│
├── app.py
├── assets/
├── docs/
├── screenshots/
├── tests/
├── utils/
├── requirements.txt
└── README.md
```

---

## Installation

Clone the repository.

```bash
git clone https://github.com/nijithabegam/Forest-Change-Detection-AI.git
```

Move into the project directory.

```bash
cd Forest-Change-Detection-AI
```

Install the required packages.

```bash
pip install -r requirements.txt
```

Authenticate Google Earth Engine (first-time setup only).

```bash
python -c "import ee; ee.Authenticate()"
```

Run the application.

```bash
streamlit run app.py
```

Open your browser and visit:

```
http://localhost:8501
```

---

## How It Works

1. Search for a location.
2. Select a before and after date.
3. The application retrieves Sentinel-2 imagery from Google Earth Engine.
4. NDVI is calculated for both dates.
5. Forest gain and loss are identified.
6. Results are displayed through an interactive map, statistics, and a downloadable report.

---

## Future Improvements

Some features I would like to add in future versions include:

- Time-series forest monitoring
- Custom polygon selection
- GeoTIFF export
- User authentication
- Additional satellite data sources
- Enhanced analysis reports

---

## License

This project is licensed under the MIT License.
