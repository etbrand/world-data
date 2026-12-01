import pandas as pd

from worlddata_core.errors import ApiError
from worlddata_core.glance import (
    MISSING_LABEL,
    country_facts,
    format_compact,
    format_missing,
    format_number,
    format_share,
    glance_callouts,
    language_cloud_words,
    language_counts,
    table_column_names,
    table_title,
)

COUNTRIES = pd.DataFrame(
    {
        "name": ["Aland", "Borduria", "Carpania"],
        "iso3": ["ALA", "BOR", "CAR"],
        "region_id": ["EAS", "EAS", "SSF"],
        "population": [1e6, 5e7, 2e7],
        "languages": ["Swedish", "Borduric, English", "English, French"],
    }
)
EAS = COUNTRIES[COUNTRIES["region_id"] == "EAS"].reset_index(drop=True)


def values(rows):
    return pd.DataFrame(rows, columns=["iso3", "year", "value"])


GDP = values([("ALA", 2024, 3e9), ("BOR", 2024, 8e11), ("EAS", 2024, 2.5e13), ("WLD", 2024, 1.1e14), ("EAS", 2023, 2.4e13)])
LIFE = values([("ALA", 2024, 81.0), ("BOR", 2024, 70.0), ("CAR", 2024, 60.0), ("EAS", 2024, 76.66), ("WLD", 2024, 73.5)])
POPULATION = values([("ALA", 2024, 1e6), ("BOR", 2025, 5e7)])


def test_callouts_for_a_region():
    countries, population, economy, life = glance_callouts("EAS", EAS, COUNTRIES, GDP, LIFE, POPULATION)

    assert countries["value"] == "2" and countries["note"] == "Of 3 worldwide"
    assert (population["value"], population["unit"]) == ("51", "million")
    assert population["note"] == "72% of the world's people · Largest: Borduria"
    assert population["year"] == "2024–2025"
    # The region's own World Bank figure, the first row for its code
    assert (economy["value"], economy["unit"]) == ("$25", "trillion")
    assert economy["note"] == "23% of world GDP · Largest: Borduria"
    assert (life["value"], life["note"]) == ("76.7", "World: 73.5 years")


def test_callouts_for_the_world():
    _, population, economy, life = glance_callouts("World", COUNTRIES, COUNTRIES, GDP, LIFE, POPULATION)
    assert population["note"] == "Largest: Borduria"
    assert economy["value"] == "$110" and economy["note"] == "Largest: Borduria"
    assert life["note"] == "Highest: Aland"


def test_a_figure_that_didnt_load_says_so():
    _, population, economy, life = glance_callouts("EAS", EAS, COUNTRIES, ApiError("down"), ApiError("down"), ApiError("down"))
    assert economy["value"] == MISSING_LABEL and "Couldn't load" in economy["note"]
    assert life["value"] == MISSING_LABEL
    # Population comes from the country list; only its year is missing
    assert population["value"] == "51" and population.get("year") is None


def test_number_formats_match_r():
    assert format_compact(2.38e9) == ("2.38", "billion")
    assert format_compact(1.18e14) == ("118", "trillion")
    assert format_compact(51000) == ("51,000", None)
    assert format_share(0.287) == "29%" and format_share(0.004) == "Under 1%"
    assert format_number(43844111.0) == "43,844,111" and format_number(None) == MISSING_LABEL
    assert format_missing(29.4) == "29.4" and format_missing(float("nan")) == MISSING_LABEL


def test_table_helpers():
    assert table_title("World") == "Countries of the world"
    assert table_title("MEA") == "Countries in Middle East, North Africa, Afghanistan & Pakistan"
    # The name first, then the chosen columns in the picker's order
    assert table_column_names(["flag", "capital"]) == ["name", "capital", "flag"]
    assert table_column_names([]) == ["name"]
    facts = {f["fact"]: f["value"] for f in country_facts({"name": "X", "area": 652870.0, "gini": None, "population": 10})}
    assert facts["Area"] == "652,870 km²" and facts["Gini index"] == MISSING_LABEL


def test_languages_are_counted_and_the_most_used_go_in_the_middle():
    counts = language_counts(COUNTRIES)
    assert counts.iloc[0].tolist() == ["English", 2]

    words = language_cloud_words(COUNTRIES)
    sizes = [w["size"] for w in words]
    middle = len(words) // 2
    assert words[middle]["language"] == "English" and max(sizes) == sizes[middle] == 64
    assert min(sizes) == 14
    assert all(w["color"].startswith("light-dark(#") for w in words)
    assert language_cloud_words(COUNTRIES.assign(languages=None)) == []


def test_wikipedia_messages_come_from_the_shared_text():
    from worlddata_core.glance import wikipedia_message

    assert wikipedia_message(None, "Aland") == "The Wikipedia summary couldn't be loaded. Try again later."
    assert wikipedia_message({"extract": None}, "Aland") == "No Wikipedia summary is available for Aland."
    assert wikipedia_message({"extract": "Aland is…"}, "Aland") is None
    assert [f["fact"] for f in country_facts({"name": "X"})][:2] == ["Region", "Capital"]
