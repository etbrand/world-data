"""The At a glance page: four headline callouts, then tabs with the country
table (its columns chosen in a multiselect; each row expands to the
country's Wikipedia summary, and clicking a name opens its profile) and the
languages word cloud. The port of r-shiny/R/mod_glance.R and the table parts
of r-shiny/R/server.R, ui.R, table_details.R and country_profile.R.

Cells hold values (numbers stay numbers, so they sort as numbers), formatted
by their column's `format` (dash_table's Format, which also shows missing
values as a dash), or components (the flags)."""

from typing import Any, Optional

import dash_carbonite as dc
from dash import Input, Output, State, callback, html, no_update
from dash.dash_table.Format import Format, Group, Scheme

from worlddata_core.content import WORLD_REGION
from worlddata_core.countries import fetch_data
from worlddata_core.errors import ApiError
from worlddata_core.glance import (
    COLUMN_LABELS,
    GLANCE,
    MISSING_LABEL,
    PROFILE,
    WIKIPEDIA,
    country_facts,
    glance_callouts,
    language_cloud_words,
    table_column_names,
    table_title,
    wikipedia_message,
)
from worlddata_core.wikipedia import fetch_wikipedia_summaries, wikipedia_title
from worlddata_core.worldbank import fetch_wb_indicator

TABS = GLANCE["tabs"]
# Whole numbers, with thousands separators; other columns as they are. Both
# show missing values as a dash.
WHOLE_NUMBERS = {"population", "area"}
NUMBER_FORMAT = Format(group=Group.yes, precision=0, scheme=Scheme.fixed, nully=MISSING_LABEL)
PLAIN_FORMAT = Format(nully=MISSING_LABEL)


def tab_label(text: str, icon: str) -> html.Span:
    return html.Span([dc.Icon(icon=dc.icon(icon)), html.Span(text)], className="with-icon")


# Callouts ------------------------------------------------------------------------


def callout_tile(callout: dict) -> dc.Tile:
    """One callout: label, big number (with a smaller unit), note and year."""
    value = [html.Span(callout["value"], className="cds--type-heading-06")]
    if callout.get("unit"):
        value.append(html.Span(callout["unit"], className="callout-tile__unit cds--type-body-02"))
    children = [html.P(callout["label"], className="callout-tile__label cds--type-label-01"), html.P(value, className="callout-tile__value")]
    if callout.get("note"):
        children.append(html.P(callout["note"], className="callout-tile__note cds--type-helper-text-01"))
    if callout.get("year"):
        children.append(html.P(callout["year"], className="callout-tile__year cds--type-helper-text-01"))
    return dc.Tile(children, className="callout-tile")


def latest(key: str) -> Any:
    try:
        return fetch_wb_indicator(key)
    except ApiError as e:
        return e


@callback(Output("glance-callouts", "children"), Input("region", "value"))
def update_callouts(region):
    try:
        countries, all_countries = fetch_data(region), fetch_data(WORLD_REGION)
    except ApiError:
        return None
    callouts = glance_callouts(region, countries, all_countries, latest("gdp"), latest("life_expectancy"), latest("population"))
    # A row of four on wide screens, two by two on tablets, stacked on phones;
    # the same gap between rows as between columns (DESIGN.md)
    return dc.Grid([dc.Column(callout_tile(c), width={"sm": 4, "md": 4, "lg": 4}) for c in callouts], row_gap=7)


# Wikipedia summaries and the profile ----------------------------------------------


def wikipedia_details(summary: Optional[dict], name: str) -> html.Div:
    """A country's Wikipedia summary (a row of fetch_wikipedia_summaries(),
    as a dict, or None if Wikipedia couldn't be reached)."""
    message = wikipedia_message(summary, name)
    if message:
        return html.Div(message, className="wiki-details wiki-details--empty cds--type-body-01")
    link = html.A(
        [html.Span(WIKIPEDIA["read_more"]), dc.Icon(icon=dc.icon("launch"), title=WIKIPEDIA["new_tab"])],
        className="with-icon",
        href=summary["url"],
        target="_blank",
        rel="noopener noreferrer",
    )
    return html.Div(
        html.Div(
            [
                html.P(summary["extract"], className="cds--type-body-01"),
                html.P([link, html.Span(WIKIPEDIA["credit"])], className="wiki-details__source with-icon cds--type-helper-text-01"),
            ],
            className="wiki-details__text",
        ),
        className="wiki-details",
    )


def country_summary(country: dict) -> Optional[dict]:
    try:
        return fetch_wikipedia_summaries([wikipedia_title(country.get("wikipedia"))]).iloc[0].to_dict()
    except ApiError:
        return None


def profile_content(country: dict) -> html.Div:
    """A country's profile: flag, key facts and Wikipedia summary."""
    children = []
    if country.get("flag"):
        children.append(html.Img(className="country-profile__flag", src=country["flag"], alt=f"Flag of {country['name']}"))
    children += [
        dc.StructuredList(data=country_facts(country), columns={"fact": PROFILE["facts_heading"], "value": ""}, condensed=True),
        html.H3(PROFILE["overview"], className="country-profile__heading cds--type-heading-02"),
        wikipedia_details(country_summary(country), country["name"]),
    ]
    return html.Div(children, className="country-profile")


# The table -----------------------------------------------------------------------


