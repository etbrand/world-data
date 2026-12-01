from urllib.parse import parse_qs

import pytest

from worlddata_core.cache import api_cache
from worlddata_core.wikidata import (
    flag_thumbnail_url,
    format_languages,
    parse_wikidata_countries,
    wikidata_countries_query,
    fetch_wikidata_countries,
)
from worlddata_core.wikipedia import fetch_wikipedia_summaries, parse_wikipedia_summaries, wikipedia_title

# Wikidata -----------------------------------------------------------------------


def binding(item, iso3, article=None, flag=None, languages=None):
    row = {"item": {"value": f"http://www.wikidata.org/entity/Q{item}"}, "iso3": {"value": iso3}}
    if article:
        row["article"] = {"value": article}
    if flag:
        row["flag"] = {"value": flag}
    if languages is not None:
        row["languages"] = {"value": languages}
    return row


def test_the_query_only_includes_valid_unique_codes():
    query = wikidata_countries_query(["KOR", "TCD", "KOR", '"} DROP', None])
    assert 'VALUES ?iso3 { "KOR" "TCD" }' in query
    assert "DROP" not in query


def test_results_keep_one_row_per_country_the_oldest_item():
    body = {
        "results": {
            "bindings": [
                binding(407199, "PSE", article="https://en.wikipedia.org/wiki/Palestinian_territories"),
                binding(219060, "PSE", article="https://en.wikipedia.org/wiki/State_of_Palestine", languages="Arabic"),
                binding(884, "KOR", flag="http://commons.wikimedia.org/wiki/Special:FilePath/Flag.svg", languages="Korean"),
            ]
        }
    }
    out = parse_wikidata_countries(body)

    assert out["iso3"].tolist() == ["KOR", "PSE"]
    assert out.loc[1, "wikipedia"] == "https://en.wikipedia.org/wiki/State_of_Palestine"
    assert out.loc[0, "flag"] == "https://commons.wikimedia.org/wiki/Special:FilePath/Flag.svg?width=160"
    assert out.loc[0, "languages"] == "Korean"


def test_no_results_give_an_empty_table_with_the_columns():
    out = parse_wikidata_countries({"results": {"bindings": []}})
    assert out.empty and out.columns.tolist() == ["iso3", "wikipedia", "flag", "languages"]


def test_languages_are_sorted_and_flags_resized():
    assert format_languages("Spanish|Aymara|Spanish") == "Aymara, Spanish"
    assert format_languages("") is None and format_languages(None) is None
    assert flag_thumbnail_url(None) is None


def test_the_query_is_posted_with_a_user_agent_and_a_long_timeout(respond):
    requests = respond(lambda r: {"results": {"bindings": []}})
    fetch_wikidata_countries(["KOR"])

    request = requests[0]
    assert request.method == "POST"
    assert "WorldDataDashboard" in request.headers["User-Agent"]
    assert request.headers["Accept"] == "application/sparql-results+json"
    assert '"KOR"' in parse_qs(request.content.decode())["query"][0]
    assert request.extensions["timeout"]["read"] == 90


# Wikipedia ----------------------------------------------------------------------


def test_titles_come_from_urls():
    assert wikipedia_title("https://en.wikipedia.org/wiki/C%C3%B4te_d%27Ivoire") == "Côte d'Ivoire"
    assert wikipedia_title(None) is None
    assert wikipedia_title("https://example.com/") is None


def test_summaries_follow_normalisation_and_redirects_and_keep_the_order():
    body = {
        "query": {
            "normalized": [{"from": "côte d'Ivoire", "to": "Côte d'Ivoire"}],
            "redirects": [{"from": "Côte d'Ivoire", "to": "Ivory Coast"}],
            "pages": [
                {"title": "Ivory Coast", "extract": "Ivory Coast is a country."},
                {"title": "Atlantis", "missing": True},
            ],
        }
    }
    out = parse_wikipedia_summaries(body, ["Atlantis", "côte d'Ivoire"])

    assert out["title"].tolist() == ["Atlantis", "côte d'Ivoire"]
    assert out.loc[0, "extract"] is None
    assert out.loc[1, "page_title"] == "Ivory Coast"
    assert out.loc[1, "url"] == "https://en.wikipedia.org/wiki/Ivory_Coast"


def test_summaries_are_cached_per_title_and_fetched_20_at_a_time(respond):
    def answer(request):
        titles = request.url.params["titles"].split("|")
        return {"query": {"pages": [{"title": t, "extract": f"About {t}."} for t in titles]}}

    requests = respond(answer)
    titles = [f"Country {i}" for i in range(25)]
    out = fetch_wikipedia_summaries(titles + [None])

    assert len(requests) == 2
    assert len(requests[0].url.params["titles"].split("|")) == 20
    assert out.loc[24, "extract"] == "About Country 24."
    assert out.loc[25, "extract"] is None

    # Cached: asking again, with one new title, fetches only that one
    fetch_wikipedia_summaries(["Country 3", "Country 99"])
    assert len(requests) == 3
    assert requests[2].url.params["titles"] == "Country 99"


def test_nothing_is_fetched_without_titles():
    out = fetch_wikipedia_summaries([None, None])
    assert out["extract"].tolist() == [None, None]
