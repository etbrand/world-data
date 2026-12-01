# Generated copy of py-common/worlddata_core/charts_compare.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""The Comparisons page's bubble chart (the port of r-shiny/R/plots.R's
indicator scatter): one bubble per country, at its values of two World Bank
indicators, sized by population. Same conventions as charts.py."""

import math
from typing import Any

import pandas as pd

from .charts import PLOT_COLORS, base_layout
from .content import INDICATORS


def scatter_sizes(population: pd.Series) -> list[float]:
    """Bubble diameters in px: 6 to 40, the area growing with population (so
    the diameter with its square root)."""
    population = population.fillna(0).astype(float)
    largest = max(float(population.max()) if len(population) else 0, 1)
    return [6 + 34 * math.sqrt(p / largest) for p in population]


def _number(x: float) -> str:
    return f"{x:,.1f}".rstrip("0").rstrip(".")


def _axis(key: str) -> dict[str, Any]:
    indicator = INDICATORS[key]
    # Log axes: a tick per power of ten only, as R's (no "2" and "5" between)
    log = {"dtick": 1} if indicator["log"] else {}
    return {
        "type": "log" if indicator["log"] else "linear",
        "title": {"text": indicator["label"], "font": {"size": 12}, "standoff": 12},
        # Compact tick labels: 10k, 1M, 1B
        "tickformat": "~s",
        "exponentformat": "B",
        **log,
        "gridcolor": PLOT_COLORS["grid"],
        "linecolor": PLOT_COLORS["grid"],
        "showline": True,
        "zeroline": False,
        "ticks": "",
        "fixedrange": True,
    }


def indicator_scatter_chart(data: pd.DataFrame, x_key: str, y_key: str, labels: bool = False) -> dict[str, Any]:
    """Bubbles for `data` (indicator_scatter_data(): name, iso3, population,
    x, y), in its (stable) row order, so a change of indicators moves each
    bubble to its new place. Values that are missing, or can't go on a log
    axis, aren't drawn. `labels`: name each bubble (for a handful, e.g. the
    regions)."""
    x = data["x"].astype(float)
    y = data["y"].astype(float)
    if INDICATORS[x_key]["log"]:
        x = x.where(x > 0)
    if INDICATORS[y_key]["log"]:
        y = y.where(y > 0)
    drawn = x.notna() & y.notna()
    # Sizes relative to the region's most populous country, drawn or not
    sizes = [s for s, keep in zip(scatter_sizes(data["population"]), drawn) if keep]
    d = data.assign(x=x, y=y)[drawn]
    population = d["population"].fillna(0)

    x_label, y_label = INDICATORS[x_key]["label"], INDICATORS[y_key]["label"]
    hover = [
        f"<b>{n}</b><br>{x_label}: {_number(xv)}<br>{y_label}: {_number(yv)}<br>Population: {int(p):,}"
        for n, xv, yv, p in zip(d["name"], d["x"], d["y"], population)
    ]
    layout = base_layout(560)
    layout.update(
        # With labels, more room above and to the right, where they can run
        # past the outermost bubbles
        margin={"l": 72, "r": 96 if labels else 32, "t": 40 if labels else 24, "b": 56},
        xaxis=_axis(x_key),
        yaxis=_axis(y_key),
        hovermode="closest",
        # Slow enough to follow the bubbles to their new places
        transition={"duration": 800, "easing": "cubic-in-out"},
    )
    trace = {
        "type": "scatter",
        "mode": "markers+text" if labels else "markers",
        # A bubble's identity, for animating it when the indicators change
        "ids": d["iso3"].tolist(),
        "x": d["x"].tolist(),
        "y": d["y"].tolist(),
        "customdata": hover,
        "hovertemplate": "%{customdata}<extra></extra>",
        "marker": {
            "size": sizes,
            "sizemode": "diameter",
            "color": PLOT_COLORS["bar"],
            "opacity": 0.7,
            "line": {"color": "var(--cds-background)", "width": 1},
        },
    }
    if labels:
        trace.update(text=d["name"].tolist(), textposition="top center", textfont={"color": PLOT_COLORS["text"], "size": 12})
    return {"data": [trace], "layout": layout}
