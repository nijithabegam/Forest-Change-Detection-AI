"""
map_utils.py
============
Folium map construction helpers for the Forest Change Detection AI app.

Builds interactive Leaflet maps with:
    - Earth Engine tile overlays (before / after / NDVI / change layers)
    - Layer control for toggling visibility
    - AOI boundary outline
    - Legend for the change-detection layer
"""

from __future__ import annotations

from typing import Dict, Tuple

import ee
import folium
from folium.plugins import Fullscreen, MeasureControl

from utils.ee_functions import get_map_tile_url

# ---------------------------------------------------------------------------
# Visualization parameter presets
# ---------------------------------------------------------------------------
RGB_VIS = {"bands": ["B4", "B3", "B2"], "min": 0.0, "max": 0.3, "gamma": 1.3}

NDVI_VIS = {
    "min": -0.2,
    "max": 0.9,
    "palette": [
        "#a50026", "#d73027", "#f46d43", "#fdae61", "#fee08b",
        "#d9ef8b", "#a6d96a", "#66bd63", "#1a9850", "#006837",
    ],
}

GAIN_VIS = {"palette": ["#00ff00"]}
LOSS_VIS = {"palette": ["#ff0000"]}

# Diverging heatmap palette for NDVI change magnitude (red=loss, green=gain)
NDVI_CHANGE_HEATMAP_VIS = {
    "min": -0.5,
    "max": 0.5,
    "palette": ["#7f1d1d", "#ef4444", "#fca5a5", "#f5f5f5", "#86efac", "#22c55e", "#14532d"],
}


def _add_ee_layer(
    map_obj: folium.Map,
    image: ee.Image,
    vis_params: dict,
    name: str,
    show: bool = True,
    opacity: float = 1.0,
) -> None:
    """Attach an Earth Engine image as a TileLayer to a Folium map."""
    tile_url = get_map_tile_url(image, vis_params)
    folium.raster_layers.TileLayer(
        tiles=tile_url,
        attr="Google Earth Engine",
        name=name,
        overlay=True,
        control=True,
        show=show,
        opacity=opacity,
    ).add_to(map_obj)


def build_comparison_map(
    center: Tuple[float, float],
    bbox: Tuple[float, float, float, float],
    before_image: ee.Image,
    after_image: ee.Image,
    ndvi_before: ee.Image,
    ndvi_after: ee.Image,
    change_masks: Dict[str, ee.Image],
    zoom_start: int = 12,
) -> folium.Map:
    """
    Build the full interactive comparison map with all layers.

    Args:
        center: (lat, lon) map center.
        bbox: (min_lon, min_lat, max_lon, max_lat) AOI bounding box.
        before_image: Sentinel-2 composite for "before" period.
        after_image: Sentinel-2 composite for "after" period.
        ndvi_before: NDVI image for "before" period.
        ndvi_after: NDVI image for "after" period.
        change_masks: Dict from detect_forest_change().
        zoom_start: Initial Leaflet zoom level.

    Returns:
        A fully configured folium.Map object.
    """
    fmap = folium.Map(
        location=[center[0], center[1]],
        zoom_start=zoom_start,
        tiles="CartoDB positron",
        control_scale=True,
    )

    # Base satellite reference layer
    folium.TileLayer(
        tiles="https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}",
        attr="Google Satellite",
        name="Google Satellite (reference)",
        overlay=False,
        control=True,
    ).add_to(fmap)

    # Imagery layers
    _add_ee_layer(fmap, before_image, RGB_VIS, "🛰️ Before (True Color)", show=True)
    _add_ee_layer(fmap, after_image, RGB_VIS, "🛰️ After (True Color)", show=False)

    # NDVI layers
    _add_ee_layer(fmap, ndvi_before, NDVI_VIS, "🌿 NDVI Before", show=False, opacity=0.85)
    _add_ee_layer(fmap, ndvi_after, NDVI_VIS, "🌿 NDVI After", show=False, opacity=0.85)

    # Change layers
    _add_ee_layer(
        fmap,
        change_masks["loss"].selfMask(),
        LOSS_VIS,
        "🔴 Forest Loss",
        show=True,
        opacity=0.75,
    )
    _add_ee_layer(
        fmap,
        change_masks["gain"].selfMask(),
        GAIN_VIS,
        "🟢 Forest Gain",
        show=True,
        opacity=0.75,
    )

    # NDVI change heatmap (diverging red->green overlay of ndvi_diff)
    _add_ee_layer(
        fmap,
        change_masks["ndvi_diff"],
        NDVI_CHANGE_HEATMAP_VIS,
        "🔥 NDVI Change Heatmap",
        show=False,
        opacity=0.8,
    )

    # AOI boundary
    min_lon, min_lat, max_lon, max_lat = bbox
    folium.Rectangle(
        bounds=[[min_lat, min_lon], [max_lat, max_lon]],
        color="#ffd700",
        weight=2,
        fill=False,
        tooltip="Area of Interest",
    ).add_to(fmap)

    folium.LayerControl(collapsed=False, position="topright").add_to(fmap)
    Fullscreen(position="topleft").add_to(fmap)
    MeasureControl(position="bottomleft", primary_length_unit="kilometers").add_to(fmap)

    _add_legend(fmap)

    return fmap


def _add_legend(fmap: folium.Map) -> None:
    """Inject an HTML legend describing the forest gain/loss color scheme."""
    legend_html = """
    <div style="
        position: fixed;
        bottom: 30px; left: 30px; z-index: 9999;
        background-color: rgba(20, 20, 20, 0.85);
        color: white;
        padding: 12px 16px;
        border-radius: 10px;
        font-size: 13px;
        font-family: 'Segoe UI', sans-serif;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        border: 1px solid rgba(255,255,255,0.15);
    ">
        <b>🌳 Forest Change Legend</b><br>
        <span style="color:#00ff00;">■</span> Forest Gain<br>
        <span style="color:#ff0000;">■</span> Forest Loss<br>
        <span style="color:#ffd700;">▭</span> Area of Interest
    </div>
    """
    fmap.get_root().html.add_child(folium.Element(legend_html))
