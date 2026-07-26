"""
ai_summary.py
=============
Generates a natural-language "AI summary" of the detected forest change
results. This module uses a deterministic, template-driven narrative engine
(no external LLM dependency required), making the app fully self-contained
and free to run. The architecture is designed so an external LLM API call
(e.g., a Gemini or Claude API call) could be swapped in later with minimal
changes — see `generate_ai_summary()` docstring for the extension point.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from utils.ee_functions import ChangeStatistics
from utils.helpers import format_area, percentage


@dataclass
class SummaryResult:
    """Structured summary output for display and PDF export."""

    headline: str
    narrative: str
    severity: str  # one of: "positive", "neutral", "warning", "critical"
    key_findings: List[str]
    recommendations: List[str]


def _classify_severity(loss_pct: float, gain_pct: float) -> str:
    """Classify overall change severity based on net forest loss percentage."""
    net_change = loss_pct - gain_pct
    if net_change <= 0:
        return "positive"
    if net_change < 2:
        return "neutral"
    if net_change < 8:
        return "warning"
    return "critical"


def generate_ai_summary(
    stats: ChangeStatistics,
    location_name: str,
    start_date: str,
    end_date: str,
) -> SummaryResult:
    """
    Build a human-readable AI-style summary from computed change statistics.

    Extension point:
        To integrate a true generative LLM, replace the body of this function
        with an API call (e.g., Anthropic/Gemini) that receives `stats` as
        structured JSON context and returns a narrative string. Keep the
        `SummaryResult` return contract so the rest of the app (UI + PDF
        report) does not need to change.

    Args:
        stats: Computed ChangeStatistics from ee_functions.compute_area_statistics.
        location_name: Human-readable location label.
        start_date: Before-period date string.
        end_date: After-period date string.

    Returns:
        A populated SummaryResult.
    """
    total = stats.total_area_m2
    gain_pct = percentage(stats.forest_gain_m2, total)
    loss_pct = percentage(stats.forest_loss_m2, total)
    stable_forest_pct = percentage(stats.stable_forest_m2, total)
    ndvi_delta = stats.mean_ndvi_after - stats.mean_ndvi_before

    severity = _classify_severity(loss_pct, gain_pct)

    net_forest_change_m2 = stats.forest_gain_m2 - stats.forest_loss_m2
    trend_word = "increased" if net_forest_change_m2 >= 0 else "decreased"

    headline_map = {
        "positive": f"🟢 Net Forest Gain Detected in {location_name}",
        "neutral": f"🟡 Minor Forest Change Detected in {location_name}",
        "warning": f"🟠 Notable Forest Loss Detected in {location_name}",
        "critical": f"🔴 Significant Deforestation Detected in {location_name}",
    }
    headline = headline_map[severity]

    narrative = (
        f"Between {start_date} and {end_date}, satellite analysis of the region "
        f"around **{location_name}** shows that vegetation cover has {trend_word} "
        f"by approximately {format_area(abs(net_forest_change_m2))} "
        f"(net change). Forest gain was observed across "
        f"{format_area(stats.forest_gain_m2)} ({gain_pct:.2f}% of the analyzed area), "
        f"while forest loss was detected across {format_area(stats.forest_loss_m2)} "
        f"({loss_pct:.2f}% of the analyzed area). Stable forest cover accounts for "
        f"{stable_forest_pct:.2f}% of the total area. "
        f"The average NDVI (vegetation health index) changed from "
        f"{stats.mean_ndvi_before:.3f} to {stats.mean_ndvi_after:.3f} "
        f"(Δ = {ndvi_delta:+.3f}), which is "
        f"{'a positive sign of vegetation recovery or growth' if ndvi_delta >= 0 else 'indicative of vegetation stress, clearing, or degradation'}."
    )

    key_findings = [
        f"Total analyzed area: {format_area(total)}",
        f"Forest gain: {format_area(stats.forest_gain_m2)} ({gain_pct:.2f}%)",
        f"Forest loss: {format_area(stats.forest_loss_m2)} ({loss_pct:.2f}%)",
        f"Stable forest: {format_area(stats.stable_forest_m2)} ({stable_forest_pct:.2f}%)",
        f"Mean NDVI before: {stats.mean_ndvi_before:.3f} | after: {stats.mean_ndvi_after:.3f}",
    ]

    recommendations: List[str] = []
    if severity in ("warning", "critical"):
        recommendations.extend(
            [
                "Cross-reference detected loss zones with local land-use permits "
                "and logging concessions to identify legality of clearing activity.",
                "Deploy higher-resolution imagery (e.g., PlanetScope) over the "
                "highest-loss sub-regions for validation.",
                "Alert regional environmental authorities if loss overlaps with "
                "protected or conservation areas.",
                "Schedule a follow-up analysis in 30-60 days to track whether "
                "the loss trend continues or stabilizes.",
            ]
        )
    elif severity == "neutral":
        recommendations.extend(
            [
                "Continue periodic monitoring — no immediate action required.",
                "Consider extending the analysis window to detect longer-term trends.",
            ]
        )
    else:
        recommendations.extend(
            [
                "Document reforestation or afforestation success for reporting "
                "and carbon-credit verification purposes.",
                "Continue monitoring to ensure gains are sustained through the next season.",
            ]
        )

    return SummaryResult(
        headline=headline,
        narrative=narrative,
        severity=severity,
        key_findings=key_findings,
        recommendations=recommendations,
    )
