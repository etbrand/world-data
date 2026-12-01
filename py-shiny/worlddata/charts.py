"""Plotly charts in Shiny for Python: an output for the figures built in
worlddata_core.charts. The browser side is www/js/charts.js (a copy of
shared/js/charts.js), whose output binding resolves the figure's theme colors
and draws it with Plotly.js."""

from pathlib import Path
from typing import Optional

import plotly
from htmltools import HTMLDependency, Tag, TagList, tags
from shiny.module import resolve_id
from shiny.render.renderer import Jsonifiable, Renderer

_WWW = Path(__file__).resolve().parent.parent / "www"


def chart_dependencies() -> TagList:
    """Plotly.js (the copy bundled with the plotly package), then the app's
    chart script."""
    return TagList(
        HTMLDependency(
            "plotly",
            plotly.__version__,
            source={"subdir": str(Path(plotly.__file__).parent / "package_data")},
            script={"src": "plotly.min.js"},
        ),
        HTMLDependency(
            "worlddata-charts",
            "0.1.0",
            source={"subdir": str(_WWW / "js")},
            script={"src": "charts.js"},
        ),
    )


def output_chart(id: str, height: str = "360px") -> Tag:
    """Where a render_chart output draws: `height` until its figure arrives
    (the figure then sets its own height)."""
    return tags.div(chart_dependencies(), id=resolve_id(id), class_="worlddata-chart", style=f"height: {height};")


class render_chart(Renderer[Optional[dict]]):
    """Renders a figure from worlddata_core.charts (a dict with "data" and
    "layout"), or nothing (the space is kept) for None."""

    def auto_output_ui(self) -> Tag:
        return output_chart(self.output_id)

    async def transform(self, value: Optional[dict]) -> Jsonifiable:
        return value
