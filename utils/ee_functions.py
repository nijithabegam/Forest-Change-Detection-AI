"""
ee_functions.py
================
Core Google Earth Engine (GEE) logic for the Forest Change Detection AI app.

Responsibilities:
    - Authenticate & initialize the Earth Engine Python API
    - Fetch cloud-masked Sentinel-2 Surface Reflectance composites
    - Compute NDVI (Normalized Difference Vegetation Index)
    - Detect forest gain / forest loss between two time periods
    - Compute area statistics for gain / loss / stable forest / non-forest

All functions raise descriptive exceptions so the Streamlit layer can display
user-friendly error messages instead of raw tracebacks.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, Tuple

import ee

logger = logging.getLogger("forest_change_detection")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SENTINEL2_COLLECTION = "COPERNICUS/S2_SR_HARMONIZED"
CLOUD_PROBABILITY_COLLECTION = "COPERNICUS/S2_CLOUD_PROBABILITY"
CLOUD_FILTER_THRESHOLD = 40  # % cloud cover for initial collection filter
CLOUD_PROB_THRESHOLD = 50  # % cloud probability mask threshold

# NDVI thresholds used to classify forest vs non-forest.
# These are configurable heuristics, not a hard scientific standard.
NDVI_FOREST_THRESHOLD = 0.4
NDVI_CHANGE_THRESHOLD = 0.15  # Minimum |ΔNDVI| to be considered a real change

# Default analysis scale (meters/pixel) — matches Sentinel-2 10m bands
DEFAULT_SCALE = 10


class EarthEngineError(Exception):
    """Raised for any Earth Engine related failure (auth, query, computation)."""


@dataclass
class ChangeStatistics:
    """Container for area statistics resulting from change detection."""

    total_area_m2: float
    forest_gain_m2: float
    forest_loss_m2: float
    stable_forest_m2: float
    stable_non_forest_m2: float
    mean_ndvi_before: float
    mean_ndvi_after: float


# ---------------------------------------------------------------------------
# Initialization
# ---------------------------------------------------------------------------
def initialize_earth_engine(project_id: str | None = None) -> None:
    """
    Initialize the Earth Engine API, attempting normal initialization first
    and falling back to interactive authentication if no valid credentials
    are found (useful for local development).

    Args:
        project_id: Optional Google Cloud project ID registered for Earth Engine.

    Raises:
        EarthEngineError: If initialization fails after an authentication attempt.
    """
    try:
        if project_id:
            ee.Initialize(project=project_id)
        else:
            ee.Initialize()
        logger.info("Earth Engine initialized successfully.")
    except Exception as first_error:  # noqa: BLE001 - EE raises generic Exception
        logger.warning("Initial EE init failed (%s). Attempting authentication...", first_error)
        try:
            ee.Authenticate()
            if project_id:
                ee.Initialize(project=project_id)
            else:
                ee.Initialize()
            logger.info("Earth Engine authenticated and initialized successfully.")
        except Exception as auth_error:  # noqa: BLE001
            raise EarthEngineError(
                "Failed to initialize Google Earth Engine. Please verify your "
                "credentials and project configuration. "
                f"Details: {auth_error}"
            ) from auth_error


# ---------------------------------------------------------------------------
# Imagery retrieval
# ---------------------------------------------------------------------------
def _mask_clouds_s2(image: ee.Image) -> ee.Image:
    """
    Mask clouds in a Sentinel-2 SR image using the s2cloudless probability
    collection joined by system:index.
    """
    cloud_prob = ee.Image(image.get("cloud_mask")).select("probability")
    is_cloud = cloud_prob.gte(CLOUD_PROB_THRESHOLD)
    return image.updateMask(is_cloud.Not()).divide(10000).copyProperties(
        image, ["system:time_start"]
    )


def get_sentinel2_composite(
    aoi: ee.Geometry,
    start_date: str,
    end_date: str,
    cloud_filter: int = CLOUD_FILTER_THRESHOLD,
) -> ee.Image:
    """
    Build a median, cloud-masked Sentinel-2 Surface Reflectance composite
    for the given area of interest and date range.

    Args:
        aoi: Earth Engine geometry defining the region of interest.
        start_date: ISO date string (YYYY-MM-DD), inclusive start.
        end_date: ISO date string (YYYY-MM-DD), exclusive end.
        cloud_filter: Maximum CLOUDY_PIXEL_PERCENTAGE for initial filtering.

    Returns:
        A single cloud-masked, median-composited ee.Image clipped to the AOI.

    Raises:
        EarthEngineError: If no images are found for the given parameters.
    """
    try:
        s2_sr = (
            ee.ImageCollection(SENTINEL2_COLLECTION)
            .filterBounds(aoi)
            .filterDate(start_date, end_date)
            .filter(ee.Filter.lte("CLOUDY_PIXEL_PERCENTAGE", cloud_filter))
        )

        s2_clouds = (
            ee.ImageCollection(CLOUD_PROBABILITY_COLLECTION)
            .filterBounds(aoi)
            .filterDate(start_date, end_date)
        )

        # Join the two collections by system:index so each image carries its
        # matching cloud-probability mask.
        joined = ee.Join.saveFirst("cloud_mask").apply(
            primary=s2_sr,
            secondary=s2_clouds,
            condition=ee.Filter.equals(leftField="system:index", rightField="system:index"),
        )

        collection = ee.ImageCollection(joined).map(_mask_clouds_s2)

        count = collection.size().getInfo()
        if count == 0:
            raise EarthEngineError(
                f"No Sentinel-2 images found between {start_date} and {end_date} "
                "for the selected area. Try widening the date range or increasing "
                "the cloud cover tolerance."
            )

        composite = collection.median().clip(aoi)
        return composite

    except EarthEngineError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise EarthEngineError(f"Failed to retrieve Sentinel-2 imagery: {exc}") from exc


# ---------------------------------------------------------------------------
# NDVI computation
# ---------------------------------------------------------------------------
def compute_ndvi(image: ee.Image) -> ee.Image:
    """
    Compute NDVI = (NIR - RED) / (NIR + RED) using Sentinel-2 bands B8 (NIR)
    and B4 (Red).

    Args:
        image: A Sentinel-2 surface reflectance image (reflectance scaled 0-1).

    Returns:
        Single-band ee.Image named 'NDVI'.
    """
    ndvi = image.normalizedDifference(["B8", "B4"]).rename("NDVI")
    return ndvi


# ---------------------------------------------------------------------------
# Change detection
# ---------------------------------------------------------------------------
def detect_forest_change(
    ndvi_before: ee.Image,
    ndvi_after: ee.Image,
    forest_threshold: float = NDVI_FOREST_THRESHOLD,
    change_threshold: float = NDVI_CHANGE_THRESHOLD,
) -> Dict[str, ee.Image]:
    """
    Detect forest gain and forest loss between two NDVI images.

    Classification logic:
        - forest_before = NDVI_before >= forest_threshold
        - forest_after  = NDVI_after  >= forest_threshold
        - loss  = forest_before AND NOT forest_after AND (NDVI_before - NDVI_after) >= change_threshold
        - gain  = NOT forest_before AND forest_after AND (NDVI_after - NDVI_before) >= change_threshold
        - stable_forest = forest_before AND forest_after
        - stable_non_forest = NOT forest_before AND NOT forest_after

    Returns:
        Dictionary of binary ee.Image masks: 'gain', 'loss', 'stable_forest',
        'stable_non_forest', 'forest_before', 'forest_after', 'ndvi_diff'.
    """
    forest_before = ndvi_before.gte(forest_threshold)
    forest_after = ndvi_after.gte(forest_threshold)
    ndvi_diff = ndvi_after.subtract(ndvi_before).rename("NDVI_DIFF")

    loss = (
        forest_before.And(forest_after.Not())
        .And(ndvi_diff.lte(-change_threshold))
        .rename("loss")
    )
    gain = (
        forest_before.Not()
        .And(forest_after)
        .And(ndvi_diff.gte(change_threshold))
        .rename("gain")
    )
    stable_forest = forest_before.And(forest_after).rename("stable_forest")
    stable_non_forest = forest_before.Not().And(forest_after.Not()).rename("stable_non_forest")

    return {
        "gain": gain,
        "loss": loss,
        "stable_forest": stable_forest,
        "stable_non_forest": stable_non_forest,
        "forest_before": forest_before.rename("forest_before"),
        "forest_after": forest_after.rename("forest_after"),
        "ndvi_diff": ndvi_diff,
    }


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
def compute_area_statistics(
    aoi: ee.Geometry,
    change_masks: Dict[str, ee.Image],
    ndvi_before: ee.Image,
    ndvi_after: ee.Image,
    scale: int = DEFAULT_SCALE,
) -> ChangeStatistics:
    """
    Compute pixel-area statistics (in square meters) for each change category,
    plus mean NDVI values for the before/after periods.

    Args:
        aoi: Region of interest geometry.
        change_masks: Output dictionary from detect_forest_change().
        ndvi_before: NDVI image for the "before" period.
        ndvi_after: NDVI image for the "after" period.
        scale: Pixel resolution in meters for the reduction.

    Returns:
        ChangeStatistics dataclass with all computed areas and means.

    Raises:
        EarthEngineError: If the reduceRegion computation fails.
    """
    try:
        pixel_area = ee.Image.pixelArea()

        def _area_sum(mask: ee.Image) -> float:
            area_image = pixel_area.updateMask(mask)
            result = area_image.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=aoi,
                scale=scale,
                maxPixels=1e10,
                bestEffort=True,
            )
            value = result.get("area")
            return float(value.getInfo() or 0.0)

        total_area = float(
            pixel_area.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=aoi,
                scale=scale,
                maxPixels=1e10,
                bestEffort=True,
            ).get("area").getInfo()
            or 0.0
        )

        gain_area = _area_sum(change_masks["gain"])
        loss_area = _area_sum(change_masks["loss"])
        stable_forest_area = _area_sum(change_masks["stable_forest"])
        stable_non_forest_area = _area_sum(change_masks["stable_non_forest"])

        mean_ndvi_before = ndvi_before.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=aoi, scale=scale, maxPixels=1e10, bestEffort=True
        ).get("NDVI")
        mean_ndvi_after = ndvi_after.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=aoi, scale=scale, maxPixels=1e10, bestEffort=True
        ).get("NDVI")

        mean_before_val = mean_ndvi_before.getInfo()
        mean_after_val = mean_ndvi_after.getInfo()

        return ChangeStatistics(
            total_area_m2=total_area,
            forest_gain_m2=gain_area,
            forest_loss_m2=loss_area,
            stable_forest_m2=stable_forest_area,
            stable_non_forest_m2=stable_non_forest_area,
            mean_ndvi_before=float(mean_before_val) if mean_before_val is not None else 0.0,
            mean_ndvi_after=float(mean_after_val) if mean_after_val is not None else 0.0,
        )

    except Exception as exc:  # noqa: BLE001
        raise EarthEngineError(f"Failed to compute area statistics: {exc}") from exc


def get_map_tile_url(image: ee.Image, vis_params: dict) -> str:
    """
    Generate an XYZ tile URL template for an Earth Engine image so it can be
    overlaid on a Folium map.

    Args:
        image: The ee.Image to render.
        vis_params: Visualization parameters (bands, min, max, palette).

    Returns:
        A tile URL template string usable by folium.raster_layers.TileLayer.
    """
    try:
        map_id_dict = image.getMapId(vis_params)
        return map_id_dict["tile_fetcher"].url_format
    except Exception as exc:  # noqa: BLE001
        raise EarthEngineError(f"Failed to generate map tiles: {exc}") from exc


def get_thumbnail_url(
    image: ee.Image,
    region: ee.Geometry,
    vis_params: dict,
    dimensions: int = 640,
) -> str:
    """
    Generate a static PNG thumbnail URL for an Earth Engine image, clipped to
    a region. Used by the UI's before/after image-comparison slider.

    Args:
        image: The ee.Image to render.
        region: Geometry to clip/frame the thumbnail to.
        vis_params: Visualization parameters (bands, min, max, gamma).
        dimensions: Max width/height in pixels of the output thumbnail.

    Returns:
        A direct PNG URL string.

    Raises:
        EarthEngineError: If thumbnail generation fails.
    """
    try:
        params = dict(vis_params)
        params.update({"region": region, "dimensions": dimensions, "format": "png"})
        return image.getThumbURL(params)
    except Exception as exc:  # noqa: BLE001
        raise EarthEngineError(f"Failed to generate thumbnail image: {exc}") from exc


def geometry_from_bbox(bbox: Tuple[float, float, float, float]) -> ee.Geometry:
    """Create an ee.Geometry.Rectangle from a (min_lon, min_lat, max_lon, max_lat) tuple."""
    return ee.Geometry.Rectangle(list(bbox))
