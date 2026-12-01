import pytest

from worlddata_core import countries as c
from worlddata_core.content import WB_REGIONS, WORLD_REGION
from worlddata_core.countries import display_name, fetch_data, parse_wb_countries
from worlddata_core.errors import ApiError


def country(iso3, name, region_id, region, capital=""):
    return {"id": iso3, "name": name, "region": {"id": region_id, "value": region}, "capitalCity": capital}


COUNTRIES_BODY = [
    {"page": 1, "pages": 1},
    [
        country("KOR", "Korea, Rep.", "EAS", "East Asia & Pacific", "Seoul"),
        country("CHN", "China", "EAS", "East Asia & Pacific ", " Beijing "),
        country("CIV", "Cote d'Ivoire", "SSF", "Sub-Saharan Africa", "Yamoussoukro"),
        country("EAS", "East Asia & Pacific", "NA", "Aggregates "),
        country("CRI", "Costa Rica", "LCN", "Latin America & Caribbean", ""),
    ],
]


def indicator(values):
    return [{"page": 1, "pages": 1}, [{"countryiso3code": k, "date": "2024", "value": v} for k, v in values.items()]]


def test_country_rows_parse_leaving_out_aggregates_in_name_order():
    out = parse_wb_countries(COUNTRIES_BODY)

    # Common names; accents ignored in the order
    assert out["name"].tolist() == ["China", "Costa Rica", "Côte d'Ivoire", "South Korea"]
    assert out["region"].tolist() == [WB_REGIONS["EAS"], WB_REGIONS["LCN"], WB_REGIONS["SSF"], WB_REGIONS["EAS"]]
    assert out.loc[0, "capital"] == "Beijing"
    assert out.loc[1, "capital"] is None


def test_display_names_replace_formal_ones_only():
    assert display_name("KOR", "Korea, Rep.") == "South Korea"
    assert display_name("FRA", "France") == "France"


def fake_apis(respond, wikidata=None):
    """World Bank and Wikidata answers; returns the requests made."""

    def answer(request):
        if request.url.host == "query.wikidata.org":
            if wikidata is None:
                raise_down()
            return wikidata
        path = request.url.path
        if path == "/v2/country":
            return COUNTRIES_BODY
        if path.endswith("SP.POP.TOTL"):
            return indicator({"KOR": 51.7e6, "CHN": 1.41e9, "CIV": 2.9e7, "CRI": 5.1e6})
        return indicator({"KOR": 1.0})

    return respond(answer)


def raise_down():
    import httpx

    raise httpx.ConnectError("down")


WIKIDATA = {
    "results": {
        "bindings": [
            {
                "item": {"value": "http://www.wikidata.org/entity/Q884"},
                "iso3": {"value": "KOR"},
                "article": {"value": "https://en.wikipedia.org/wiki/South_Korea"},
                "languages": {"value": "Korean"},
            }
        ]
    }
}


def test_the_country_list_joins_the_world_bank_and_wikidata(respond):
    fake_apis(respond, wikidata=WIKIDATA)
    out = fetch_data(WORLD_REGION)

    assert out.columns.tolist() == c.COLUMNS
    korea = out[out["iso3"] == "KOR"].iloc[0]
    assert korea["languages"] == "Korean" and korea["population"] == 51.7e6
    # No Wikidata details: None, not NaN
    assert out[out["iso3"] == "CHN"].iloc[0]["wikipedia"] is None


def test_regions_are_filtered_from_one_cached_list(respond):
    requests = fake_apis(respond, wikidata=WIKIDATA)
    eas = fetch_data("EAS")
    n = len(requests)
    ssf = fetch_data("SSF")

    assert eas["name"].tolist() == ["China", "South Korea"]
    assert ssf["name"].tolist() == ["Côte d'Ivoire"]
    # The second region came from the disk cache
    assert len(requests) == n


def test_countries_still_load_if_wikidata_fails(respond):
    fake_apis(respond, wikidata=None)
    out = fetch_data(WORLD_REGION)
    assert len(out) == 4
    assert out["languages"].isna().all()


def test_world_bank_errors_are_api_errors(respond):
    respond(lambda r: [{"message": [{"value": "Service unavailable"}]}])
    with pytest.raises(ApiError, match="The World Bank API returned an error: Service unavailable"):
        fetch_data(WORLD_REGION)
