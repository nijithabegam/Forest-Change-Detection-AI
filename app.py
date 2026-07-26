"""
app.py
======
Forest Change Detection AI — Premium SaaS Dashboard

Front-end completely redesigned as a glassmorphism, gradient-driven SaaS
dashboard (Linear / Vercel / Stripe / Apple inspired), while every backend
operation — geocoding, Earth Engine retrieval, NDVI, change detection, area
statistics, AI summary, and PDF generation — is called through the exact
same `utils/*` functions used in the original implementation.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import datetime as dt
import os
import traceback

import streamlit as st
from streamlit_folium import st_folium

from utils.ai_summary import generate_ai_summary
from utils.ee_functions import (
    EarthEngineError,
    compute_area_statistics,
    compute_ndvi,
    detect_forest_change,
    geometry_from_bbox,
    get_sentinel2_composite,
    get_thumbnail_url,
    initialize_earth_engine,
)
from utils.helpers import (
    InvalidDateRangeError,
    LocationNotFoundError,
    bbox_from_point,
    format_area,
    geocode_location,
    percentage,
    validate_date_range,
)
from utils.map_utils import RGB_VIS, build_comparison_map
from utils.report_generator import generate_pdf_report
from utils.ui_components import (
    apply_fab_class,
    build_gain_loss_bar,
    build_landcover_donut,
    build_ndvi_area_chart,
    build_stacked_area_composition,
    glass_card,
    hero_section,
    icon,
    image_comparison_slider,
    kpi_grid,
    load_stylesheet,
    render_footer,
    render_loading_skeletons,
    render_scroll_top_fab,
    render_timeline,
    section_header,
    top_navbar,
)

# ---------------------------------------------------------------------------
# Page configuration (must be the first Streamlit command)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Forest Change Detection AI",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS_PATH = os.path.join(os.path.dirname(__file__), "assets", "styles.css")
load_stylesheet(CSS_PATH)
st.markdown('<span id="top-anchor"></span>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------
DEFAULTS = {
    "ee_initialized": False,
    "analysis_complete": False,
    "results": None,
    "is_loading": False,
    "pdf_bytes": None,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------------------------------------------------------------------
# Earth Engine initialization (cached across reruns) — backend unchanged
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _init_ee(project_id: str) -> bool:
    """Cache the Earth Engine initialization so it only runs once per session."""
    initialize_earth_engine(project_id=project_id or None)
    return True


# ---------------------------------------------------------------------------
# Sticky top navigation
# ---------------------------------------------------------------------------
top_navbar(["Overview", "Map", "Insights", "Reports"])


# ---------------------------------------------------------------------------
# Sidebar — modern collapsible control panel
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        f"""
        <div class="fcd-sidebar-brand">
            <span class="fcd-brand-icon">{icon('tree', 18)}</span>
            <span class="fcd-sidebar-brand-title">Forest Change AI</span>
        </div>
        <div class="fcd-sidebar-caption">Satellite intelligence, on demand.</div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="fcd-sidebar-group">{icon("cpu", 14)} Earth Engine</div>',
        unsafe_allow_html=True,
    )
    gee_project = st.text_input(
        "Google Cloud Project ID",
        value=os.environ.get("GEE_PROJECT_ID", ""),
        help="Required by Earth Engine for API quota tracking.",
        label_visibility="collapsed",
        placeholder="Google Cloud Project ID",
    )

    st.markdown(
        f'<div class="fcd-sidebar-group">{icon("search", 14)} Location</div>',
        unsafe_allow_html=True,
    )
    location_query = st.text_input(
        "Search any location",
        placeholder="e.g. Amazon Rainforest, Brazil",
        label_visibility="collapsed",
    )
    buffer_km = st.slider("Analysis radius (km)", min_value=2, max_value=50, value=10, step=1)

    st.markdown(
        f'<div class="fcd-sidebar-group">{icon("calendar", 14)} Date Range</div>',
        unsafe_allow_html=True,
    )
    col1, col2 = st.columns(2)
    with col1:
        before_date = st.date_input(
            "Before",
            value=dt.date(2020, 1, 1),
            min_value=dt.date(2015, 6, 23),
            max_value=dt.date.today(),
        )
    with col2:
        after_date = st.date_input(
            "After",
            value=dt.date.today(),
            min_value=dt.date(2015, 6, 23),
            max_value=dt.date.today(),
        )

    st.markdown(
        f'<div class="fcd-sidebar-group">{icon("sliders", 14)} Fine-Tuning</div>',
        unsafe_allow_html=True,
    )
    date_window_days = st.slider("Compositing window (days)", min_value=15, max_value=180, value=60, step=15)
    cloud_cover = st.slider("Max cloud cover (%)", min_value=5, max_value=80, value=40, step=5)

    st.markdown("<div style='height:1.2rem'></div>", unsafe_allow_html=True)
    run_analysis = st.button(
        "🚀 Run Forest Change Analysis", use_container_width=True, type="primary", key="run_analysis_btn"
    )

    st.markdown(
        """
        <div style="margin-top:2rem; padding-top:1rem; border-top:1px solid rgba(148,163,184,0.14);
                    font-size:0.72rem; color:#64748b; line-height:1.6;">
            Built with Google Earth Engine &amp; Sentinel-2 imagery.<br>
            For preliminary monitoring — validate with ground-truth data.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Hero banner
# ---------------------------------------------------------------------------
preview = None
if st.session_state.analysis_complete and st.session_state.results:
    _stats = st.session_state.results["stats"]
    preview = [
        (format_area(_stats.total_area_m2), "Area Analyzed"),
        (format_area(_stats.forest_gain_m2), "Forest Gain"),
        (format_area(_stats.forest_loss_m2), "Forest Loss"),
    ]
hero_section(stats_preview=preview)


# ---------------------------------------------------------------------------
# Project Overview — always visible feature strip
# ---------------------------------------------------------------------------
section_header(
    "layers",
    "Project Overview",
    "A modern remote-sensing pipeline, wrapped in a single click.",
    anchor="overview-details",
)

feat_cols = st.columns(4)
FEATURES = [
    ("search", "Search Any Location", "Geocode any city, forest, or protected area worldwide via OpenStreetMap."),
    ("calendar", "Compare Two Dates", "Pick any before/after window since Sentinel-2 launched in 2015."),
    ("cpu", "Earth Engine Analysis", "Cloud-masked Sentinel-2 composites, NDVI, and change detection at scale."),
    ("chart-pie", "Instant Insights", "AI-generated narrative, interactive charts, and a downloadable PDF report."),
]
for col, (ic, title, desc) in zip(feat_cols, FEATURES):
    with col:
        st.markdown(
            f"""
            <div class="fcd-glass-card fcd-animate-fade-up" style="height:100%;">
                <div class="fcd-card-body">
                    <div class="fcd-card-icon" style="margin-bottom:0.7rem;">{icon(ic, 18)}</div>
                    <div style="font-weight:700; font-size:0.95rem; margin-bottom:0.35rem;">{title}</div>
                    <div style="font-size:0.82rem; color:var(--fcd-muted); line-height:1.5;">{desc}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Analysis pipeline — same backend calls as the original implementation
# ---------------------------------------------------------------------------
def run_pipeline() -> None:
    """Execute the full geocode → fetch → NDVI → change-detection → report pipeline."""
    progress = st.progress(0, text="Initializing Google Earth Engine...")

    try:
        _init_ee(gee_project)
        st.session_state.ee_initialized = True
        progress.progress(12, text="🔎 Geocoding location...")

        lat, lon, resolved_name = geocode_location(location_query)
        bbox = bbox_from_point(lat, lon, buffer_km=buffer_km)
        aoi = geometry_from_bbox(bbox)
        progress.progress(24, text="📅 Validating date range...")

        validate_date_range(before_date, after_date)

        before_start = (before_date - dt.timedelta(days=date_window_days // 2)).isoformat()
        before_end = (before_date + dt.timedelta(days=date_window_days // 2)).isoformat()
        after_start = (after_date - dt.timedelta(days=date_window_days // 2)).isoformat()
        after_end = (after_date + dt.timedelta(days=date_window_days // 2)).isoformat()

        progress.progress(38, text="🛰️ Retrieving 'before' Sentinel-2 imagery...")
        before_image = get_sentinel2_composite(aoi, before_start, before_end, cloud_filter=cloud_cover)

        progress.progress(52, text="🛰️ Retrieving 'after' Sentinel-2 imagery...")
        after_image = get_sentinel2_composite(aoi, after_start, after_end, cloud_filter=cloud_cover)

        progress.progress(64, text="🌿 Computing NDVI layers...")
        ndvi_before = compute_ndvi(before_image)
        ndvi_after = compute_ndvi(after_image)

        progress.progress(76, text="🧠 Detecting forest gain & loss...")
        change_masks = detect_forest_change(ndvi_before, ndvi_after)

        progress.progress(86, text="📊 Computing area statistics...")
        stats = compute_area_statistics(aoi, change_masks, ndvi_before, ndvi_after)

        progress.progress(93, text="🖼️ Rendering before/after thumbnails...")
        try:
            before_thumb = get_thumbnail_url(before_image, aoi, RGB_VIS, dimensions=800)
            after_thumb = get_thumbnail_url(after_image, aoi, RGB_VIS, dimensions=800)
        except EarthEngineError:
            before_thumb, after_thumb = None, None

        progress.progress(97, text="✍️ Generating AI summary...")
        summary = generate_ai_summary(stats, resolved_name, before_date.isoformat(), after_date.isoformat())

        st.session_state.results = {
            "lat": lat,
            "lon": lon,
            "resolved_name": resolved_name,
            "bbox": bbox,
            "before_image": before_image,
            "after_image": after_image,
            "ndvi_before": ndvi_before,
            "ndvi_after": ndvi_after,
            "change_masks": change_masks,
            "stats": stats,
            "summary": summary,
            "before_date": before_date.isoformat(),
            "after_date": after_date.isoformat(),
            "before_thumb": before_thumb,
            "after_thumb": after_thumb,
        }
        st.session_state.analysis_complete = True
        st.session_state.pdf_bytes = None
        progress.progress(100, text="✅ Analysis complete!")
        st.toast(f"Analysis complete for {resolved_name}", icon="✅")

    except LocationNotFoundError as exc:
        progress.empty()
        st.error(f"📍 Location Error: {exc}")
        st.toast("Location not found", icon="⚠️")
    except InvalidDateRangeError as exc:
        progress.empty()
        st.error(f"📅 Date Range Error: {exc}")
        st.toast("Invalid date range", icon="⚠️")
    except EarthEngineError as exc:
        progress.empty()
        st.error(f"🛰️ Earth Engine Error: {exc}")
        st.toast("Earth Engine error", icon="🛰️")
    except Exception as exc:  # noqa: BLE001
        progress.empty()
        st.error(f"⚠️ Unexpected error: {exc}")
        st.toast("Unexpected error occurred", icon="⚠️")
        with st.expander("Show technical details"):
            st.code(traceback.format_exc())


if run_analysis:
    if not location_query or not location_query.strip():
        st.warning("⚠️ Please enter a location to search before running the analysis.")
        st.toast("Enter a location first", icon="📍")
    else:
        st.toast("Starting satellite analysis…", icon="🛰️")
        with st.spinner("Running satellite analysis... this may take up to a minute."):
            run_pipeline()


has_results = st.session_state.analysis_complete and st.session_state.results

# =============================================================================
# INTERACTIVE MAP
# =============================================================================
section_header("map", "Interactive Map", "Toggle satellite, NDVI, and change-detection layers.", anchor="map")

if has_results:
    results = st.session_state.results
    with glass_card(title="Live Satellite Comparison", icon_name="globe", badge="Sentinel-2"):
        fmap = build_comparison_map(
            center=(results["lat"], results["lon"]),
            bbox=results["bbox"],
            before_image=results["before_image"],
            after_image=results["after_image"],
            ndvi_before=results["ndvi_before"],
            ndvi_after=results["ndvi_after"],
            change_masks=results["change_masks"],
        )
        st_folium(fmap, width=None, height=560, returned_objects=[])
else:
    with glass_card():
        st.markdown(
            f"""
            <div style="text-align:center; padding:3rem 1rem; color:var(--fcd-muted);">
                <div style="font-size:2.2rem; margin-bottom:0.6rem;">{icon('map', 42)}</div>
                <div style="font-weight:600; color:var(--fcd-text); margin-bottom:0.3rem;">No analysis yet</div>
                <div style="font-size:0.88rem;">Search a location in the sidebar and click <b>Run Forest Change Analysis</b> to render the live map.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# =============================================================================
# FOREST STATISTICS CARDS
# =============================================================================
section_header("chart-bar", "Forest Statistics", "Key metrics from the latest satellite comparison.", anchor="statistics")

if has_results:
    stats = st.session_state.results["stats"]
    ndvi_delta = stats.mean_ndvi_after - stats.mean_ndvi_before
    kpi_grid(
        [
            {
                "icon": "globe", "label": "Total Area Analyzed",
                "value": stats.total_area_m2 / 10_000, "decimals": 1, "suffix": " ha",
                "trend": "flat", "trend_label": "Region of interest", "accent": "#38BDF8",
            },
            {
                "icon": "trending-up", "label": "Forest Gain",
                "value": stats.forest_gain_m2 / 10_000, "decimals": 1, "suffix": " ha",
                "trend": "up", "trend_label": f"{percentage(stats.forest_gain_m2, stats.total_area_m2):.2f}% of area",
                "accent": "#22C55E",
            },
            {
                "icon": "trending-down", "label": "Forest Loss",
                "value": stats.forest_loss_m2 / 10_000, "decimals": 1, "suffix": " ha",
                "trend": "down", "trend_label": f"{percentage(stats.forest_loss_m2, stats.total_area_m2):.2f}% of area",
                "accent": "#EF4444",
            },
            {
                "icon": "leaf", "label": "Mean NDVI Change",
                "value": ndvi_delta, "decimals": 3, "prefix": "+" if ndvi_delta >= 0 else "",
                "trend": "up" if ndvi_delta >= 0 else "down",
                "trend_label": f"{stats.mean_ndvi_before:.3f} → {stats.mean_ndvi_after:.3f}",
                "accent": "#16A34A",
            },
        ]
    )
else:
    render_loading_skeletons()


# =============================================================================
# BEFORE VS AFTER IMAGE COMPARISON
# =============================================================================
section_header("layers", "Before vs. After", "Drag the divider to compare true-color satellite imagery.", anchor="before-after")

if has_results and st.session_state.results.get("before_thumb") and st.session_state.results.get("after_thumb"):
    with glass_card():
        image_comparison_slider(
            st.session_state.results["before_thumb"],
            st.session_state.results["after_thumb"],
            height=460,
        )
elif has_results:
    st.info("Thumbnail imagery could not be generated for this region — use the Interactive Map above to compare layers instead.")
else:
    with glass_card():
        st.markdown(
            '<div class="fcd-skeleton" style="height:360px;border-radius:16px;"></div>',
            unsafe_allow_html=True,
        )


# =============================================================================
# AI INSIGHTS PANEL
# =============================================================================
section_header("cpu", "AI Insights", "A plain-language summary generated from your analysis.", anchor="insights")

if has_results:
    summary = st.session_state.results["summary"]
    severity_colors = {"positive": "#22C55E", "neutral": "#EAB308", "warning": "#F97316", "critical": "#EF4444"}
    accent = severity_colors.get(summary.severity, "#38BDF8")

    with glass_card():
        st.markdown(
            f"""
            <div style="border-left:4px solid {accent}; padding-left:1rem; margin-bottom:1.1rem;">
                <div style="font-weight:800; font-size:1.1rem; margin-bottom:0.4rem;">{summary.headline}</div>
                <div style="color:var(--fcd-muted); font-size:0.92rem; line-height:1.7;">{summary.narrative}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**{icon('check', 14)} Key Findings**", unsafe_allow_html=True)
            for f in summary.key_findings:
                st.markdown(f"- {f}")
        with c2:
            st.markdown(f"**{icon('zap', 14)} Recommendations**", unsafe_allow_html=True)
            for r in summary.recommendations:
                st.markdown(f"- {r}")
else:
    with glass_card():
        st.markdown(
            "<div style='padding:1rem 0; color:var(--fcd-muted); text-align:center;'>Run an analysis to generate AI-powered insights.</div>",
            unsafe_allow_html=True,
        )


# =============================================================================
# CHARTS & GRAPHS
# =============================================================================
section_header("chart-pie", "Charts & Analytics", "Interactive breakdowns of land-cover change.", anchor="charts")

if has_results:
    stats = st.session_state.results["stats"]
    gain_ha = stats.forest_gain_m2 / 10_000
    loss_ha = stats.forest_loss_m2 / 10_000

    row1_c1, row1_c2 = st.columns(2)
    with row1_c1:
        with glass_card():
            st.plotly_chart(
                build_landcover_donut(stats.forest_gain_m2, stats.forest_loss_m2, stats.stable_forest_m2, stats.stable_non_forest_m2),
                use_container_width=True,
                config={"displayModeBar": False},
            )
    with row1_c2:
        with glass_card():
            st.plotly_chart(
                build_ndvi_area_chart(stats.mean_ndvi_before, stats.mean_ndvi_after),
                use_container_width=True,
                config={"displayModeBar": False},
            )

    row2_c1, row2_c2 = st.columns(2)
    with row2_c1:
        with glass_card():
            st.plotly_chart(build_gain_loss_bar(gain_ha, loss_ha), use_container_width=True, config={"displayModeBar": False})
    with row2_c2:
        with glass_card():
            st.plotly_chart(
                build_stacked_area_composition(stats.forest_gain_m2, stats.forest_loss_m2, stats.stable_forest_m2, stats.stable_non_forest_m2),
                use_container_width=True,
                config={"displayModeBar": False},
            )

    with glass_card(title="Analysis Timeline", icon_name="activity"):
        render_timeline(
            [
                {"title": "Location geocoded", "subtitle": st.session_state.results["resolved_name"], "time": "Step 1", "status": "done"},
                {"title": "'Before' imagery retrieved", "subtitle": f"Sentinel-2 · {st.session_state.results['before_date']}", "time": "Step 2", "status": "done"},
                {"title": "'After' imagery retrieved", "subtitle": f"Sentinel-2 · {st.session_state.results['after_date']}", "time": "Step 3", "status": "done"},
                {"title": "NDVI & change detection", "subtitle": "Forest gain/loss classification complete", "time": "Step 4", "status": "done"},
                {"title": "AI summary generated", "subtitle": "Insights & recommendations ready", "time": "Step 5", "status": "done"},
            ]
        )
else:
    render_loading_skeletons()


# =============================================================================
# DOWNLOAD REPORT
# =============================================================================
section_header("download", "Download Report", "Export a complete PDF with charts, stats & AI summary.", anchor="reports")

if has_results:
    results = st.session_state.results
    stats = results["stats"]
    summary = results["summary"]

    with glass_card():
        st.markdown(
            "<div style='color:var(--fcd-muted); font-size:0.9rem; margin-bottom:1rem;'>"
            "Generates a branded, multi-page PDF including the executive summary, statistics table, "
            "charts, and methodology notes.</div>",
            unsafe_allow_html=True,
        )
        gen_col, dl_col = st.columns([1, 1])
        with gen_col:
            if st.button("📥 Generate PDF Report", use_container_width=True, type="secondary"):
                with st.spinner("Building PDF report..."):
                    try:
                        st.session_state.pdf_bytes = generate_pdf_report(
                            location_name=results["resolved_name"],
                            coordinates=(results["lat"], results["lon"]),
                            start_date=results["before_date"],
                            end_date=results["after_date"],
                            stats=stats,
                            summary=summary,
                        )
                        st.toast("PDF report ready", icon="📄")
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Failed to generate PDF report: {exc}")
                        st.toast("PDF generation failed", icon="⚠️")
        with dl_col:
            if st.session_state.pdf_bytes:
                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=st.session_state.pdf_bytes,
                    file_name=f"forest_change_report_{results['resolved_name'][:20].replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
else:
    with glass_card():
        st.markdown(
            "<div style='padding:1rem 0; color:var(--fcd-muted); text-align:center;'>Run an analysis first to unlock the PDF report.</div>",
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Floating action buttons
# ---------------------------------------------------------------------------
render_scroll_top_fab()
if has_results:
    apply_fab_class("fab_rerun")
    if st.button("↻", key="fab_rerun", help="Re-run analysis with current settings"):
        if not location_query or not location_query.strip():
            st.warning("⚠️ Please enter a location in the sidebar first.")
        else:
            st.toast("Re-running satellite analysis…", icon="🛰️")
            with st.spinner("Running satellite analysis..."):
                run_pipeline()
            st.rerun()


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
render_footer()
