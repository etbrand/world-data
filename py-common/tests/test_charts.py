import json

import pandas as pd
import pytest

from worlddata_core.charts import (
    HIGHLIGHT_COLOR,
    PLOT_COLORS,
    light_dark,
    lollipop_chart,
    nice_range,
    rows_chart_height,
    split_gap,
    split_rows,
    tear_shapes,
    truncate_label,
)
from worlddata_core.social import indicator_caption, ranked_latest, ranked_note, year_span


def ranked_of(n: int) -> pd.DataFrame:
    return pd.DataFrame(
        {"name": [f"Country {i:02d}" for i in range(1, n + 1)], "iso3": [f"C{i:02d}" for i in range(1, n + 1)], "year": 2024, "value": [50.0 + i for i in range(1, n + 1)]}
    )


# Highest and lowest ----------------------------------------------------------------


def test_a_long_ranking_shows_only_the_highest_and_lowest_with_headings_and_a_gap():
    rows = split_rows(ranked_of(30), extremes=10)

    assert len(rows) == 24
    # From the bottom of the chart up
    assert rows["name"][:10].tolist() == [f"Country {i:02d}" for i in range(1, 11)]
    assert rows["name"][10:13].tolist() == ["Lowest", " ", "  "]
    assert rows["name"][13:23].tolist() == [f"Country {i:02d}" for i in range(21, 31)]
    assert rows["name"][23] == "Highest"
    assert rows.index[rows["heading"]].tolist() == [10, 23]
    assert rows["name"].is_unique
    assert split_gap(rows) == [11, 12]


def test_a_short_ranking_shows_every_row():
    rows = split_rows(ranked_of(20), extremes=10)
    assert rows["name"].tolist() == [f"Country {i:02d}" for i in range(1, 21)]
    assert not rows["heading"].any()
    assert split_gap(rows) == []
    assert tear_shapes(rows) == []


def test_the_break_sits_between_the_gap_rows_across_the_plot():
    shapes = tear_shapes(split_rows(ranked_of(30), extremes=10))

    assert len(shapes) == 3
    assert all(s["xref"] == "paper" and s["yref"] == "y" for s in shapes)
    # The fill, closed, in the tile's color; the edges in the muted grey
    assert shapes[0]["path"].endswith(" Z") and shapes[0]["fillcolor"] == "var(--cds-layer-01)"
    # Centred between rows 11 and 12, within about half a row
    ys = [float(p.split(",")[1]) for p in shapes[1]["path"].replace("M ", "").split(" L ")]
    assert 11.5 < min(ys) + 0.5 and max(ys) < 12.5


# The lollipop figure ----------------------------------------------------------------


def test_the_split_lollipop_has_dots_stems_headings_a_median_line_and_fits_its_rows():
    figure = lollipop_chart(ranked_of(30), "Years", extremes=10, median=65.5)
    layout = figure["layout"]
    stems, dots = figure["data"]

    assert layout["height"] == rows_chart_height(24)
    assert len(dots["x"]) == 20
    # Stems: one line per shown row, from the plot's left edge to the value
    # (lines, not bars, so each is the same thickness)
    assert stems["mode"] == "lines" and stems["line"]["width"] == 2
    assert stems["x"][:3] == [layout["xaxis"]["range"][0], dots["x"][0], None]
    assert len(stems["x"]) == 3 * 20 and stems["y"][::3] == dots["y"]
    assert dots["customdata"][0] == 2024
    # Headings are annotations in the primary text color, not tick labels
    headings = [a for a in layout["annotations"] if a["text"] in ("<b>Lowest</b>", "<b>Highest</b>")]
    assert len(headings) == 2 and all(a["font"]["color"] == HIGHLIGHT_COLOR for a in headings)
    assert layout["yaxis"]["ticktext"][10] == ""
    # The median line, then the break over it
    assert layout["shapes"][0]["x0"] == 65.5
    assert any(a["text"] == "Median 65.5" for a in layout["annotations"])
    assert len(layout["shapes"]) == 4
    # Theme colors are left for the browser to resolve
    assert dots["marker"]["color"][0] == PLOT_COLORS["bar"]


