"""
ui_components.py
=================
Reusable, presentation-only UI building blocks for the premium Forest Change
Detection AI dashboard. Every function here is purely front-end: it renders
HTML/CSS/JS (via st.markdown or components.html) or configures a Plotly
figure theme. None of these functions touch Earth Engine, geocoding, or any
other backend logic — they only consume already-computed data.

Design language: glassmorphism cards, 20px+ radii, Inter/Poppins typography,
gradient accents (#16A34A -> #22C55E -> #38BDF8) on a deep navy canvas
(#0B1220 / #111827), inspired by Linear, Stripe Dashboard, Vercel, and Arc.
"""

from __future__ import annotations

import html as _html
import itertools
from contextlib import contextmanager
from typing import Iterator, List, Optional, Sequence

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# Design tokens (kept in sync with assets/styles.css :root variables)
# ---------------------------------------------------------------------------
COLOR_PRIMARY = "#16A34A"
COLOR_SECONDARY = "#22C55E"
COLOR_BG = "#0B1220"
COLOR_CARD = "#111827"
COLOR_ACCENT = "#38BDF8"
COLOR_DANGER = "#EF4444"
COLOR_TEXT = "#F8FAFC"
COLOR_MUTED = "#94A3B8"

PLOTLY_FONT = "Inter, -apple-system, sans-serif"


# ---------------------------------------------------------------------------
# Inline icon set (Lucide-style, stroke=currentColor) — no external requests
# ---------------------------------------------------------------------------
ICONS = {
    "leaf": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 4 13H2a10 10 0 0 0 10 10 10 10 0 0 0 10-10c0-5-3-7-6-9-2-1.5-3-3-3-5-2 0-4 1-5 3-2 3 0 6 3 8"/></svg>',
    "tree": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22v-7l-2-2"/><path d="M12 15l2-2"/><path d="M12 3 6 12h3l-3 5h4"/><path d="m12 3 6 9h-3l3 5h-4"/></svg>',
    "map": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/><line x1="9" y1="3" x2="9" y2="18"/><line x1="15" y1="6" x2="15" y2="21"/></svg>',
    "chart-bar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/></svg>',
    "chart-pie": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/></svg>',
    "download": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    "sliders": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg>',
    "trending-up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>',
    "trending-down": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/><polyline points="17 18 23 18 23 12"/></svg>',
    "activity": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
    "zap": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    "globe": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    "arrow-right": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "cpu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="1" y1="15" x2="4" y2="15"/><line x1="20" y1="15" x2="23" y2="15"/></svg>',
    "github": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 .3a12 12 0 0 0-3.8 23.4c.6.1.8-.3.8-.6v-2.2c-3.3.7-4-1.6-4-1.6-.6-1.4-1.4-1.8-1.4-1.8-1.1-.8.1-.8.1-.8 1.2.1 1.9 1.3 1.9 1.3 1.1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.8-1.6-2.7-.3-5.4-1.3-5.4-5.9 0-1.3.5-2.4 1.3-3.2-.1-.3-.6-1.5.1-3.2 0 0 1-.3 3.4 1.2a11.7 11.7 0 0 1 6.2 0c2.4-1.6 3.4-1.2 3.4-1.2.7 1.7.2 2.9.1 3.2.8.8 1.3 1.9 1.3 3.2 0 4.6-2.7 5.6-5.4 5.9.4.4.8 1.1.8 2.2v3.3c0 .3.2.7.8.6A12 12 0 0 0 12 .3z"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8z"/></svg>',
    "sun": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.2" y1="4.2" x2="5.6" y2="5.6"/><line x1="18.4" y1="18.4" x2="19.8" y2="19.8"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.2" y1="19.8" x2="5.6" y2="18.4"/><line x1="18.4" y1="5.6" x2="19.8" y2="4.2"/></svg>',
    "alert": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "rocket": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/><path d="m12 15-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/><path d="M9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0"/><path d="M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5"/></svg>',
    "arrow-up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>',
}


