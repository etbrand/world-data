# Generated copy of py-common/worlddata_core/charts_economic.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Plotly figures for the Economic indicators page (the port of
r-shiny/R/plots_economic.R): the GDP treemap, the growth heatmap and the
ranked unemployment bars. The inflation chart is charts.spread_band_chart().
Same conventions as charts.py: plain dicts, theme colors resolved in the
browser."""

import math
from typing import Any, Iterable, Optional

import pandas as pd

from .charts import (
    HIGHLIGHT_COLOR,
    PLOT_COLORS,
    _legend_above,
    base_layout,
    light_dark,
    median_line,
    nice_range,
    rows_chart_height,
    split_axis,
    split_rows,
    tear_shapes,
    value_axis,
)
from .economic import growth_ranking


def money(x: float) -> str:
    """US$ amounts for tooltips: "$1.23 trillion", "$456.7 million"."""
    for size, unit in ((1e12, " trillion"), (1e9, " billion"), (1e6, " million")):
        if abs(x) >= size:
            v = x / size
            return f"${v:,.{2 if v < 10 else 1}f}".rstrip("0").rstrip(".") + unit
    return f"${x:,.0f}"


def share_text(share: float) -> str:
    """0.2873 -> "28.7%" (up to one decimal, as R's toLocaleString)."""
    return f"{share * 100:.1f}".rstrip("0").rstrip(".") + "%"


# Treemap -------------------------------------------------------------------------

# Carbon blues, darkest for the smallest economies
TREEMAP_BLUES = ["#001d6c", "#002d9c", "#0043ce", "#0f62fe", "#4589ff"]


def treemap_colors(values: Iterable[float]) -> list[str]:
    """Each country's color by its GDP on a log scale (GDPs span six orders of
    magnitude, so a linear scale would make all but a few the same color)."""
    logs = [math.log10(v) for v in values]
    if not logs:
        return []
    lo, hi = min(logs), max(logs)
    span = hi - lo
    n = len(TREEMAP_BLUES) - 1
    return [TREEMAP_BLUES[int(round((x - lo) / span * n)) if span > 0 else n] for x in logs]


def gdp_treemap(data: pd.DataFrame, share_of: str = "the region") -> dict[str, Any]:
    """A rectangle per country, sized by its GDP, largest first. `data` comes
    from gdp_shares(); `share_of` names what the shares are of, for the
    tooltip. Economies under 1% of the total aren't labelled (hover shows
    them)."""
    names = data["name"].tolist()
    shares = data["share"].astype(float).tolist()
    labels = [f"{n}<br>{share_text(s)}" if s >= 0.01 else "" for n, s in zip(names, shares)]
    hover = [f"<b>{n}</b><br>{money(v)} ({int(y)})<br>{share_text(s)} of {share_of}" for n, v, y, s in zip(names, data["value"], data["year"], shares)]

    layout = base_layout(400)
    # Labels that don't fit their rectangle at 12px are hidden rather than
    # shrunk to an unreadable size
    layout.update(margin={"l": 0, "r": 0, "t": 0, "b": 0}, uniformtext={"minsize": 12, "mode": "hide"})
    return {
        "data": [
            {
                "type": "treemap",
                "labels": names,
                "parents": [""] * len(names),
                "values": data["value"].astype(float).tolist(),
                "text": labels,
                "texttemplate": "%{text}",
                "customdata": hover,
                "hovertemplate": "%{customdata}<extra></extra>",
                "marker": {
                    "colors": treemap_colors(data["value"]),
                    # Gaps between rectangles in the tile's background color
                    "line": {"color": "var(--cds-layer-01)", "width": 1},
                },
                "textfont": {"color": "#f4f4f4", "size": 12},
                "textposition": "middle center",
                "sort": True,
                "tiling": {"squarifyratio": 1.2, "pad": 0},
                "pathbar": {"visible": False},
            }
        ],
        "layout": layout,
    }


# Heatmap -------------------------------------------------------------------------

# Ranges of yearly growth (%) and their colors: reds for contraction, blues for
# growth, strongest at the extremes (r-shiny/R/plots_economic.R)
GROWTH_PIECES = [
    {"lt": -3, "color": light_dark("#a2191f", "#fa4d56"), "label": "Below −3%"},
    {"gte": -3, "lt": 0, "color": light_dark("#ff8389", "#a2191f"), "label": "−3% to 0%"},
    {"gte": 0, "lt": 3, "color": light_dark("#a6c8ff", "#002d9c"), "label": "0% to 3%"},
    {"gte": 3, "lt": 6, "color": light_dark("#4589ff", "#0f62fe"), "label": "3% to 6%"},
    {"gte": 6, "color": light_dark("#0043ce", "#78a9ff"), "label": "6% or more"},
]

# Room above the plot for the pieces' legend
LEGEND_HEIGHT = 32


def growth_piece(value: float) -> int:
    """The index of the GROWTH_PIECES range `value` falls in."""
    for i, piece in enumerate(GROWTH_PIECES):
        if ("gte" not in piece or value >= piece["gte"]) and ("lt" not in piece or value < piece["lt"]):
            return i
    return len(GROWTH_PIECES) - 1


def _pct(x: float) -> str:
    return f"{'+' if x > 0 else ''}{x:,.1f}%"


def growth_heatmap(
    grid: pd.DataFrame, label: str, extremes: Optional[int] = None, highlight: Optional[str] = None
) -> dict[str, Any]:
    """A cell per country and year, colored by its range of growth. `grid`
    comes from yearly_grid(); countries are rows, ranked by their compounded
    average yearly growth (growth_ranking()), fastest at the top.
    `extremes`: show only the fastest and slowest few. `highlight`: a row
    (e.g. the world) to draw a border around."""
    ranking = growth_ranking(grid)
    rows = split_rows(ranking, extremes)
    names = rows["name"].tolist()
    years = list(range(int(grid["year"].min()), int(grid["year"].max()) + 1)) if len(grid) else []
    values = {(n, int(y)): float(v) for n, y, v in zip(grid["name"], grid["year"], grid["value"])}
    by_name = {r["name"]: r for r in rows.to_dict("records") if r.get("annual") is not None and not pd.isna(r.get("annual"))}

    # The pieces' index per cell (the colors are steps of one colorscale), and
    # the hover text; None for missing years, headings and the gap
    z, hover = [], []
    for name in names:
        r = by_name.get(name)
        z_row, hover_row = [], []
        for y in years:
            v = values.get((name, y)) if r else None
            if v is None:
                z_row.append(None)
                hover_row.append(None)
                continue
            span = str(r["first"]) if r["first"] == r["last"] else f"{r['first']}–{r['last']}"
            z_row.append(growth_piece(v))
            hover_row.append(
                f"<b>{name}</b><br>{label}<br>{y}: {_pct(v)}<br>{span}: {_pct(r['annual'])} a year, {_pct(r['total'])} in total"
            )
        z.append(z_row)
        hover.append(hover_row)

    n = len(GROWTH_PIECES)
    colorscale = []
    for i, piece in enumerate(GROWTH_PIECES):
        colorscale += [[i / n, piece["color"]], [(i + 1) / n, piece["color"]]]

    height = rows_chart_height(len(names), extra=LEGEND_HEIGHT)
    top, bottom = LEGEND_HEIGHT + 8, 40
    y_axis, headings = split_axis(rows)
    layout = base_layout(height)
    layout.update(
        showlegend=True,
        # Above the plot, wrapping to its width (the country labels take a
        # third of the chart's), with a narrow symbol column
        legend={**_legend_above(height, top, bottom, gap=8), "itemwidth": 30},
        margin={"l": 8, "r": 16, "t": top, "b": bottom},
        xaxis={
            "type": "linear",
            "tickformat": "d",
            "tick0": years[0] if years else 0,
            "dtick": 3,
            "showgrid": False,
            "zeroline": False,
            "ticks": "",
            "fixedrange": True,
        },
        yaxis=y_axis,
        annotations=list(headings),
        shapes=tear_shapes(rows),
    )
    if highlight in names and years:
        # Positioned in cells: years on x, the row's index on the category y
        # axis, half a cell beyond each edge
        row = names.index(highlight)
        layout["shapes"].append(
            {
                "type": "rect",
                "xref": "x",
                "yref": "y",
                "x0": years[0] - 0.5,
                "x1": years[-1] + 0.5,
                "y0": row - 0.5,
                "y1": row + 0.5,
                "line": {"color": HIGHLIGHT_COLOR, "width": 2},
                "fillcolor": "rgba(0, 0, 0, 0)",
                "layer": "above",
            }
        )
    data_traces: list[dict[str, Any]] = [
        {
            "type": "heatmap",
            "x": years,
            "y": names,
            "z": z,
            "zmin": -0.5,
            "zmax": n - 0.5,
            "colorscale": colorscale,
            "showscale": False,
            "xgap": 1,
            "ygap": 1,
            "customdata": hover,
            "hovertemplate": "%{customdata}<extra></extra>",
            "hoverongaps": False,
        }
    ]
    # The legend: a square marker per range (a heatmap has none of its own)
    for piece in GROWTH_PIECES:
        data_traces.append(
            {
                "type": "scatter",
                "mode": "markers",
                "x": [None],
                "y": [None],
                "name": piece["label"],
                "marker": {"symbol": "square", "size": 10, "color": piece["color"]},
                "hoverinfo": "skip",
            }
        )
    return {"data": data_traces, "layout": layout}


# Ranked bars ---------------------------------------------------------------------


def ranked_bar_chart(
    data: pd.DataFrame,
    label: str,
    digits: int = 1,
    highlight: Iterable[str] = (),
    extremes: Optional[int] = None,
    median: Optional[float] = None,
) -> dict[str, Any]:
    """A bar per country at its latest value, largest at the top. `data`
    comes from ranked_latest(). Rows named in `highlight` get a different
    color. `extremes` and `median` as for charts.lollipop_chart()."""
    rows = split_rows(data[["name", "year", "value"]], extremes)
    shown = rows[~rows["heading"] & rows["name"].str.strip().astype(bool)]
    highlight = set(highlight)
    values = shown["value"].astype(float).tolist()
    names = shown["name"].tolist()

    y_axis, headings = split_axis(rows)
    layout = base_layout(rows_chart_height(len(rows)))
    layout.update(
        # Room above the plot for the median line's label
        margin={"l": 8, "r": 24, "t": 16 if median is None else 32, "b": 48},
        xaxis=value_axis(label, range=[0, nice_range(values + ([median] if median is not None else []))[1]]),
        yaxis=y_axis,
        bargap=0.3,
        annotations=list(headings),
        shapes=[],
    )
    if median is not None:
        line, line_label = median_line(median, digits)
        layout["shapes"].append(line)
        layout["annotations"].append(line_label)
    layout["shapes"].extend(tear_shapes(rows))
    return {
        "data": [
            {
                "type": "bar",
                "orientation": "h",
                "x": values,
                "y": names,
                "customdata": [int(y) for y in shown["year"]],
                "marker": {"color": [HIGHLIGHT_COLOR if n in highlight else PLOT_COLORS["bar"] for n in names]},
                "hovertemplate": f"<b>%{{y}}</b><br>{label}: %{{x:.{digits}f}} (%{{customdata}})<extra></extra>",
            }
        ],
        "layout": layout,
    }