def test_rows_named_in_highlight_get_the_highlight_color():
    figure = lollipop_chart(ranked_of(3), "Years", highlight=["Country 02"])
    assert figure["data"][1]["marker"]["color"] == [PLOT_COLORS["bar"], HIGHLIGHT_COLOR, PLOT_COLORS["bar"]]


def test_the_figure_is_plain_json():
    figure = lollipop_chart(ranked_of(30), "Years", extremes=10, median=65.5)
    json.dumps(figure, allow_nan=False)


def test_helpers():
    assert truncate_label("Saint Vincent and the Grenadines") == "Saint Vincent and the Grena…"
    assert len(truncate_label("Saint Vincent and the Grenadines")) == 28
    assert truncate_label("Middle East & North Africa") == "Middle East & North Africa"
    assert nice_range([51.2, 86.4]) == [50, 90]
    with pytest.raises(ValueError, match="can't contain commas"):
        light_dark("rgba(0,0,0,1)", "#000")


# Data and captions ---------------------------------------------------------------------


def test_ranked_latest_keeps_each_countrys_latest_value_smallest_first():
    countries = pd.DataFrame({"name": ["Aland", "Borduria", "Carpania", "Abkhazia"], "iso3": ["ALA", "BOR", "CAR", None], "population": [1, 2, 3, 4]})
    history = pd.DataFrame({"iso3": ["ALA", "ALA", "BOR", "CAR", "WLD"], "year": [2020, 2023, 2023, 2022, 2023], "value": [70.0, 80.0, 60.0, 1.2, 99.0]})
    out = ranked_latest(countries, history)

    assert out["name"].tolist() == ["Carpania", "Borduria", "Aland"]
    assert out["value"].tolist() == [1.2, 60.0, 80.0]
    assert out["year"].tolist() == [2022, 2023, 2023]


def test_captions_say_whats_shown():
    assert year_span([2021, 2024, 2023]) == "2021–2024"
    assert year_span([2024]) == "2024"
    assert ranked_note(30) == "Showing the highest and lowest 10; the dashed line is the median of all 30."
    assert ranked_note(20) == "The dashed line is the median."
    assert (
        indicator_caption(30, 30, [2024], latest=True, note=ranked_note(30))
        == "30 of 30 countries and territories have data. Each country's most recent value (2024). "
        "Showing the highest and lowest 10; the dashed line is the median of all 30."
    )


# The other Social charts ----------------------------------------------------------------

from worlddata_core.charts import COLORED_LINE_OPACITY, dumbbell_chart, histogram_chart, spread_band_chart, trend_chart  # noqa: E402
from worlddata_core.economic import yearly_spread  # noqa: E402
from worlddata_core.pages import social_chart  # noqa: E402
from worlddata_core.social import binned_latest, change_since, trend_or_spread, yearly_trends  # noqa: E402

COUNTRIES = pd.DataFrame(
    {"name": ["Aland", "Borduria", "Carpania", "Abkhazia"], "iso3": ["ALA", "BOR", "CAR", None], "population": [1e6, 5e7, 2e7, 2e5]}
)
HISTORY = pd.DataFrame(
    {
        "iso3": ["ALA", "ALA", "BOR", "BOR", "BOR", "CAR", "WLD"],
        "year": [2001, 2022, 2000, 2010, 2023, 2022, 2023],
        "value": [10.0, 80.0, 2.0, 30.0, 60.0, 1.2, 99.0],
    }
)


def test_change_since_uses_the_first_value_from_around_2000_and_the_latest():
    out = change_since(COUNTRIES, HISTORY)
    # Carpania only has a recent value, so no change to show
    assert out["name"].tolist() == ["Borduria", "Aland"]
    assert out["start_year"].tolist() == [2000, 2001]
    assert out["end"].tolist() == [60.0, 80.0]


def test_binned_latest_keeps_empty_bins_and_lists_countries():
    many = pd.DataFrame({"name": ["A", "B", "C"], "iso3": ["A", "B", "C"], "population": [1, 2, 3]})
    history = pd.DataFrame({"iso3": ["A", "B", "C"], "year": 2024, "value": [1.2, 2.7, 2.6]})
    bins = binned_latest(many, history, width=0.5)
    assert bins["label"].tolist() == ["1.0–1.5", "1.5–2.0", "2.0–2.5", "2.5–3.0"]
    assert bins["count"].tolist() == [1, 0, 0, 2]
    assert bins["countries"].tolist()[-1] == "B, C"