def table_data(countries) -> list[dict]:
    """The table's rows: every column, keyed by ISO3 code; numbers as numbers
    (sorting numerically), flags as images."""
    rows = []
    for record in countries.to_dict("records"):
        row = {}
        for key, value in record.items():
            if value is None or (isinstance(value, float) and value != value):
                row[key] = None
            elif key == "flag":
                # (Dash's Img has no `loading`, so flags can't load lazily)
                row[key] = html.Img(className="table-flag", src=value, alt="Flag", height=16)
            else:
                row[key] = value
        rows.append(row)
    return rows


def table_column(column: str) -> dict:
    """A column of the table: the name has a button opening the profile."""
    spec: dict = {"id": column, "name": COLUMN_LABELS[column]}
    if column == "flag":
        return {**spec, "sortable": False}
    spec["format"] = NUMBER_FORMAT if column in WHOLE_NUMBERS else PLAIN_FORMAT
    if column == "name":
        spec.update(action=True, action_icon=dc.icon("launch"), action_label=PROFILE["open"])
    return spec


@callback(
    Output("table", "data"),
    Output("table", "columns"),
    Output("table", "title"),
    Output("table", "description"),
    Output("table", "row_details"),
    Output("table", "expanded_rows"),
    Input("region", "value"),
    Input("columns", "value"),
)
def update_table(region, selected):
    try:
        countries = fetch_data(region)
    except ApiError as e:
        return [], [], table_title(region), e.message, {}, []
    columns = table_column_names(selected or [])
    # Every row can expand: its details load when it's first opened (below)
    details = {iso3: html.Div("Loading…", className="wiki-details wiki-details--empty cds--type-body-01") for iso3 in countries["iso3"]}
    return (
        table_data(countries),
        [table_column(c) for c in columns],
        table_title(region),
        f"{len(countries)} countries and territories · Open a country's profile with the button next to its name · Sources: World Bank, Wikidata",
        details,
        [],
    )


@callback(
    Output("table", "row_details", allow_duplicate=True),
    Input("table", "expanded_rows"),
    State("table", "row_details"),
    State("region", "value"),
    prevent_initial_call=True,
)
def load_details(expanded, details, region):
    """Fill in the Wikipedia summaries of rows opened for the first time."""
    if not expanded:
        return no_update
    countries = fetch_data(region).set_index("iso3", drop=False)
    new = [k for k in expanded if k in countries.index and _is_placeholder(details.get(k))]
    if not new:
        return no_update
    for iso3 in new:
        country = countries.loc[iso3].to_dict()
        details[iso3] = wikipedia_details(country_summary(country), country["name"])
    return details


def _is_placeholder(content: Any) -> bool:
    # Details come back from the browser as JSON
    return isinstance(content, dict) and content.get("props", {}).get("children") == "Loading…"


@callback(
    Output("profile", "open"),
    Output("profile", "title"),
    Output("profile", "children"),
    Input("table", "n_cell_clicks"),
    State("table", "cell_clicked"),
    State("region", "value"),
    prevent_initial_call=True,
)
def open_profile(_, clicked, region):
    if not clicked or clicked.get("column") != "name":
        return no_update, no_update, no_update
    countries = fetch_data(region).set_index("iso3", drop=False)
    if clicked.get("row") not in countries.index:
        return no_update, no_update, no_update
    country = countries.loc[clicked["row"]].to_dict()
    return True, country["name"], profile_content(country)


# Languages -----------------------------------------------------------------------


@callback(Output("languages-cloud", "children"), Input("region", "value"))
def update_cloud(region):
    try:
        countries = fetch_data(region)
    except ApiError:
        return None
    return [
        html.Span(
            w["language"],
            title=f"{w['language']}: {w['countries']} {'country' if w['countries'] == 1 else 'countries'}",
            # Sizes come from the data, so they can't be type tokens
            style={"fontSize": f"{w['size']}px", "color": w["color"]},
        )
        for w in language_cloud_words(countries)
    ]


# Layout --------------------------------------------------------------------------


def content() -> list:
    """The page's content, below its heading."""
    country_list = html.Div(
        [
            # tab-content: space below the tabs (DESIGN.md). The name is always
            # the first column, so it isn't a choice.
            html.Div(
                dc.MultiSelect(id="columns", label=GLANCE["column_picker"]["label"], options=GLANCE["column_picker"]["choices"], value=GLANCE["column_picker"]["selected"]),
                className="tab-content country-list-columns",
            ),
            dc.DataTable(
                id="table",
                row_key="iso3",
                size="sm",
                sortable=True,
                search=True,
                search_placeholder=GLANCE["search_placeholder"],
                page_size=10,
                page_sizes=[10, 25, 50, 100],
            ),
        ]
    )
    languages = html.Div(html.Div(id="languages-cloud", className="language-cloud"), className="tab-content")
    return [
        html.Div(id="glance-callouts", className="glance-callouts"),
        dc.Grid(
            dc.Column(
                dc.Tabs(
                    [country_list, languages],
                    id="countries-tabs",
                    tabs=[
                        {"label": tab_label(TABS["country_list"]["label"], TABS["country_list"]["icon"]), "value": "country_list"},
                        {"label": tab_label(TABS["languages"]["label"], TABS["languages"]["icon"]), "value": "languages"},
                    ],
                ),
                width=16,
            )
        ),
        dc.Modal(
            id="profile",
            label=PROFILE["label"],
            size="md",
            footer=dc.Button(PROFILE["close"], close_modal=True, kind="primary"),
        ),
    ]
