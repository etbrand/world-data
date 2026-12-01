import json

import pandas as pd

from worlddata_core import pages
from worlddata_core.charts_compare import indicator_scatter_chart, scatter_sizes
from worlddata_core.pages import comparison, same_indicator_message

COUNTRIES = pd.DataFrame(
    {"name": ["India", "China", "Atlantis"], "iso3": ["IND", "CHN", "ATL"], "population": [1.4e9, 1.4e9, 1e3]}
)


def values(rows):
    return pd.DataFrame(rows, columns=["iso3", "year", "value"])


GDP = values([("IND", 2024, 2700.0), ("CHN", 2024, 13900.0), ("ATL", 2024, -5.0)])
LIFE = values([("IND", 2023, 72.0), ("CHN", 2024, 78.0), ("ATL", 2024, 90.0)])


def test_bubble_sizes_grow_with_the_square_root_of_population():
    assert scatter_sizes(pd.Series([100.0, 25.0, None])) == [40.0, 23.0, 6.0]


def test_values_that_cant_go_on_a_log_axis_arent_drawn():
    data = pd.DataFrame({"name": ["A", "B"], "iso3": ["A", "B"], "population": [1, 1], "x": [10.0, -1.0], "y": [1.0, 2.0]})
    trace = indicator_scatter_chart(data, "gdp_per_capita", "life_expectancy")["data"][0]
    assert trace["ids"] == ["A"]
    figure = indicator_scatter_chart(data, "gdp_per_capita", "life_expectancy")
    assert figure["layout"]["xaxis"]["type"] == "log" and figure["layout"]["xaxis"]["dtick"] == 1
    assert figure["layout"]["yaxis"]["type"] == "linear"


def test_comparison_joins_two_indicators_with_a_caption(monkeypatch):
    monkeypatch.setattr(pages, "fetch_wb_indicator", lambda key: GDP if key == "gdp_per_capita" else LIFE)
    result = comparison(COUNTRIES, "gdp_per_capita", "life_expectancy")

    # Atlantis has both, but its GDP can't go on a log axis: still counted as
    # having data, as in R
    assert result["caption"].startswith("3 of 3 countries and territories have data for both indicators.")
    assert "(2023–2024)" in result["caption"]
    trace = result["figure"]["data"][0]
    assert trace["ids"] == ["CHN", "IND"]
    assert "GDP per capita (US$): 13,900" in trace["customdata"][0]
    json.dumps(result["figure"], allow_nan=False)


def test_no_country_with_both_says_so(monkeypatch):
    monkeypatch.setattr(pages, "fetch_wb_indicator", lambda key: GDP if key == "gdp_per_capita" else values([]))
    result = comparison(COUNTRIES, "gdp_per_capita", "internet")
    assert result["figure"] is None
    assert result["empty"] == "None of the countries in this region have data for both indicators."


def test_the_same_indicator_message_names_it():
    assert same_indicator_message("gdp_per_capita") == (
        "Both axes show GDP per capita (US$). Pick a different indicator for one of them to compare the two."
    )
