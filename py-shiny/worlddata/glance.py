"""The At a glance page: four headline callouts, then tabs with the country
table (its columns chosen in a multiselect; each row expands to the
country's Wikipedia summary, and the button by a name opens its profile)
and the languages word cloud. The port of r-shiny/R/mod_glance.R and the
table parts of r-shiny/R/server.R, ui.R, table_details.R and
country_profile.R."""

from typing import Any, Callable, Optional

import pandas as pd
import shiny_carbonite as sc
from htmltools import Tag, TagList, tags
from shiny import module, reactive, render, ui

from worlddata_core.countries import fetch_data
from worlddata_core.content import WORLD_REGION
from worlddata_core.errors import ApiError
from worlddata_core.glance import (
    COLUMN_LABELS,
    GLANCE,
    MISSING_LABEL,
    PROFILE,
    WIKIPEDIA,
    country_facts,
    format_missing,
    format_number,
    glance_callouts,
    language_cloud_words,
    table_column_names,
    table_title,
    wikipedia_message,
)
from worlddata_core.wikipedia import fetch_wikipedia_summaries, wikipedia_title
from worlddata_core.worldbank import fetch_wb_indicator

PICKER = GLANCE["column_picker"]
TABS = GLANCE["tabs"]

# Columns that can't be sorted (an image has nothing to sort by)
UNSORTABLE = {"flag"}


def tab_label(text: str, icon: str) -> Tag:
    return tags.span(sc.carbon_icon(icon), tags.span(text), class_="with-icon")


# Callouts ------------------------------------------------------------------------


def callout_tile(callout: dict) -> Tag:
    """One callout: label, big number (with a smaller unit), note and year."""
    return sc.carbon_tile(
        tags.p(callout["label"], class_="callout-tile__label cds--type-label-01"),
        tags.p(
            tags.span(callout["value"], class_="cds--type-heading-06"),
            tags.span(callout["unit"], class_="callout-tile__unit cds--type-body-02") if callout.get("unit") else None,
            class_="callout-tile__value",
        ),
        tags.p(callout["note"], class_="callout-tile__note cds--type-helper-text-01") if callout.get("note") else None,
        tags.p(callout["year"], class_="callout-tile__year cds--type-helper-text-01") if callout.get("year") else None,
        class_="callout-tile",
    )


# The table -----------------------------------------------------------------------


def format_flag(url: Any) -> Any:
    """A flag image URL as a small image, loaded as its row comes into view."""
    if not url:
        return MISSING_LABEL
    return tags.img(class_="table-flag", src=url, alt="Flag", height="16", loading="lazy")


FORMATTERS: dict[str, Callable[[Any], Any]] = {"population": format_number, "area": format_number, "flag": format_flag}


def table_columns(columns: list[str]) -> dict:
    return {
        col: sc.carbon_table_column(
            COLUMN_LABELS[col],
            sortable=False if col in UNSORTABLE else None,
            formatter=FORMATTERS.get(col, format_missing),
            # An icon button after each name opens the country's profile
            action_icon="launch" if col == "name" else None,
            action_label=PROFILE["open"],
        )
        for col in columns
    }


def wikipedia_details(summary: Optional[dict], name: str) -> Tag:
    """A country's Wikipedia summary (a row of fetch_wikipedia_summaries(),
    as a dict, or None if Wikipedia couldn't be reached)."""
    message = wikipedia_message(summary, name)
    if message:
        return tags.div(message, class_="wiki-details wiki-details--empty cds--type-body-01")
    return tags.div(
        tags.div(
            tags.p(summary["extract"], class_="cds--type-body-01"),
            tags.p(
                tags.a(
                    tags.span(WIKIPEDIA["read_more"]),
                    sc.carbon_icon("launch", title=WIKIPEDIA["new_tab"]),
                    class_="with-icon",
                    href=summary["url"],
                    target="_blank",
                    rel="noopener noreferrer",
                ),
                tags.span(WIKIPEDIA["credit"]),
                class_="wiki-details__source with-icon cds--type-helper-text-01",
            ),
            class_="wiki-details__text",
        ),
        class_="wiki-details",
    )


def country_summary(country: dict) -> Optional[dict]:
    """The country's Wikipedia summary, or None if Wikipedia couldn't be
    reached."""
    try:
        return fetch_wikipedia_summaries([wikipedia_title(country.get("wikipedia"))]).iloc[0].to_dict()
    except ApiError:
        return None


def country_profile_modal(country: dict) -> Tag:
    """A country's profile: flag, key facts and Wikipedia summary."""
    return sc.carbon_modal(
        tags.div(
            tags.img(class_="country-profile__flag", src=country["flag"], alt=f"Flag of {country['name']}") if country.get("flag") else None,
            sc.carbon_structured_list(pd.DataFrame(country_facts(country)), columns={"fact": PROFILE["facts_heading"], "value": ""}, condensed=True),
            tags.h3(PROFILE["overview"], class_="country-profile__heading cds--type-heading-02"),
            wikipedia_details(country_summary(country), country["name"]),
            class_="country-profile",
        ),
        title=country["name"],
        label=PROFILE["label"],
        size="md",
        footer=sc.carbon_modal_close_button(PROFILE["close"], kind="primary"),
    )


