# Generated copy of py-common/worlddata_core/charts.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Plotly figures for the app's charts, shared by the Python versions (the R
version draws the same charts with ECharts, r-shiny/R/plots*.R). So far, the
lollipop chart.

Each chart function returns a figure as plain dicts ({"data", "layout"}),
not plotly.graph_objects: colors that follow the app's light or dark theme
are written as "var(--cds-...)" (a Carbon token) or
"light-dark(#light, #dark)", which Plotly's Python validation would reject.
The browser resolves them (shared/js/charts.js) before Plotly sees them, as
R's plot_theme_js() does for ECharts.
"""

import math
from typing import Any, Iterable, Optional

import pandas as pd

# Colors -------------------------------------------------------------------------


def light_dark(light: str, dark: str) -> str:
    """A color pair for Carbon colors with no theme token (e.g. its
    data-visualisation palettes). The pair is split at its comma when
    resolved, so neither may contain one: use hex, not rgba()."""
    if "," in light or "," in dark:
        raise ValueError("light_dark() colors can't contain commas; use hex instead of rgba().")
    return f"light-dark({light}, {dark})"


PLOT_COLORS = {
    # Carbon's data-visualisation blue: blue 60 on light, blue 50 on dark
    "bar": light_dark("#0f62fe", "#4589ff"),
    "text": "var(--cds-text-secondary)",
    "grid": "var(--cds-border-subtle-01)",
    "tooltip_bg": "var(--cds-layer-01)",
    "tooltip_text": "var(--cds-text-primary)",
}

# Muted grey for stems, connectors and background lines
SOCIAL_MUTED = "var(--cds-border-strong-01)"

# For a row that stands apart from the rest, e.g. the world among regions,
# and the Highest/Lowest headings: near-black on light, near-white on dark
HIGHLIGHT_COLOR = "var(--cds-text-primary)"

# The tile's background, for the break between the highest and lowest
TILE_BACKGROUND = "var(--cds-layer-01)"

# Carbon's typeface for chart text (DESIGN.md)
PLOT_FONT_FAMILY = "'IBM Plex Sans', system-ui, -apple-system, sans-serif"

# Rows of per-country charts ------------------------------------------------------

ROW_LAYOUT = {
    "row_height": 14,  # px per country
    "margin": 48,  # top + bottom space, including x-axis labels
    "min_height": 280,  # px, so charts with few rows aren't squashed
    "font_size": 12,  # label-01, like every chart label (DESIGN.md)
    # R truncates at 24 x 7px; IBM Plex at 12px averages ~6px, so 28 fit
    "max_label_chars": 28,
}


def rows_chart_height(n: int, extra: int = 0) -> int:
    """Height in px for a chart of `n` country rows, plus `extra`."""
    return max(n * ROW_LAYOUT["row_height"] + ROW_LAYOUT["margin"], ROW_LAYOUT["min_height"]) + extra


def truncate_label(name: str, max_chars: int = ROW_LAYOUT["max_label_chars"]) -> str:
    """A country name cut to fit the label column (the hover shows it all)."""
    return name if len(name) <= max_chars else name[: max_chars - 1].rstrip() + "…"


def nice_range(values: Iterable[float], step: float = 5) -> list[float]:
    """An axis range covering `values`, rounded out to multiples of `step`.
    Set explicitly: Plotly would otherwise stretch an axis with bars to 0."""
    values = [v for v in values if v is not None and not math.isnan(v)]
    if not values:
        return [0, step]
    lo, hi = math.floor(min(values) / step) * step, math.ceil(max(values) / step) * step
    return [lo, hi if hi > lo else lo + step]


def base_layout(height: int) -> dict[str, Any]:
    """Every chart's shared look: transparent background, IBM Plex Sans
    (labels 12px, tooltips 14px), no legend or mode bar clutter."""
    return {
        "height": height,
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"family": PLOT_FONT_FAMILY, "size": 12, "color": PLOT_COLORS["text"]},
        "showlegend": False,
        "hoverlabel": {
            "bgcolor": PLOT_COLORS["tooltip_bg"],
            "bordercolor": PLOT_COLORS["grid"],
            "font": {"family": PLOT_FONT_FAMILY, "size": 14, "color": PLOT_COLORS["tooltip_text"]},
        },
    }


def value_axis(title: Optional[str] = None, **overrides: Any) -> dict[str, Any]:
    axis = {
        # 12px like every chart label (Plotly's default title is larger)
        "title": {"text": title, "standoff": 8, "font": {"size": 12}},
        "gridcolor": PLOT_COLORS["grid"],
        "linecolor": PLOT_COLORS["grid"],
        "showline": True,
        "zeroline": False,
        "ticks": "",
        "fixedrange": True,
    }
    axis.update(overrides)
    return axis


# Highest and lowest ------------------------------------------------------------
#
# A long ranking can show only its highest and lowest few, on one scale, with a
# heading over each group and a torn-paper break between them.


def split_rows(data: pd.DataFrame, extremes: Optional[int] = None) -> pd.DataFrame:
    """The rows of a ranked chart, from the bottom up: every row of `data`
    (smallest first), or with more than twice `extremes` rows, the lowest
    few, a "Lowest" heading, two blank gap rows (for the break) and the
    highest few with a "Highest" heading on top. Keeps `data`'s columns
    (missing for headings and the gap, apart from name) and adds `heading`.
    The two gap rows' names differ (one space, two) as category names must
    be unique."""
    out = data.assign(heading=False).reset_index(drop=True)
    if extremes is None or len(out) <= 2 * extremes:
        return out

    def blank(name: str, heading: bool) -> pd.DataFrame:
        row = {c: None for c in out.columns}
        row.update(name=name, heading=heading)
        return pd.DataFrame([row])

    parts = [out.head(extremes), blank("Lowest", True), blank(" ", False), blank("  ", False), out.tail(extremes), blank("Highest", True)]
    return pd.concat(parts, ignore_index=True)


def split_gap(rows: pd.DataFrame) -> list[int]:
    """The gap rows of split_rows() output (0-based); none if all are shown."""
    return [i for i, (name, heading) in enumerate(zip(rows["name"], rows["heading"])) if not heading and not name.strip()]


def split_axis(rows: pd.DataFrame) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """A category axis for split_rows() output, from the bottom up, and the
    annotations that label its headings: semibold, in the primary text color,
    in the label column where a country name would be."""
    names = rows["name"].tolist()
    axis = {
        "type": "category",
        "categoryorder": "array",
        "categoryarray": names,
        "tickvals": names,
        # Headings are annotations instead, as tick labels can't be colored one
        # by one
        "ticktext": ["" if h else truncate_label(n) for n, h in zip(names, rows["heading"])],
        "ticks": "",
        "showgrid": False,
        "showline": True,
        "linecolor": PLOT_COLORS["grid"],
        "automargin": True,
        "fixedrange": True,
    }
    headings = [
        {
            "text": f"<b>{name}</b>",
            "x": 0,
            "xref": "paper",
            "xanchor": "right",
            "xshift": -6,
            "y": name,
            "yref": "y",
            "showarrow": False,
            "font": {"color": HIGHLIGHT_COLOR, "size": 12},
        }
        for name in rows.loc[rows["heading"], "name"]
    ]
    return axis, headings


def median_line(median: float, digits: int = 1) -> tuple[dict[str, Any], dict[str, Any]]:
    """A dashed vertical line at `median` across the plot, and its label
    above the plot (charts leave 32px above it for the label)."""
    line = {
        "type": "line",
        "xref": "x",
        "yref": "paper",
        "x0": median,
        "x1": median,
        "y0": 0,
        "y1": 1,
        "line": {"color": SOCIAL_MUTED, "dash": "dash", "width": 1},
        "layer": "above",
    }
    label = {
        "text": f"Median {median:.{digits}f}",
        "x": median,
        "xref": "x",
        "y": 1,
        "yref": "paper",
        "yanchor": "bottom",
        "showarrow": False,
        "font": {"color": PLOT_COLORS["text"], "size": 12},
    }
    return line, label


def tear_shapes(rows: pd.DataFrame, teeth: int = 80) -> list[dict[str, Any]]:
    """The torn-paper break across the plot, centred between the two gap
    rows: the tile's background between two zigzag edges, hiding the axis
    line, gridlines and the median line there. Positioned in rows (y) and
    fractions of the plot's width (x), so Plotly places it at any size. None
    if every row is shown."""
    gap = split_gap(rows)
    if not gap:
        return []
    y = (gap[0] + gap[-1]) / 2
    # Edges about 4px either side of the centre, wobbling by about 2.5px
    # (rows are 14px)
    offset, wobble = 4 / ROW_LAYOUT["row_height"], 2.5 / ROW_LAYOUT["row_height"]
    xs = [i / teeth for i in range(teeth + 1)]
    top = [(x, y + offset + (wobble if i % 2 else -wobble)) for i, x in enumerate(xs)]
    bottom = [(x, y - offset + (wobble if i % 2 else -wobble)) for i, x in enumerate(xs)]

    def path(points: list[tuple[float, float]], close: bool = False) -> str:
        out = "M " + " L ".join(f"{x:.4f},{y:.4f}" for x, y in points)
        return out + " Z" if close else out

    common = {"type": "path", "xref": "paper", "yref": "y", "layer": "above"}
    return [
        {**common, "path": path(top + bottom[::-1], close=True), "fillcolor": TILE_BACKGROUND, "line": {"width": 0}},
        {**common, "path": path(top), "line": {"color": SOCIAL_MUTED, "width": 1}},
        {**common, "path": path(bottom), "line": {"color": SOCIAL_MUTED, "width": 1}},
    ]


# Lollipop chart ------------------------------------------------------------------


def lollipop_chart(
    data: pd.DataFrame,
    label: str,
    digits: int = 1,
    highlight: Iterable[str] = (),
    extremes: Optional[int] = None,
    median: Optional[float] = None,
) -> dict[str, Any]:
    """One stem and dot per country at its latest value, ranked, largest at
    the top. `data` comes from ranked_latest(). Rows named in `highlight`
    get a different color. `extremes`: with more than twice this many rows,
    show only the highest and lowest `extremes`. `median`: a dashed line at
    this value (e.g. the median of all the rows, including those not shown).

    Returns a Plotly figure as dicts, sized for its rows."""
    rows = split_rows(data[["name", "year", "value"]], extremes)
    shown = rows[~rows["heading"] & rows["name"].str.strip().astype(bool)]
    highlight = set(highlight)
    values = shown["value"].astype(float).tolist()

    y_axis, headings = split_axis(rows)
    x_range = nice_range(values + ([median] if median is not None else []))
    layout = base_layout(rows_chart_height(len(rows)))
    layout.update(
        # Room above the plot for the median line's label
        margin={"l": 8, "r": 24, "t": 16 if median is None else 32, "b": 48},
        xaxis=value_axis(label, range=x_range),
        yaxis=y_axis,
        annotations=list(headings),
        shapes=[],
    )
    if median is not None:
        line, line_label = median_line(median, digits)
        layout["shapes"].append(line)
        layout["annotations"].append(line_label)
    # After the median line, so the break hides it
    layout["shapes"].extend(tear_shapes(rows))

    names = shown["name"].tolist()
    years = [int(y) for y in shown["year"]]
    # Stems: one line trace, from the left edge of the plot (the axis range
    # starts above 0) to each value, separated by gaps. Not thin bars:
    # Plotly snaps a bar's edges to whole pixels, so bars on rows that fall
    # between pixels came out 2 or 3px thick.
    stem_x: list = []
    stem_y: list = []
    for name, value in zip(names, values):
        stem_x += [x_range[0], value, None]
        stem_y += [name, name, None]
    data_traces = [
        {
            "type": "scatter",
            "mode": "lines",
            "x": stem_x,
            "y": stem_y,
            "line": {"color": SOCIAL_MUTED, "width": 2},
            "hoverinfo": "skip",
        },
        {
            "type": "scatter",
            "mode": "markers",
            "x": values,
            "y": names,
            "customdata": years,
            "marker": {"size": 9, "color": [HIGHLIGHT_COLOR if n in highlight else PLOT_COLORS["bar"] for n in names]},
            # Dots at the axis's ends aren't cut in half
            "cliponaxis": False,
            "hovertemplate": f"<b>%{{y}}</b><br>{label}: %{{x:.{digits}f}} (%{{customdata}})<extra></extra>",
        },
    ]
    return {"data": data_traces, "layout": layout}


def _legend_above(height: int, top: int, bottom: int, gap: int = 22) -> dict[str, Any]:
    """A horizontal legend at the top right, `gap` px above the plot (which
    leaves `top` px above it in a chart `height` px tall)."""
    plot_height = max(height - top - bottom, 1)
    return {
        "orientation": "h",
        "x": 1,
        "xanchor": "right",
        "y": 1 + gap / plot_height,
        "yanchor": "bottom",
        "font": {"color": PLOT_COLORS["text"], "size": 12},
        "bgcolor": "rgba(0,0,0,0)",
    }


def _axis_title_above(title: str) -> dict[str, Any]:
    """A value axis's title above its top end, as R's ECharts charts put it
    (nameLocation = "end"), as an annotation."""
    return {
        "text": title,
        "x": 0,
        "xref": "paper",
        "xanchor": "left",
        "xshift": -40,
        "y": 1,
        "yref": "paper",
        "yanchor": "bottom",
        "yshift": 6,
        "showarrow": False,
        "font": {"color": PLOT_COLORS["text"], "size": 12},
    }


# Dumbbell chart -------------------------------------------------------------------


def dumbbell_chart(
    data: pd.DataFrame,
    label: str,
    digits: int = 0,
    highlight: Iterable[str] = (),
    extremes: Optional[int] = None,
    median: Optional[float] = None,
) -> dict[str, Any]:
    """A grey dot for each country's early value and a blue dot for its
    latest, joined by a line. `data` comes from change_since(), sorted by the
    latest value. `highlight`, `extremes` and `median` as for
    lollipop_chart(); `median` is of the latest values."""
    # "Around 2000", or the year itself when every start value is from it
    start_years = {int(y) for y in data["start_year"]}
    start_name = str(next(iter(start_years))) if len(start_years) == 1 else "Around 2000"
    rows = split_rows(data[["name", "start_year", "start", "end_year", "end"]], extremes)
    shown = rows[~rows["heading"] & rows["name"].str.strip().astype(bool)]

    names = shown["name"].tolist()
    starts, ends = shown["start"].astype(float).tolist(), shown["end"].astype(float).tolist()
    custom = [[int(sy), s, int(ey), e] for sy, s, ey, e in zip(shown["start_year"], starts, shown["end_year"], ends)]
    hover = (
        f"<b>%{{y}}</b><br>{label}<br>%{{customdata[0]}}: %{{customdata[1]:.{digits}f}}"
        f"<br>%{{customdata[2]}}: %{{customdata[3]:.{digits}f}}<extra></extra>"
    )

    # Room above the plot for the legend, and below it for the median label
    top, bottom = (32 if median is None else 52), 48
    height = rows_chart_height(len(rows), extra=0 if median is None else 20)
    y_axis, headings = split_axis(rows)
    layout = base_layout(height)
    layout.update(
        showlegend=True,
        legend=_legend_above(height, top, bottom, gap=4 if median is None else 24),
        margin={"l": 8, "r": 24, "t": top, "b": bottom},
        xaxis=value_axis(label, range=[0, nice_range(starts + ends, step=10)[1]]),
        yaxis=y_axis,
        annotations=list(headings),
        shapes=[],
    )
    if median is not None:
        line, line_label = median_line(median, digits)
        layout["shapes"].append(line)
        layout["annotations"].append(line_label)
    layout["shapes"].extend(tear_shapes(rows))

    # Connectors: one trace, each country's segment separated by a gap
    xs: list = []
    ys: list = []
    for name, s, e in zip(names, starts, ends):
        xs += [s, e, None]
        ys += [name, name, None]
    data_traces = [
        {"type": "scatter", "mode": "lines", "x": xs, "y": ys, "line": {"color": SOCIAL_MUTED, "width": 2}, "hoverinfo": "skip", "showlegend": False},
        {
            "type": "scatter",
            "mode": "markers",
            "name": start_name,
            "x": starts,
            "y": names,
            "customdata": custom,
            "marker": {"size": 8, "color": light_dark("#8d8d8d", "#a8a8a8")},
            "cliponaxis": False,
            "hovertemplate": hover,
        },
    ]
    # The latest values; those of rows named in `highlight` in a trace of
    # their own, in another color (in one trace with mixed colors, the
    # legend could show either), toggled with the rest from the legend
    highlight = set(highlight)
    for is_highlighted in (False, True):
        keep = [(n in highlight) == is_highlighted for n in names]
        if not any(keep):
            continue
        data_traces.append(
            {
                "type": "scatter",
                "mode": "markers",
                "name": "Latest",
                "legendgroup": "latest",
                "showlegend": not is_highlighted,
                "x": [v for v, k in zip(ends, keep) if k],
                "y": [v for v, k in zip(names, keep) if k],
                "customdata": [v for v, k in zip(custom, keep) if k],
                "marker": {"size": 9, "color": HIGHLIGHT_COLOR if is_highlighted else PLOT_COLORS["bar"]},
                "cliponaxis": False,
                "hovertemplate": hover,
            }
        )
    return {"data": data_traces, "layout": layout}


# Histogram ------------------------------------------------------------------------

# Height of a chart that doesn't grow with its rows
FIXED_CHART_HEIGHT = 360


def _wrap(text: str, width: int = 40) -> str:
    """`text` with <br>s so a tooltip stays narrow."""
    lines: list[str] = []
    line = ""
    for word in text.split(" "):
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}" if line else word
    return "<br>".join(lines + [line])


def histogram_chart(bins: pd.DataFrame, label: str) -> dict[str, Any]:
    """Number of countries in each bin of the latest values. `bins` comes
    from binned_latest(); the tooltip lists the countries in a bin (the first
    10)."""
    tips = []
    for count, countries in zip(bins["count"], bins["countries"]):
        names = [n for n in countries.split(", ") if n]
        shown = ", ".join(names[:10]) + (f" and {len(names) - 10} more" if len(names) > 10 else "")
        noun = "country" if count == 1 else "countries"
        tips.append(f"{count} {noun}" + (f"<br>{_wrap(shown)}" if shown else ""))

    labels = bins["label"].tolist()
    # Level labels; with many bins, every other one, so they don't collide
    every = 2 if len(labels) > 8 else 1
    layout = base_layout(FIXED_CHART_HEIGHT)
    layout.update(
        margin={"l": 48, "r": 16, "t": 16, "b": 48},
        bargap=0.08,
        xaxis={
            "type": "category",
            "tickangle": 0,
            "tickvals": labels[::every],
            "showgrid": False,
            "automargin": True,
            "title": {"text": label, "standoff": 8, "font": {"size": 12}},
            "linecolor": PLOT_COLORS["grid"],
            "showline": True,
            "ticks": "",
            "fixedrange": True,
        },
        yaxis=value_axis("Countries", rangemode="tozero", tickformat="d", showline=False),
    )
    return {
        "data": [
            {
                "type": "bar",
                "x": bins["label"].tolist(),
                "y": [int(c) for c in bins["count"]],
                "customdata": tips,
                "marker": {"color": PLOT_COLORS["bar"]},
                "hovertemplate": "<b>%{x}</b><br>%{customdata}<extra></extra>",
            }
        ],
        "layout": layout,
    }


# Trend lines ----------------------------------------------------------------------


# Opacity of the colored lines (e.g. the regions), under the full-strength
# reference line (the world), as in R
COLORED_LINE_OPACITY = 0.5


def trend_chart(
    trends: dict, label: str, digits: int = 1, reference: str = "Regional median", colors: Optional[list[str]] = None
) -> dict[str, Any]:
    """A faint line per country and the regional median in blue. `trends`
    comes from yearly_trends(). Hover a line to see which country it is.

    With `colors` (one per line, e.g. for the seven regions from
    regions.region_trends()), each line gets its own color and a legend entry
    below the chart, faded (COLORED_LINE_OPACITY) so the reference line,
    named `reference`, stands out over them in HIGHLIGHT_COLOR. (R's chart
    also brings a hovered line back; Plotly can't restyle on hover.)"""
    series, median = trends["series"], trends["median"]
    colored = colors is not None
    hover = f"<b>%{{fullData.name}}</b><br>%{{x}}: %{{y:.{digits}f}}<extra></extra>"
    data_traces = []
    for i, (name, d) in enumerate(series.groupby("name", sort=False)):
        line = {"color": colors[i % len(colors)], "width": 1.5} if colored else {"color": SOCIAL_MUTED, "width": 1}
        data_traces.append(
            {
                "type": "scatter",
                "mode": "lines",
                "name": name,
                "x": d["year"].tolist(),
                "y": d["value"].astype(float).tolist(),
                "line": line,
                "opacity": COLORED_LINE_OPACITY if colored else 0.5,
                "showlegend": colored,
                "hovertemplate": hover,
            }
        )
    data_traces.append(
        {
            "type": "scatter",
            "mode": "lines",
            "name": reference,
            "x": median["year"].tolist(),
            "y": median["value"].astype(float).tolist(),
            "line": {"color": HIGHLIGHT_COLOR if colored else PLOT_COLORS["bar"], "width": 3},
            "hovertemplate": hover,
        }
    )

    years = pd.concat([series["year"], median["year"]])
    # A legend entry per line goes below the chart, where it can wrap
    height, top, bottom = FIXED_CHART_HEIGHT + (56 if colored else 0), 32, 88 if colored else 32
    legend = (
        {"orientation": "h", "x": 0, "xanchor": "left", "y": -0.12, "yanchor": "top", "font": {"color": PLOT_COLORS["text"], "size": 12}}
        if colored
        else _legend_above(height, top, bottom, gap=4)
    )
    layout = base_layout(height)
    layout.update(
        showlegend=True,
        legend=legend,
        hovermode="closest",
        margin={"l": 48, "r": 24, "t": top, "b": bottom},
        xaxis=value_axis(None, range=[int(years.min()), int(years.max())], tickformat="d"),
        yaxis=value_axis(None, showline=False),
        annotations=[_axis_title_above(label)],
    )
    return {"data": data_traces, "layout": layout}


# Band chart -----------------------------------------------------------------------


def spread_band_chart(spread: pd.DataFrame, label: str, digits: int = 1) -> dict[str, Any]:
    """The median each year, with a band from the 25th to the 75th
    percentile. `spread` is yearly_spread()["spread"]. Hovering a year shows
    its figures (in %, like R's: the charts using it are percentages)."""
    years = [int(y) for y in spread["year"]]
    # Hex with transparency (light_dark() pairs can't contain commas): blue 60
    # at 18% on light, blue 50 at 25% on dark
    band_color = light_dark("#0f62fe2e", "#4589ff40")
    custom = [[float(lo), float(hi), int(n)] for lo, hi, n in zip(spread["low"], spread["high"], spread["n"])]
    pct = ":." + str(digits) + "f}%"

    height, top, bottom = FIXED_CHART_HEIGHT, 32, 32
    layout = base_layout(height)
    layout.update(
        showlegend=True,
        legend=_legend_above(height, top, bottom, gap=4),
        hovermode="x",
        margin={"l": 48, "r": 24, "t": top, "b": bottom},
        xaxis={
            "type": "linear",
            "range": [years[0], years[-1]] if years else None,
            "tickformat": "d",
            "showgrid": False,
            "zeroline": False,
            "linecolor": PLOT_COLORS["grid"],
            "showline": True,
            "ticks": "",
            "fixedrange": True,
            # A vertical line at the hovered year
            "showspikes": True,
            "spikemode": "across",
            "spikesnap": "cursor",
            "spikecolor": SOCIAL_MUTED,
            "spikedash": "solid",
            "spikethickness": 1,
        },
        yaxis=value_axis(None, showline=False),
        annotations=[_axis_title_above(label)],
    )
    median_hover = (
        "<b>%{x}</b><br>Median: %{y" + pct
        + "<br>Middle half of countries: %{customdata[0]" + pct + " to %{customdata[1]" + pct
        + "<br>%{customdata[2]} countries<extra></extra>"
    )
    return {
        "data": [
            # The band: the 25th percentile, then the 75th filled down to it
            {
                "type": "scatter",
                "mode": "lines",
                "x": years,
                "y": spread["low"].astype(float).tolist(),
                "line": {"width": 0},
                "hoverinfo": "skip",
                "showlegend": False,
            },
            {
                "type": "scatter",
                "mode": "lines",
                "name": "Middle half of countries",
                "x": years,
                "y": spread["high"].astype(float).tolist(),
                "fill": "tonexty",
                "fillcolor": band_color,
                "line": {"width": 0},
                "hoverinfo": "skip",
            },
            {
                "type": "scatter",
                "mode": "lines",
                "name": "Median",
                "x": years,
                "y": spread["median"].astype(float).tolist(),
                "customdata": custom,
                "line": {"color": PLOT_COLORS["bar"], "width": 2.5},
                "hovertemplate": median_hover,
            },
        ],
        "layout": layout,
    }
