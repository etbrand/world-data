import json

import pandas as pd

from worlddata_core.charts import HIGHLIGHT_COLOR
from worlddata_core.charts_economic import (
    GROWTH_PIECES,
    TREEMAP_BLUES,
    gdp_treemap,
    growth_heatmap,
    growth_piece,
    money,
    ranked_bar_chart,
    treemap_colors,
)
from worlddata_core.economic import gdp_shares, growth_note, growth_ranking, yearly_grid

COUNTRIES = pd.DataFrame(
    {"name": ["Aland", "Borduria", "Carpania", "Abkhazia"], "iso3": ["ALA", "BOR", "CAR", None], "population": [1e6, 5e7, 2e7, 2e5]}
)
# Yearly values, plus an aggregate (WLD) that isn't in the region
HISTORY = pd.DataFrame(
    {"iso3": ["ALA", "ALA", "BOR", "BOR", "CAR", "CAR", "WLD"], "year": [2004, 2023, 2004, 2023, 2023, 2024, 2023], "value": [1.0, 3.0, -2.0, 5.0, 10.0, 300.0, 99.0]}
)


def test_gdp_shares_give_each_countrys_share_largest_first():
    out = gdp_shares(COUNTRIES, HISTORY)
    assert out["name"].tolist() == ["Carpania", "Borduria", "Aland"]
    assert out["value"].tolist() == [300.0, 5.0, 3.0]
    assert out["share"].sum() == 1 and out["share"].iloc[0] == 300 / 308


def test_yearly_grid_keeps_years_from_from_year_by_name():
    out = yearly_grid(COUNTRIES, HISTORY, from_year=2020)
    assert out["name"].tolist() == ["Aland", "Borduria", "Carpania", "Carpania"]
    assert out["year"].tolist() == [2023, 2023, 2023, 2024]


def test_growth_ranking_compounds_each_countrys_growth_slowest_first():
    out = growth_ranking(yearly_grid(COUNTRIES, HISTORY, from_year=2000))
    # Borduria: 0.98 x 1.05; Aland: 1.01 x 1.03; Carpania: 1.1 x 4
    assert out["name"].tolist() == ["Borduria", "Aland", "Carpania"]
    assert [round(t, 2) for t in out["total"]] == [2.9, 4.03, 340.0]
    assert out["first"].tolist() == [2004, 2004, 2023]


def test_growth_note():
    assert growth_note(30).endswith("showing the highest and lowest 10 of 30.")
    assert growth_note(20) == "Ranked by average yearly growth, compounded over each country's years with data."


def test_treemap_colors_run_from_dark_to_bright_blue_with_gdp():
    assert treemap_colors([1e12, 1e9, 1e6]) == [TREEMAP_BLUES[4], TREEMAP_BLUES[2], TREEMAP_BLUES[0]]
    assert treemap_colors([5]) == [TREEMAP_BLUES[4]]


def test_the_treemap_labels_only_economies_of_1_percent_or_more():
    figure = gdp_treemap(gdp_shares(COUNTRIES, HISTORY))
    trace = figure["data"][0]
    assert trace["type"] == "treemap" and trace["labels"] == ["Carpania", "Borduria", "Aland"]
    # Borduria has 1.6% of the total; Aland 0.97%, so no label
    assert trace["text"] == ["Carpania<br>97.4%", "Borduria<br>1.6%", ""]
    assert "of the region" in trace["customdata"][0]
    json.dumps(figure, allow_nan=False)


def test_money_reads_like_r():
    assert money(1.18e14) == "$118 trillion"
    assert money(2.38e9) == "$2.38 billion"
    assert money(4.5e8) == "$450 million"
    assert money(12345) == "$12,345"


def test_growth_pieces_cover_every_value():
    assert [growth_piece(v) for v in (-5, -3, -0.1, 0, 2.9, 3, 6, 50)] == [0, 1, 1, 2, 2, 3, 4, 4]


def test_the_growth_heatmap_ranks_rows_and_splits_long_rankings():
    n = 30
    grid = pd.DataFrame(
        {"name": [f"Country {i:02d}" for i in range(n) for _ in (0, 1)], "year": [2020, 2021] * n, "value": [i / 10 for i in range(n) for _ in (0, 1)]}
    )
    figure = growth_heatmap(grid, "Growth", extremes=10)
    heat = figure["data"][0]
    assert heat["y"][0] == "Country 00" and heat["y"][10] == "Lowest" and heat["y"][-1] == "Highest"
    # Heading and gap rows have no cells
    assert heat["z"][10] == [None, None]
    assert len(figure["layout"]["shapes"]) == 3
    # The legend: a trace per range
    assert [t["name"] for t in figure["data"][1:]] == [p["label"] for p in GROWTH_PIECES]
    json.dumps(figure, allow_nan=False)


def test_the_growth_heatmap_draws_a_border_around_the_highlighted_row():
    grid = pd.DataFrame({"name": ["A", "A", "World", "World", "B", "B"], "year": [2020, 2021] * 3, "value": [1.0, 1.0, 2.0, 2.0, 3.0, 3.0]})
    figure = growth_heatmap(grid, "Growth", highlight="World")
    row = figure["data"][0]["y"].index("World")
    border = figure["layout"]["shapes"][-1]
    assert (border["x0"], border["x1"]) == (2019.5, 2021.5)
    assert (border["y0"], border["y1"]) == (row - 0.5, row + 0.5)
    assert border["line"]["color"] == HIGHLIGHT_COLOR and border["layer"] == "above"
    # No border without a highlighted row
    assert growth_heatmap(grid, "Growth")["layout"]["shapes"] == []


def test_ranked_bars_have_a_median_line_and_fit_their_rows():
    data = pd.DataFrame({"name": [f"C{i:02d}" for i in range(30)], "iso3": "x", "year": 2024, "value": [float(i) for i in range(30)]})
    figure = ranked_bar_chart(data, "%", extremes=10, median=14.5)
    assert len(figure["data"][0]["x"]) == 20
    assert figure["layout"]["xaxis"]["range"][0] == 0
    assert figure["layout"]["shapes"][0]["x0"] == 14.5
