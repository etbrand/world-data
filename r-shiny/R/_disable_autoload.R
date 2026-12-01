# Turns off Shiny's autoloading of R/ (shiny::loadSupport()): when runApp()
# starts this folder, Shiny would otherwise source every file in R/ as a plain
# script before app.R runs pkgload::load_all(). Outside load_all(),
# system.file() can't find inst/ files, so R/aaa_content.R, which reads
# inst/content.json at load, fails and the app doesn't start. app.R loads the
# package itself. (pkgload ignores this file: its name starts with "_".)