# Languages -----------------------------------------------------------------------


def language_cloud(countries: pd.DataFrame) -> Tag:
    """The official languages, sized by how many countries use them (see
    worlddata_core.glance.language_cloud_words()); each word's title says
    how many."""
    words = language_cloud_words(countries)
    return tags.div(
        *[
            tags.span(
                w["language"],
                title=f"{w['language']}: {w['countries']} {'country' if w['countries'] == 1 else 'countries'}",
                # Sizes come from the data, so they can't be type tokens
                style=f"font-size: {w['size']}px; color: {w['color']};",
            )
            for w in words
        ],
        class_="language-cloud",
    )


# Module --------------------------------------------------------------------------


@module.ui
def glance_ui() -> TagList:
    return TagList(
        tags.div(ui.output_ui("callouts"), class_="glance-callouts"),
        sc.carbon_grid(
            sc.carbon_column(
                sc.carbon_tabs(
                    "countries_tabs",
                    sc.carbon_tab(
                        "country_list",
                        tab_label(TABS["country_list"]["label"], TABS["country_list"]["icon"]),
                        # tab-content: space below the tabs (DESIGN.md)
                        tags.div(
                            # The name is always the first column, so it isn't
                            # a choice (table_column_names())
                            sc.carbon_multiselect("columns", PICKER["label"], choices=PICKER["choices"], selected=PICKER["selected"]),
                            class_="tab-content country-list-columns",
                        ),
                        sc.carbon_table_output(
                            "table",
                            initial_columns=[COLUMN_LABELS[c] for c in ["name", *PICKER["selected"]]],
                            size="sm",
                        ),
                    ),
                    sc.carbon_tab(
                        "languages",
                        tab_label(TABS["languages"]["label"], TABS["languages"]["icon"]),
                        tags.div(ui.output_ui("languages_cloud"), class_="tab-content"),
                    ),
                ),
                width=16,
            )
        ),
    )


@module.server
def glance_server(input, output, session, countries: Callable[[], pd.DataFrame], region: Callable[[], str]) -> None:
    """`countries`: the region's countries (a reactive); `region`: the
    header's region."""

    def latest(key: str) -> Callable[[], Any]:
        @reactive.calc
        def values():
            try:
                return fetch_wb_indicator(key)
            except ApiError as e:
                return e

        return values

    gdp, life, population = latest("gdp"), latest("life_expectancy"), latest("population")

    @render.ui
    def callouts():
        callouts = glance_callouts(region(), countries(), fetch_data(WORLD_REGION), gdp(), life(), population())
        # A row of four on wide screens, two by two on tablets, stacked on
        # phones; the same gap between rows as between columns (DESIGN.md)
        return sc.carbon_grid(*[sc.carbon_column(callout_tile(c), width={"sm": 4, "md": 4, "lg": 4}) for c in callouts], row_gap=7)

    @sc.render_carbon_table
    def table():
        data = countries()
        columns = table_column_names(input.columns())
        with reactive.isolate():
            page_size = input.table_page_size() if "table_page_size" in input else None

        def details(row: dict, i: int) -> Tag:
            # `i`: the row's number (from 1), into `data`, which has the
            # Wikipedia URL the shown columns don't
            country = data.iloc[i - 1].to_dict()
            return wikipedia_details(country_summary(country), country["name"])

        return sc.carbon_table(
            data[columns],
            columns=table_columns(columns),
            row_details=details,
            lazy_details=True,
            title=table_title(region()),
            description=(
                f"{len(data)} countries and territories · Open a country's profile with the button next to its name "
                "· Sources: World Bank, Wikidata"
            ),
            size="sm",
            sortable=True,
            toolbar=sc.carbon_table_toolbar(search=True, search_placeholder=GLANCE["search_placeholder"]),
            # Keep the user's rows per page when the table re-renders
            page_size=page_size or 10,
            page_sizes=[10, 25, 50, 100],
        )

    # A country's "Open profile" button: its profile, in a modal. `row` is
    # the row's number in the table's data, which has the countries' rows.
    @reactive.effect
    @reactive.event(input.table_cell_click)
    def _open_profile():
        click = input.table_cell_click()
        data = countries()
        try:
            i = int(click["row"])
        except (TypeError, ValueError, KeyError):
            return
        if click.get("column") != "name" or not 1 <= i <= len(data):
            return
        sc.show_carbon_modal(country_profile_modal(data.iloc[i - 1].to_dict()))

    @render.ui
    def languages_cloud():
        return language_cloud(countries())
