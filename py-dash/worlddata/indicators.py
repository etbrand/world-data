"""The indicator pages (Social, Economic): four chart tiles each, drawn with
Plotly from the figures built in worlddata_core (the port of
r-shiny/R/mod_social.R, mod_economic.R and indicator_page.R, the Countries
view)."""

import dash_carbonite as dc
from dash import Input, Output, callback, clientside_callback, dcc, html

from worlddata_core.content import CHARTS
from worlddata_core.countries import fetch_data
from worlddata_core.errors import ApiError
from worlddata_core.pages import page_chart

from .views import view

# Height of each chart before its data arrives (the ranked ones then grow to
# fit their rows), as in R
INITIAL_HEIGHTS = {
    "social": {"life": "400px", "internet": "400px", "fertility": "360px", "urban": "360px"},
    "economic": {"gdp": "400px", "inflation": "400px", "growth": "600px", "unemployment": "600px"},
}


def tile_title(text: str, icon: str) -> html.H3:
    """A tile's title with a leading icon (r-shiny/R/utils.R's tile_title())."""
    return html.H3([dc.Icon(icon=dc.icon(icon, size=20)), html.Span(text)], className="tile-title with-icon cds--type-heading-03")


def empty_state_tile(title: str, message: str, icon: str = "information") -> dc.Tile:
    """A message in place of a chart (r-shiny/R/utils.R's empty_state_tile())."""
    return dc.Tile([tile_title(title, icon), html.P(message, className="cds--type-body-01")], className="empty-state-tile")


def source_caption(text: str) -> html.P:
    """A chart caption: `text`, then the source."""
    return html.P(
        [f"{text} Source: ", html.A("World Bank", href="https://data.worldbank.org", target="_blank", rel="noopener noreferrer"), "."],
        className="chart-caption cds--type-helper-text-01",
    )


def _id(page: str, key: str, part: str) -> str:
    return f"{page}-{key}-{part}"


def chart_tile(page: str, key: str) -> dc.Tile:
    chart = CHARTS[page][key]
    return dc.Tile(
        [
            tile_title(chart["title"], chart["icon"]),
            html.P(chart["question"], className="indicator-chart__question cds--type-body-01"),
            html.Div(id=_id(page, key, "status")),
            # The figure as built in Python; the clientside callback below
            # resolves its theme colors and hands it to the chart
            dcc.Store(id=_id(page, key, "figure")),
            dcc.Graph(
                id=_id(page, key, "chart"),
                config={"displayModeBar": False, "responsive": True},
                style={"height": INITIAL_HEIGHTS[page][key]},
            ),
            html.Div(id=_id(page, key, "caption")),
        ],
        className="indicator-chart",
    )


def content(page: str) -> list:
    """A page's tiles, below its heading: two per row on large screens."""
    half = {"sm": 4, "md": 8, "lg": 8}
    return [dc.Grid([dc.Column(chart_tile(page, key), width=half) for key in CHARTS[page]], row_gap=7)]


def _register(page: str, key: str) -> None:
    @callback(
        Output(_id(page, key, "figure"), "data"),
        Output(_id(page, key, "caption"), "children"),
        Output(_id(page, key, "status"), "children"),
        Input("region", "value"),
        Input(f"{page}-view", "value"),
    )
    def update(region, switcher):
        try:
            result = page_chart(page, key, fetch_data(region), view=view(region, switcher))
        except ApiError as e:
            return None, None, empty_state_tile("No chart", e.message, icon="chart--line")
        if result["figure"] is None:
            return None, None, empty_state_tile("No chart", result["empty"], icon="chart--line")
        return result["figure"], source_caption(result["caption"]), None

    # In the browser: real colors for the current theme (shared/js/charts.js),
    # the chart's height for its rows, and tracking, to redraw it in the other
    # theme's colors if the system's setting changes. No figure: no chart.
    chart_id = _id(page, key, "chart")
    clientside_callback(
        f"""function (figure) {{
          if (!figure) return [{{ data: [], layout: {{}} }}, {{ display: 'none' }}];
          setTimeout(() => window.worlddataCharts.track(document.querySelector('#{chart_id} .js-plotly-plot'), figure), 0);
          return [window.worlddataCharts.resolveColors(figure), {{ height: figure.layout.height + 'px' }}];
        }}""",
        Output(chart_id, "figure"),
        Output(chart_id, "style"),
        Input(_id(page, key, "figure"), "data"),
    )


for _page in ("social", "economic"):
    for _key in CHARTS[_page]:
        _register(_page, _key)
