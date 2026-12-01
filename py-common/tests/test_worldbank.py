import httpx
import pandas as pd
import pytest

from worlddata_core.errors import ApiError
from worlddata_core.worldbank import (
    WB_UNREADABLE_MESSAGE,
    check_wb_body,
    fetch_wb_history,
    fetch_wb_indicator,
    has_both,
    indicator_choices,
    indicator_scatter_data,
    parse_wb_indicator,
    wb_page_count,
)

WB_BODY = [
    {"page": 1, "pages": 1, "per_page": 1000, "total": 4},
    [
        {"countryiso3code": "IND", "date": "2025", "value": 2702.48},
        {"countryiso3code": "CHN", "date": "2025", "value": 13861.97},
        {"countryiso3code": "", "date": "2025", "value": 5000},  # aggregate without a code
        {"countryiso3code": "JPN", "date": "2024", "value": None},  # no data
    ],
]

WB_ERROR_BODY = [{"message": [{"id": "120", "key": "Invalid value", "value": "The provided parameter value is not valid"}]}]


def test_indicator_rows_parse_dropping_aggregates_without_a_code_and_missing_values():
    out = parse_wb_indicator(WB_BODY)
    assert out["iso3"].tolist() == ["IND", "CHN"]
    assert out["year"].tolist() == [2025, 2025]
    assert out["value"].tolist() == [2702.48, 13861.97]


def test_errors_sent_with_http_200_become_api_errors():
    with pytest.raises(ApiError, match="The World Bank API returned an error: The provided parameter value is not valid"):
        parse_wb_indicator(WB_ERROR_BODY)


@pytest.mark.parametrize("body", [None, [], ["oops"], [{"page": 1}], [{"message": "busy"}], {"a": 1}])
def test_bodies_of_the_wrong_shape_become_api_errors(body):
    with pytest.raises(ApiError, match="The World Bank API returned an error"):
        check_wb_body(body)


def test_an_indicator_is_requested_for_all_countries_most_recent_value_and_cached(respond):
    requests = respond(lambda r: WB_BODY)
    fetch_wb_indicator("gdp_per_capita")
    out = fetch_wb_indicator("gdp_per_capita")

    assert len(out) == 2
    assert len(requests) == 1
    url = requests[0].url
    assert url.path == "/v2/country/all/indicator/NY.GDP.PCAP.CD"
    assert dict(url.params) == {"format": "json", "mrnev": "1", "per_page": "20000", "page": "1"}


def test_an_indicator_keeps_each_countrys_latest_value_across_pages(respond):
    # As the API does for GDP: an aggregate's whole history despite mrnev, and
    # the world on a later page
    def page(request):
        if request.url.params["page"] == "1":
            return [{"page": 1, "pages": 2}, [
                {"countryiso3code": "AFE", "date": "2025", "value": 1.3e12},
                {"countryiso3code": "AFE", "date": "1990", "value": 2.5e11},
                {"countryiso3code": "IND", "date": "2025", "value": 3.9e12},
            ]]
        return [{"page": 2, "pages": 2}, [{"countryiso3code": "WLD", "date": "2025", "value": 1.18e14}]]

    requests = respond(page)
    out = fetch_wb_indicator("gdp").set_index("iso3")

    assert len(requests) == 2
    assert sorted(out.index) == ["AFE", "IND", "WLD"]
    assert out.loc["AFE", "year"] == 2025 and out.loc["WLD", "value"] == 1.18e14


def test_an_indicator_response_the_app_cant_read_is_an_api_error(respond, caplog):
    # Page info, then rows that aren't objects
    respond(lambda r: [{"page": 1}, ["x", "y"]])
    with pytest.raises(ApiError) as e:
        fetch_wb_indicator("gdp_per_capita")
    assert e.value.message == WB_UNREADABLE_MESSAGE
    assert "Unexpected error" in caplog.text


def test_unknown_indicators_are_rejected_without_a_request():
    with pytest.raises(ApiError, match='Unknown indicator "nope"'):
        fetch_wb_indicator("nope")


def test_history_fetches_every_page(respond):
    def page(request):
        n = int(request.url.params["page"])
        return [{"page": n, "pages": 2}, [{"countryiso3code": "IND", "date": str(2000 + n), "value": n}]]

    requests = respond(page)
    out = fetch_wb_history("internet", start=2000, end=2024)

    assert out["year"].tolist() == [2001, 2002]
    assert [r.url.params["page"] for r in requests] == ["1", "2"]
    assert requests[0].url.params["date"] == "2000:2024"


def test_page_count_defaults_to_one():
    assert wb_page_count([{"pages": "3"}]) == 3
    assert wb_page_count([{}]) == 1
    assert wb_page_count(None) == 1


def test_economic_only_indicators_arent_offered_in_the_scatter():
    choices = indicator_choices()
    assert not {"gdp", "gdp_growth", "inflation", "population"} & set(choices)
    assert choices["gdp_per_capita"] == "GDP per capita (US$)"


def test_scatter_data_keeps_every_country_with_a_code_in_a_stable_order():
    countries = pd.DataFrame(
        {"name": ["India", "China", "Côte d'Ivoire", "Kosovo"], "iso3": ["IND", "CHN", "CIV", None], "population": [1, 2, 3, 4]}
    )
    x = pd.DataFrame({"iso3": ["IND", "CHN"], "year": [2024, 2024], "value": [2700.0, 13900.0]})
    y = pd.DataFrame({"iso3": ["IND"], "year": [2023], "value": [72.0]})
    out = indicator_scatter_data(countries, x, y)

    # Name order, accents ignored: Côte d'Ivoire between China and India
    assert out["name"].tolist() == ["China", "Côte d'Ivoire", "India"]
    assert has_both(out).tolist() == [False, False, True]
    assert out.loc[2, "x_year"] == 2024 and out.loc[2, "y_year"] == 2023