def test_trends_take_the_median_only_where_enough_countries_have_a_value():
    trends = yearly_trends(COUNTRIES, HISTORY, min_countries=2)
    assert trends["median"]["year"].tolist() == [2022]
    assert trends["median"]["value"].tolist() == [(80.0 + 1.2) / 2]


def test_few_countries_get_a_line_each_more_get_the_band():
    assert trend_or_spread(COUNTRIES, HISTORY)["kind"] == "lines"
    assert trend_or_spread(COUNTRIES, HISTORY, max_lines=2)["kind"] == "band"


def test_yearly_spread_gives_quartiles_like_r():
    out = yearly_spread(COUNTRIES, HISTORY, min_countries=2)
    spread = out["spread"]
    assert spread["year"].tolist() == [2022]
    assert spread["median"].tolist() == [40.6]
    assert spread["low"].tolist() == [pytest.approx(20.9)]
    assert out["countries"] == 2


def test_the_dumbbell_joins_each_countrys_two_values_with_a_legend():
    figure = dumbbell_chart(change_since(COUNTRIES, HISTORY), "%")
    connectors, start, latest = figure["data"]
    assert connectors["x"] == [2.0, 60.0, None, 10.0, 80.0, None]
    assert start["name"] == "Around 2000" and latest["name"] == "Latest"
    assert figure["layout"]["showlegend"] is True


def test_the_dumbbell_highlights_rows_in_their_own_trace():
    d = change_since(COUNTRIES, HISTORY)
    name = d["name"].iloc[0]
    _, _, latest, highlighted = dumbbell_chart(d, "%", highlight=[name])["data"]
    assert highlighted["y"] == [name] and name not in latest["y"]
    assert highlighted["marker"]["color"] == HIGHLIGHT_COLOR
    # One legend entry for both, toggled together
    assert latest["showlegend"] and not highlighted["showlegend"]
    assert latest["legendgroup"] == highlighted["legendgroup"]


def test_the_histogram_lists_the_first_10_countries_of_a_bin():
    bins = pd.DataFrame({"label": ["1.0–1.5"], "count": [12], "countries": [", ".join(f"C{i}" for i in range(12))]})
    tip = histogram_chart(bins, "Births per woman")["data"][0]["customdata"][0]
    assert tip.startswith("12 countries<br>C0, C1") and tip.endswith("and 2 more")


def test_trend_and_band_charts_are_plain_json():
    trends = yearly_trends(COUNTRIES, HISTORY, min_countries=2)
    json.dumps(trend_chart(trends, "%"), allow_nan=False)


def test_a_colored_trend_chart_fades_its_lines_under_the_reference():
    trends = yearly_trends(COUNTRIES, HISTORY, min_countries=2)
    lines = trend_chart(trends, "%", reference="World", colors=["#a", "#b"])["data"]
    *colored, world = lines
    assert all(t["opacity"] == COLORED_LINE_OPACITY and t["showlegend"] for t in colored)
    assert world["name"] == "World" and "opacity" not in world
    assert world["line"] == {"color": HIGHLIGHT_COLOR, "width": 3}
    band = spread_band_chart(yearly_spread(COUNTRIES, HISTORY, min_countries=2)["spread"], "%")
    json.dumps(band, allow_nan=False)
    assert band["data"][1]["fill"] == "tonexty"


def test_social_chart_gives_a_figure_and_caption_or_says_why_not(monkeypatch):
    from worlddata_core import pages

    monkeypatch.setattr(pages, "fetch_wb_history", lambda key: HISTORY)
    life = social_chart("life", COUNTRIES)
    assert life["figure"] is not None
    assert life["caption"].startswith("3 of 4 countries and territories have data.")

    monkeypatch.setattr(pages, "fetch_wb_history", lambda key: HISTORY.iloc[0:0])
    empty = social_chart("life", COUNTRIES)
    assert empty["figure"] is None
    assert empty["empty"] == "None of the countries in this region have data for this indicator."
