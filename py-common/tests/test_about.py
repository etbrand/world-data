import re

import pytest

from worlddata_core.about import ABOUT, about_links, about_text, parse_about

FRAMEWORKS = ["Shiny for Python", "Dash"]


def test_parse_about_splits_parts_and_items():
    parts = parse_about("<!-- note\n# not a heading -->\n# One\n\nIntro.\n\n## A\n\nText a.\n\n- x\n\n## B\nText b.\n# Two\n## C\nc")
    assert list(parts) == ["One", "Two"]
    assert parts["One"]["intro"] == "Intro."
    assert parts["One"]["items"] == [{"title": "A", "body": "Text a.\n\n- x"}, {"title": "B", "body": "Text b."}]
    assert parts["Two"] == {"intro": "", "items": [{"title": "C", "body": "c"}]}


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_about_text_has_the_pages_parts_filled_in(framework):
    text = about_text(framework)
    sections = ABOUT["sections"]
    assert list(text) == [sections["usage"], sections["data"]]
    assert text[sections["usage"]]["intro"] == ""
    assert text[sections["usage"]]["items"][0]["title"] == "Region"
    # Every tile in "About the data" has an icon
    assert [i["title"] for i in text[sections["data"]]["items"]] == list(ABOUT["tiles"])
    every = " ".join([p["intro"] for p in text.values()] + [i["body"] for p in text.values() for i in p["items"]])
    assert not re.search(r"\{\w+\}", every)
    assert "<!--" not in every


def test_about_links_fill_in_the_framework():
    assert "bindings for Dash that" in about_links("Dash")[0]["description"]
