test_that("Shiny's autoload of R/ is off, so the app starts", {
  # runApp() on the app folder first sources R/ as plain scripts
  # (shiny::loadSupport()), before app.R loads the package; R/aaa_content.R
  # can only read inst/content.json once it has, so R/_disable_autoload.R
  # turns that step off. Run just that step (building the whole app would
  # run app.R's load_all() again, replacing the namespace other tests mock).
  app_dir <- normalizePath(test_path("..", ".."))
  expect_true(file.exists(file.path(app_dir, "R", "_disable_autoload.R")))
  env <- new.env()
  expect_no_error(shiny::loadSupport(app_dir, renv = env, globalrenv = NULL))
  # Nothing was sourced
  expect_false(exists("content", envir = env, inherits = FALSE))
})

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
