test_that("regions come from content.json, in its order", {
  expect_equal(world_region, "World")
  expect_equal(names(wb_regions), c("EAS", "ECS", "LCN", "MEA", "NAC", "SAS", "SSF"))
  expect_equal(wb_regions[["MEA"]], "Middle East, North Africa, Afghanistan & Pakistan")
  # The header's select: World, then the regions' short names
  expect_named(region_choices, c("World", "Regions"))
  expect_equal(region_choices$Regions[["Middle East & North Africa"]], "MEA")
})

test_that("{framework} is filled in with this version's framework", {
  expect_match(page_lead("about"), "Carbon Design System to Shiny,", fixed = TRUE)
  expect_no_match(page_lead("about"), "{", fixed = TRUE)
  expect_error(content_page("nope"), "No page with route")
})

test_that("every page in content.json has a nav link and a panel with its heading", {
  html <- as.character(htmltools::renderTags(ui())$html)

  for (page in content$pages) {
    expect_match(html, sprintf('href="#%s"', page$route), fixed = TRUE)
    expect_match(html, sprintf('id="%s"', page$route), fixed = TRUE)
    expect_match(html, htmltools::htmlEscape(page_lead(page$route)), fixed = TRUE)
  }
})
