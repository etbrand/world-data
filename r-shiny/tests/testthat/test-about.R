test_that("parse_about() splits about.md into parts and items, as Python's", {
  parts <- parse_about(c(
    "<!-- note", "# not a heading -->", "# One", "", "Intro.", "", "## A", "",
    "Text a.", "", "- x", "", "## B", "Text b.", "# Two", "## C", "c"
  ))
  expect_named(parts, c("One", "Two"))
  expect_equal(parts$One$intro, "Intro.")
  expect_equal(parts$One$items, list(
    list(title = "A", body = "Text a.\n\n- x"),
    list(title = "B", body = "Text b.")
  ))
  expect_equal(parts$Two, list(intro = "", items = list(list(title = "C", body = "c"))))
})

test_that("about_text() has the page's parts, filled in for Shiny", {
  text <- about_text()
  sections <- about_content$sections
  expect_named(text, c(sections$usage, sections$data))
  expect_equal(text[[sections$usage]]$items[[1]]$title, "Region")
  # Every tile in "About the data" has an icon
  expect_equal(
    vapply(text[[sections$data]]$items, `[[`, "", "title"),
    names(about_content$tiles)
  )
  every <- unlist(text)
  expect_false(any(grepl("\\{\\w+\\}", every)))
  country_list <- Find(\(i) i$title == "Country list", text[[sections$usage]]$items)
  expect_match(country_list$body, "Select the button next to a country's name", fixed = TRUE)
})

test_that("the About page's Markdown links open in a new tab", {
  html <- as.character(about_markdown("See [the World Bank](https://data.worldbank.org)."))
  expect_match(html, "<a target=\"_blank\" rel=\"noopener noreferrer\" href=\"https://data.worldbank.org\">", fixed = TRUE)
  expect_match(html, "class=\"about-text\"", fixed = TRUE)
})

test_that("the About panel has every accordion item and tile", {
  html <- as.character(htmltools::renderTags(about_panel())$html)
  for (title in c("Region", "Comparisons", "Missing values", "Countries and territories")) {
    expect_match(html, title, fixed = TRUE)
  }
  expect_match(html, "<strong>World</strong>", fixed = TRUE)
  expect_match(html, "Missing values show as a dash", fixed = TRUE)
  expect_match(html, "bindings for Shiny that", fixed = TRUE)
})
