"""The indicator pages' switcher between comparing countries and comparing
the World Bank's regions, shown only while the region is World (the port of
r-shiny/R/indicator_page.R's indicator_page_heading() and indicator_view())."""

import dash_carbonite as dc
from dash import Input, Output, callback, html, no_update

from .content import VIEW, WORLD_REGION

PAGES = ("social", "economic", "compare")


def view_switcher(page: str) -> html.Div:
    """The switcher (`<page>-view`), in the page's heading."""
    return html.Div(
        dc.ContentSwitcher(
            id=f"{page}-view",
            options=[{"label": VIEW["countries"], "value": "countries"}, {"label": VIEW["regions"], "value": "regions"}],
            value="countries",
            size="sm",
        ),
        id=f"{page}-view-switcher",
        className="view-switcher",
    )


def view(region: str, switcher: str) -> str:
    """The view the charts show: "regions" only while the region is World and
    the switcher is on Regions."""
    return "regions" if region == WORLD_REGION and switcher == "regions" else "countries"


def _register(page: str) -> None:
    # Shown only for World; picking a single region resets it, so World starts
    # with countries again
    @callback(
        Output(f"{page}-view-switcher", "style"),
        Output(f"{page}-view", "value"),
        Input("region", "value"),
    )
    def update(region):
        if region == WORLD_REGION:
            return {}, no_update
        return {"display": "none"}, "countries"


for _page in PAGES:
    _register(_page)