def icon(name: str, size: int = 18) -> str:
    """Return an inline SVG icon sized to `size` px, colored via currentColor."""
    svg = ICONS.get(name, ICONS["leaf"])
    return svg.replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)


# ---------------------------------------------------------------------------
# Global head injection: fonts + base reset (called once at app start)
# ---------------------------------------------------------------------------
def load_stylesheet(css_path: str) -> None:
    """Inject the compiled stylesheet plus Google Fonts into the page."""
    st.markdown(
        """
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=Poppins:wght@500;600;700;800&display=swap" rel="stylesheet">
        """,
        unsafe_allow_html=True,
    )
    try:
        with open(css_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass


# ---------------------------------------------------------------------------
# Sticky top navigation
# ---------------------------------------------------------------------------
def top_navbar(nav_items: Sequence[str] = ("Overview", "Map", "Insights", "Reports")) -> None:
    """Render a sticky glass navigation bar with brand mark and section links."""
    links_html = "".join(
        f'<a href="#{item.lower().replace(" ", "-")}" class="fcd-nav-link">{item}</a>'
        for item in nav_items
    )
    st.markdown(
        f"""
        <div class="fcd-navbar">
            <div class="fcd-navbar-inner">
                <div class="fcd-brand">
                    <span class="fcd-brand-icon">{icon('tree', 20)}</span>
                    <span class="fcd-brand-text">Forest Change <span class="fcd-brand-accent">AI</span></span>
                </div>
                <nav class="fcd-nav-links">{links_html}</nav>
                <div class="fcd-nav-actions">
                    <span class="fcd-live-dot"></span>
                    <span class="fcd-nav-status">Earth Engine Connected</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Hero banner
# ---------------------------------------------------------------------------
def hero_section(
    stats_preview: Optional[Sequence[tuple]] = None,
) -> None:
    """
    Render the landing hero banner with animated gradient background,
    headline, subcopy, and small trust badges. `stats_preview` is an
    optional list of (value, label) tuples shown as a mini strip.
    """
    badges = "".join(
        f'<div class="fcd-hero-badge">{icon(ic, 14)}<span>{txt}</span></div>'
        for ic, txt in [
            ("globe", "Global Coverage"),
            ("cpu", "Google Earth Engine"),
            ("shield", "Satellite-Verified"),
        ]
    )

    preview_html = ""
    if stats_preview:
        cards = "".join(
            f"""<div class="fcd-hero-stat">
                    <div class="fcd-hero-stat-value">{val}</div>
                    <div class="fcd-hero-stat-label">{lab}</div>
                </div>"""
            for val, lab in stats_preview
        )
        preview_html = f'<div class="fcd-hero-stats">{cards}</div>'

    st.markdown(
        f"""
        <div class="fcd-hero" id="overview">
            <div class="fcd-hero-glow fcd-hero-glow-1"></div>
            <div class="fcd-hero-glow fcd-hero-glow-2"></div>
            <div class="fcd-hero-content">
                <div class="fcd-hero-badges">{badges}</div>
                <h1 class="fcd-hero-title">
                    Monitor the world's forests
                    <span class="fcd-gradient-text">from orbit, in seconds.</span>
                </h1>
                <p class="fcd-hero-subtitle">
                    Search any location on Earth, pick two dates, and let AI-assisted satellite
                    analysis reveal exactly where forest was gained or lost — backed by
                    Sentinel-2 imagery and Google Earth Engine.
                </p>
                {preview_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Section header helper
# ---------------------------------------------------------------------------
def section_header(icon_name: str, title: str, subtitle: str = "", anchor: str = "") -> None:
    """Render a consistent section header with icon chip, title, and subtitle."""
    anchor_html = f'<span id="{anchor}"></span>' if anchor else ""
    sub_html = f'<p class="fcd-section-subtitle">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f"""
        {anchor_html}
        <div class="fcd-section-header fcd-animate-fade-up">
            <div class="fcd-section-icon">{icon(icon_name, 20)}</div>
            <div>
                <h2 class="fcd-section-title">{title}</h2>
                {sub_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# KPI cards with animated counters (self-contained HTML component)
# ---------------------------------------------------------------------------
def kpi_grid(cards: List[dict]) -> None:
    """
    Render a responsive grid of glassmorphism KPI cards with animated
    count-up numbers and trend chips.

    Each card dict supports:
        icon: icon key from ICONS
        label: str
        value: numeric target value for the animated counter
        prefix / suffix: strings wrapped around the animated number
        decimals: int, decimal places to animate to
        trend: "up" | "down" | "flat"
        trend_label: str, e.g. "+3.2% vs before"
        accent: hex color for the icon chip / progress glow
    """
    card_blocks = []
    for i, c in enumerate(cards):
        trend_icon = {"up": "trending-up", "down": "trending-down", "flat": "activity"}.get(c.get("trend", "flat"), "activity")
        trend_class = {"up": "fcd-trend-up", "down": "fcd-trend-down", "flat": "fcd-trend-flat"}.get(c.get("trend", "flat"), "fcd-trend-flat")
        accent = c.get("accent", COLOR_PRIMARY)
        card_blocks.append(
            f"""
            <div class="fcd-kpi-card fcd-animate-fade-up" style="animation-delay:{i * 90}ms; --accent:{accent}">
                <div class="fcd-kpi-top">
                    <div class="fcd-kpi-icon" style="background:{accent}22; color:{accent}">{icon(c.get('icon', 'leaf'), 20)}</div>
                    <div class="fcd-kpi-trend {trend_class}">{icon(trend_icon, 12)}<span>{_html.escape(str(c.get('trend_label', '')))}</span></div>
                </div>
                <div class="fcd-kpi-value" data-target="{c.get('value', 0)}" data-decimals="{c.get('decimals', 0)}" data-prefix="{_html.escape(c.get('prefix', ''))}" data-suffix="{_html.escape(c.get('suffix', ''))}">
                    {c.get('prefix', '')}0{c.get('suffix', '')}
                </div>
                <div class="fcd-kpi-label">{_html.escape(c.get('label', ''))}</div>
            </div>
            """
        )

    # NOTE: components.html renders inside a sandboxed iframe that cannot see
    # the parent page's <style> tag, so every rule this grid needs is embedded
    # inline here (colors are duplicated from assets/styles.css design tokens).
    grid_html = f"""
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        html, body {{ background: transparent !important; font-family: 'Inter', -apple-system, sans-serif; }}
        .fcd-kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1.1rem;
        }}
        .fcd-kpi-card {{
            background: linear-gradient(180deg, rgba(255,255,255,0.06), rgba(255,255,255,0.015)), rgba(17,24,39,0.75);
            border: 1px solid rgba(148,163,184,0.16);
            border-radius: 20px;
            padding: 1.25rem 1.25rem 1.05rem 1.25rem;
            transition: transform 0.25s ease, box-shadow 0.25s ease;
            opacity: 0;
            animation: fcd-fade-up 0.6s cubic-bezier(0.22,1,0.36,1) forwards;
        }}
        .fcd-kpi-card:hover {{ transform: translateY(-4px); box-shadow: 0 18px 38px rgba(0,0,0,0.45); }}
        @keyframes fcd-fade-up {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        .fcd-kpi-top {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.85rem; }}
        .fcd-kpi-icon {{ width: 38px; height: 38px; border-radius: 11px; display: flex; align-items: center; justify-content: center; }}
        .fcd-kpi-trend {{ display: flex; align-items: center; gap: 0.25rem; font-size: 0.7rem; font-weight: 700; padding: 0.2rem 0.55rem; border-radius: 999px; white-space: nowrap; }}
        .fcd-trend-up {{ color: #4ade80; background: rgba(74,222,128,0.14); }}
        .fcd-trend-down {{ color: #f87171; background: rgba(248,113,113,0.14); }}
        .fcd-trend-flat {{ color: #94a3b8; background: rgba(148,163,184,0.14); }}
        .fcd-kpi-value {{ font-family: 'Poppins', sans-serif; font-size: 1.85rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em; }}
        .fcd-kpi-label {{ font-size: 0.8rem; color: #94A3B8; margin-top: 0.25rem; font-weight: 500; }}
    </style>
    <div class="fcd-kpi-grid">
        {''.join(card_blocks)}
    </div>
    <script>
    (function() {{
        const counters = document.querySelectorAll('.fcd-kpi-value[data-target]');
        counters.forEach((el) => {{
            const target = parseFloat(el.getAttribute('data-target')) || 0;
            const decimals = parseInt(el.getAttribute('data-decimals')) || 0;
            const prefix = el.getAttribute('data-prefix') || '';
            const suffix = el.getAttribute('data-suffix') || '';
            let startTime = null;
            const duration = 1200;
            function step(ts) {{
                if (!startTime) startTime = ts;
                const progress = Math.min((ts - startTime) / duration, 1);
                const eased = 1 - Math.pow(1 - progress, 3);
                const current = target * eased;
                el.textContent = prefix + current.toFixed(decimals) + suffix;
                if (progress < 1) requestAnimationFrame(step);
            }}
            requestAnimationFrame(step);
        }});
    }})();
    </script>
    """
    # Fixed generous height accommodates up to a 2-row wrap on narrow/mobile
    # viewports (components.html cannot dynamically resize with reflow).
    rows = 2 if len(cards) > 2 else 1
    components.html(grid_html, height=rows * 165 + 40, scrolling=False)


# ---------------------------------------------------------------------------
# Glass panel wrapper — a real st.container so widgets nested inside it
# (st_folium maps, st.plotly_chart, st.columns, etc.) are genuine DOM
# children of the card rather than unstyled siblings.
#
# IMPORTANT IMPLEMENTATION NOTE: plain st.markdown("<div>...") ... st.markdown
# ("</div>") pairs do NOT visually wrap other Streamlit elements — Streamlit
# renders every element call as an independent sibling block, so an "open"
# tag and a "close" tag emitted in separate st.markdown calls never actually
# nest around whatever was rendered in between (the browser auto-closes each
# fragment on its own). Using st.container(border=True, key=...) instead
# gives us a single real DOM container we can target with CSS via the
# `st-key-<key>` class Streamlit attaches to it.
# ---------------------------------------------------------------------------
_card_id_counter = itertools.count(1)


@contextmanager
def glass_card(title: str = "", icon_name: str = "", badge: str = "") -> Iterator[st.container]:
    """
    Context manager that renders a glassmorphism card around its `with` block.

    Usage:
        with glass_card("Live Map", icon_name="globe", badge="Sentinel-2"):
            st_folium(fmap, height=560)
    """
    key = f"glass_card_{next(_card_id_counter)}"
    container = st.container(border=True, key=key)
    with container:
        if title:
            badge_html = f'<span class="fcd-card-badge">{_html.escape(badge)}</span>' if badge else ""
            icon_html = f'<span class="fcd-card-icon">{icon(icon_name, 16)}</span>' if icon_name else ""
            st.markdown(
                f'<div class="fcd-card-header">{icon_html}<h3>{_html.escape(title)}</h3>{badge_html}</div>',
                unsafe_allow_html=True,
            )
        yield container

    # Style the real container div (targeted via its stable `st-key-*` class)
    # to look like a glassmorphism panel, overriding Streamlit's default
    # plain bordered-box appearance.
    st.markdown(
        f"""
        <style>
        div.st-key-{key} {{
            animation: fcd-fade-up 0.7s cubic-bezier(0.22, 1, 0.36, 1) both;
        }}
        div.st-key-{key} > div[data-testid="stVerticalBlockBorderWrapper"] {{
            background: linear-gradient(180deg, rgba(255,255,255,0.045), rgba(255,255,255,0.015)), rgba(17,24,39,0.6);
            border: 1px solid rgba(148,163,184,0.14) !important;
            border-radius: 20px !important;
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            box-shadow: 0 12px 32px rgba(0,0,0,0.28);
            transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
        }}
        div.st-key-{key} > div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
            border-color: rgba(56,189,248,0.35) !important;
            box-shadow: 0 20px 45px rgba(0,0,0,0.4);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Timeline component
# ---------------------------------------------------------------------------
def render_timeline(events: List[dict]) -> None:
    """
    Render a vertical animated timeline.
    Each event dict: {"title": str, "subtitle": str, "time": str, "status": "done"|"active"|"pending"}
    """
    items = []
    for e in events:
        status = e.get("status", "pending")
        dot_icon = icon("check", 12) if status == "done" else ""
        items.append(
            f"""
            <div class="fcd-timeline-item fcd-timeline-{status}">
                <div class="fcd-timeline-dot">{dot_icon}</div>
                <div class="fcd-timeline-content">
                    <div class="fcd-timeline-row">
                        <span class="fcd-timeline-title">{_html.escape(e.get('title', ''))}</span>
                        <span class="fcd-timeline-time">{_html.escape(e.get('time', ''))}</span>
                    </div>
                    <div class="fcd-timeline-subtitle">{_html.escape(e.get('subtitle', ''))}</div>
                </div>
            </div>
            """
        )
    st.markdown(f'<div class="fcd-timeline">{"".join(items)}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Skeleton loaders
# ---------------------------------------------------------------------------
def skeleton_block(height: int = 24, width: str = "100%", radius: int = 10) -> str:
    return f'<div class="fcd-skeleton" style="height:{height}px;width:{width};border-radius:{radius}px;"></div>'


def render_loading_skeletons() -> None:
    """Render a full-dashboard skeleton state while the pipeline is running."""
    st.markdown(
        f"""
        <div class="fcd-kpi-grid">
            {''.join(f'<div class="fcd-kpi-card fcd-skeleton-card">{skeleton_block(38, "60%")}{skeleton_block(14, "80%")}</div>' for _ in range(4))}
        </div>
        <div class="fcd-glass-card" style="margin-top:1.5rem;">
            <div class="fcd-card-body">
                {skeleton_block(360, "100%", 16)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Before / After image comparison slider
# ---------------------------------------------------------------------------
def image_comparison_slider(before_url: str, after_url: str, height: int = 460) -> None:
    """Render a draggable before/after image comparison widget."""
    widget_html = f"""
    <style>
        * {{ box-sizing: border-box; font-family: 'Inter', sans-serif; }}
        .ic-wrap {{
            position: relative; width: 100%; height: {height}px;
            border-radius: 20px; overflow: hidden; user-select: none;
            box-shadow: 0 20px 50px rgba(0,0,0,0.45);
            border: 1px solid rgba(148,163,184,0.15);
        }}
        .ic-img {{ position:absolute; top:0; left:0; width:100%; height:100%; object-fit: cover; }}
        .ic-after {{ clip-path: inset(0 0 0 50%); }}
        .ic-divider {{
            position: absolute; top:0; bottom:0; left:50%; width:3px;
            background: linear-gradient(180deg,#38BDF8,#22C55E);
            box-shadow: 0 0 16px rgba(56,189,248,0.7); cursor: ew-resize;
        }}
        .ic-handle {{
            position:absolute; top:50%; left:50%; transform:translate(-50%,-50%);
            width:44px; height:44px; border-radius:50%;
            background: rgba(15,23,42,0.85); border:2px solid #38BDF8;
            display:flex; align-items:center; justify-content:center;
            cursor: ew-resize; box-shadow: 0 6px 20px rgba(0,0,0,0.5);
        }}
        .ic-handle svg {{ width:18px; height:18px; stroke:#f8fafc; }}
        .ic-label {{
            position:absolute; top:14px; padding:6px 14px; border-radius:999px;
            font-size:12px; font-weight:700; letter-spacing:0.03em;
            background: rgba(15,23,42,0.75); backdrop-filter: blur(6px);
            color:#f8fafc; border:1px solid rgba(255,255,255,0.15);
        }}
        .ic-label-before {{ left:14px; }}
        .ic-label-after {{ right:14px; }}
    </style>
    <div class="ic-wrap" id="icWrap">
        <img class="ic-img ic-before" src="{before_url}" draggable="false"/>
        <img class="ic-img ic-after" id="icAfter" src="{after_url}" draggable="false"/>
        <div class="ic-label ic-label-before">BEFORE</div>
        <div class="ic-label ic-label-after">AFTER</div>
        <div class="ic-divider" id="icDivider">
            <div class="ic-handle">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 6 3 12 9 18"/><polyline points="15 6 21 12 15 18"/></svg>
            </div>
        </div>
    </div>
    <script>
        const wrap = document.getElementById('icWrap');
        const after = document.getElementById('icAfter');
        const divider = document.getElementById('icDivider');
        let dragging = false;

        function setPosition(clientX) {{
            const rect = wrap.getBoundingClientRect();
            let x = ((clientX - rect.left) / rect.width) * 100;
            x = Math.max(2, Math.min(98, x));
            after.style.clipPath = `inset(0 0 0 ${{x}}%)`;
            divider.style.left = x + '%';
        }}
        wrap.addEventListener('mousedown', (e) => {{ dragging = true; setPosition(e.clientX); }});
        window.addEventListener('mouseup', () => dragging = false);
        window.addEventListener('mousemove', (e) => {{ if (dragging) setPosition(e.clientX); }});
        wrap.addEventListener('touchstart', (e) => setPosition(e.touches[0].clientX));
        wrap.addEventListener('touchmove', (e) => setPosition(e.touches[0].clientX));
    </script>
    """
    components.html(widget_html, height=height + 20, scrolling=False)


# ---------------------------------------------------------------------------
# Floating action buttons (JS-only, no server callback required)
# ---------------------------------------------------------------------------
def render_scroll_top_fab() -> None:
    """Render a floating 'back to top' button, fixed to the viewport."""
    st.markdown(
        f"""
        <a href="#top-anchor" class="fcd-fab fcd-fab-scroll" title="Back to top">
            {icon('arrow-up', 20)}
        </a>
        <span id="top-anchor"></span>
        """,
        unsafe_allow_html=True,
    )


def apply_fab_class(streamlit_button_key: str) -> None:
    """
    Inject CSS that turns a Streamlit button (identified by its `key`) into a
    floating circular action button pinned to the bottom-right corner.
    Relies on Streamlit's `st-key-<key>` container class (Streamlit >= 1.30).
    """
    st.markdown(
        f"""
        <style>
        div.st-key-{streamlit_button_key} {{
            position: fixed;
            bottom: 28px;
            right: 28px;
            z-index: 9998;
            width: auto;
        }}
        div.st-key-{streamlit_button_key} button {{
            border-radius: 999px !important;
            width: 64px; height: 64px;
            padding: 0 !important;
            font-size: 26px !important;
            box-shadow: 0 12px 32px rgba(22,163,74,0.55) !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Plotly dark theme + chart builders
# ---------------------------------------------------------------------------
def _apply_dark_layout(fig: go.Figure, title: str = "", height: int = 340) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(family=PLOTLY_FONT, size=15, color=COLOR_TEXT), x=0.02),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=PLOTLY_FONT, color=COLOR_MUTED, size=12),
        height=height,
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5, font=dict(color=COLOR_MUTED)),
        hoverlabel=dict(bgcolor=COLOR_CARD, font_family=PLOTLY_FONT, font_color=COLOR_TEXT, bordercolor=COLOR_ACCENT),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, color=COLOR_MUTED)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,0.12)", zeroline=False, color=COLOR_MUTED)
    return fig


def build_ndvi_area_chart(ndvi_before: float, ndvi_after: float) -> go.Figure:
    """Two-point NDVI trend rendered as a smooth gradient area chart."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=["Before", "After"],
            y=[ndvi_before, ndvi_after],
            mode="lines+markers",
            line=dict(color=COLOR_ACCENT, width=4, shape="spline"),
            marker=dict(size=11, color=COLOR_ACCENT, line=dict(width=2, color=COLOR_BG)),
            fill="tozeroy",
            fillcolor="rgba(56,189,248,0.18)",
            name="Mean NDVI",
            hovertemplate="%{x}: %{y:.3f}<extra></extra>",
        )
    )
    return _apply_dark_layout(fig, "🌿 NDVI Trend (Vegetation Health)")


def build_landcover_donut(gain: float, loss: float, stable_forest: float, stable_non_forest: float) -> go.Figure:
    """Donut chart of land-cover category breakdown."""
    labels = ["Forest Gain", "Forest Loss", "Stable Forest", "Stable Non-Forest"]
    values = [gain, loss, stable_forest, stable_non_forest]
    colors = [COLOR_SECONDARY, COLOR_DANGER, COLOR_PRIMARY, "#475569"]
    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.62,
                marker=dict(colors=colors, line=dict(color=COLOR_BG, width=3)),
                textinfo="percent",
                textfont=dict(color="white", size=12, family=PLOTLY_FONT),
                hovertemplate="%{label}: %{value:,.0f} m² (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(annotations=[dict(text="Land<br>Cover", x=0.5, y=0.5, font=dict(size=14, color=COLOR_TEXT), showarrow=False)])
    return _apply_dark_layout(fig, "🥧 Land Cover Breakdown")


def build_gain_loss_bar(gain_ha: float, loss_ha: float) -> go.Figure:
    """Horizontal bar chart comparing gain vs loss in hectares."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=["Forest Loss", "Forest Gain"],
            x=[loss_ha, gain_ha],
            orientation="h",
            marker=dict(
                color=[COLOR_DANGER, COLOR_SECONDARY],
                line=dict(width=0),
                cornerradius=8,
            ),
            text=[f"{loss_ha:,.1f} ha", f"{gain_ha:,.1f} ha"],
            textposition="outside",
            textfont=dict(color=COLOR_TEXT),
            hovertemplate="%{y}: %{x:,.2f} ha<extra></extra>",
        )
    )
    return _apply_dark_layout(fig, "📊 Gain vs. Loss (Hectares)", height=260)


def build_stacked_area_composition(gain: float, loss: float, stable_forest: float, stable_non_forest: float) -> go.Figure:
    """Two-period stacked area chart showing composition shift before -> after."""
    before_forest = stable_forest + loss
    before_non_forest = stable_non_forest + gain
    after_forest = stable_forest + gain
    after_non_forest = stable_non_forest + loss

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=["Before", "After"], y=[before_forest, after_forest],
            mode="lines", name="Forest", stackgroup="one",
            line=dict(width=0.5, color=COLOR_PRIMARY), fillcolor="rgba(22,163,74,0.55)",
            hovertemplate="%{x} — Forest: %{y:,.0f} m²<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=["Before", "After"], y=[before_non_forest, after_non_forest],
            mode="lines", name="Non-Forest", stackgroup="one",
            line=dict(width=0.5, color="#475569"), fillcolor="rgba(71,85,105,0.45)",
            hovertemplate="%{x} — Non-Forest: %{y:,.0f} m²<extra></extra>",
        )
    )
    return _apply_dark_layout(fig, "📈 Land Cover Composition Shift")


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
def render_footer() -> None:
    st.markdown(
        f"""
        <div class="fcd-footer">
            <div class="fcd-footer-inner">
                <div class="fcd-footer-brand">
                    <span class="fcd-brand-icon">{icon('tree', 18)}</span>
                    <span>Forest Change Detection AI</span>
                </div>
                <p class="fcd-footer-tagline">
                    Satellite-powered deforestation &amp; reforestation monitoring —
                    built with Google Earth Engine, Sentinel-2 &amp; Streamlit.
                </p>
                <div class="fcd-footer-links">
                    <span>MIT Licensed</span>
                    <span>&bull;</span>
                    <span>Not a substitute for ground-truth verification</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
