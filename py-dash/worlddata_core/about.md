<!--
The About page's text, shared by the three apps (see CLAUDE.md). Each "# "
heading is a part of the page and each "## " an item in it: an accordion
item in "Using the app" (the first one starts open), a tile in "About the
data" (its icon is in content.json's about.tiles). Text before a part's
first "## " is its introduction. {framework} is filled in by each app.
Links open in a new tab. Comments like this one aren't shown.
-->

# Using the app

## Region

The region selector at the top right chooses which countries the At a glance, Social indicators, Economic indicators and Comparisons pages show: **World** for every country, or one of the World Bank's seven regions.

The menu shortens one region's name: **Middle East & North Africa** is the World Bank's Middle East, North Africa, Afghanistan & Pakistan region.

## At a glance

Four headline figures for the selected region: how many countries and territories it has, its population, the size of its economy and its life expectancy, each compared with the world. Below them are the Country list table and the Languages word cloud.

A region's GDP and life expectancy are the World Bank's figures for the region as a whole, which include estimates for countries with no figure of their own. Each callout shows the year its data is from.

## Country list

A table with one row per country. Select the button next to a country's name to open its profile, or expand a row for its Wikipedia summary. Use **Table columns** to pick which other details to show. Columns appear in the same order as in that list. Click a column header to sort by it.

## Languages

A word cloud of the region's official languages. The bigger the word, the more countries have that official language. Hover over a word to see how many.

Many countries have more than one official language, and every one counts equally. Languages that are widely spoken but not official aren't included.

## Social indicators

Four World Bank indicators for the countries in the selected region, each shown the way that best answers its question:

- **Life expectancy**: countries ranked by their latest value. For a region with more than 20, the highest and lowest 10, with a dashed line at the median of them all.
- **Internet use**: each country's share around 2000 and now, ranked by the latest. For a region with more than 20, the highest and lowest 10, with a dashed line at the median latest value of them all.
- **Fertility rate**: how many countries fall in each range.
- **Urban population**: the trend since 2000. For a region with up to 10 countries, a line per country (hover to see which), with the median highlighted; for more, the median with a band covering the middle half of countries.

## Countries or regions

When the region is **World**, the Social indicators, Economic indicators and Comparisons pages have a switch between **Countries** and **Regions**. Regions compares the World Bank's seven regions, using the World Bank's own figures for each region and for the world as a whole, which is highlighted. These figures are weighted (for example, by population) and can include estimates for countries with no figure of their own.

A few charts change to suit seven regions: fertility is ranked rather than shown as a histogram, and urban population and inflation show a line for each region.

## Economic indicators

Four more World Bank indicators, about the region's economies:

- **Size of the economy**: a rectangle per country, sized by its GDP in US dollars, labeled with its share of the region's total.
- **Inflation**: the median yearly rise in consumer prices since 2000, with a band covering the middle half of countries. Hover over a year to see the numbers.
- **Economic growth**: real GDP growth for each country and year since 2005, red when the economy shrank and blue when it grew. Countries are ranked by their average yearly growth, compounded over the period; for a region with more than 20, the highest and lowest 10.
- **Unemployment**: countries ranked by their latest unemployment rate (International Labour Organization estimates). For a region with more than 20, the highest and lowest 10, with a dashed line at the median of them all.

## Comparisons

A bubble chart of any two World Bank indicators, one on each axis, with a bubble per country sized by its population. Choose the indicators with **Horizontal axis** and **Vertical axis**; the bubbles move to their new places when you do. Each country shows its most recent value of each indicator.

# About the data

The list of countries and nearly all the numbers come from the [World Bank](https://data.worldbank.org), so the table and every chart cover the same countries. Wikidata adds the details the World Bank doesn't have. None of these services needs an API key, and the app keeps a copy of the country list for a day, so changing the region is instant.

## What the app uses

- Country name and region
- Capital city
- Population (most recent value)
- Area in km²
- Official languages
- Gini index (most recent value)

## Missing values

Not every country has every detail. For example, some territories have no capital or no Gini index.

Missing values show as a dash (—) in the table and are left out of the charts.

## Countries and territories

The list is based on the World Bank's 217 economies, which include territories as well as countries. Regions, names, and status classifications follow the World Bank's data (with some formal names shortened) and do not reflect the views of the developer.
