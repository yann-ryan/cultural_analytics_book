#!/usr/bin/env python3
"""Generate digital-mapping-2.qmd (gradethis exercises) and tests.json for the R test harness."""
import json, os, sys, textwrap

OUT_QMD = sys.argv[1]
OUT_JSON = sys.argv[2]

BASE = "https://raw.githubusercontent.com/yann-ryan/cultural_analytics_book/main/data/"

WM = """worldmap <- ne_countries(scale = 'medium', returnclass = 'sf') |>
  filter(continent != 'Antarctica')"""
WHC = f"""download.file('{BASE}whc_sites.csv', 'whc_sites.csv')
whc_sites <- read_csv('whc_sites.csv', na = '', show_col_types = FALSE)"""
NATCOUNTS = """natural_counts <- whc_sites |>
  filter(category == 'Natural') |>
  separate_rows(iso_codes, sep = ', ') |>
  count(iso_codes, name = 'natural_sites')"""
NATMAP = """natural_map <- worldmap |>
  filter(type != 'Dependency') |>
  left_join(natural_counts, by = c('iso_a2_eh' = 'iso_codes')) |>
  mutate(natural_sites = replace_na(natural_sites, 0))"""
NOBEL = """download.file('https://raw.githubusercontent.com/yann-ryan/infovis_data/main/nobel/laureates_df.csv', 'laureates_df.csv')
laureates <- read_csv('laureates_df.csv', show_col_types = FALSE)"""
MON = f"""download.file('{BASE}nl_monuments_2024.csv', 'nl_monuments_2024.csv')
monuments <- read_csv('nl_monuments_2024.csv', show_col_types = FALSE)"""
PROV = f"""download.file('{BASE}nl_provinces_2023.geojson', 'nl_provinces_2023.geojson')
provinces <- st_read('nl_provinces_2023.geojson', quiet = TRUE)"""
MUN = f"""download.file('{BASE}nl_municipalities_2025.geojson', 'nl_municipalities_2025.geojson')
municipalities <- st_read('nl_municipalities_2025.geojson', quiet = TRUE)"""
FARMS = """farms <- monuments |>
  filter(str_detect(region_code, 'GM'), type_of_monument == 'Farms, mills and businesses')

farms_map <- municipalities |>
  left_join(farms, by = c('statcode' = 'region_code')) |>
  mutate(area_km2 = as.numeric(st_area(st_transform(geometry, 28992))) / 1000000,
         farms_per_km2 = monuments / area_km2)"""

# Helper functions available inside every check
PRELUDE = r"""  .tbl <- function(x) {
    if (inherits(x, 'sf')) x <- sf::st_drop_geometry(x)
    as.data.frame(dplyr::ungroup(x))
  }
  .same_table <- function(res, sol) {
    sol <- .tbl(sol)
    res <- .tbl(res)[names(sol)]
    res <- dplyr::arrange(res, dplyr::across(dplyr::everything()))
    sol <- dplyr::arrange(sol, dplyr::across(dplyr::everything()))
    isTRUE(all.equal(res, sol, check.attributes = FALSE, tolerance = 1e-6))
  }
  .fill <- function(p) {
    for (i in rev(seq_along(p$layers))) {
      l <- p$layers[[i]]
      m <- l$mapping$fill
      if (is.null(m) && isTRUE(l$inherit.aes)) m <- p$mapping$fill
      if (!is.null(m)) {
        d <- l$data
        if (!is.data.frame(d)) d <- p$data
        v <- tryCatch(rlang::eval_tidy(m, d), error = function(e) NULL)
        return(list(var = rlang::as_label(m), data = d, value = v))
      }
    }
    NULL
  }
  .lookup <- function(f, key, keys) {
    if (is.null(f$value) || !key %in% names(f$data)) return(rep(NA, length(keys)))
    f$value[match(keys, f$data[[key]])]
  }
  .is_map <- function(p) inherits(p, 'ggplot') && any(vapply(p$layers, function(l) inherits(l$geom, 'GeomSf'), logical(1)))
  .binned <- function(p) { s <- p$scales$get_scales('fill'); !is.null(s) && inherits(s, 'ScaleBinned') }
  .crs <- function(p) if (inherits(p$coordinates, 'CoordSf')) paste(format(unlist(p$coordinates$crs)), collapse = ' ') else ''
  .labs <- function(p) p$labels
  .void <- function(p) inherits(p$theme$axis.text, 'element_blank')
"""

MAP_BASICS = """  fail_if(!inherits(.result, 'ggplot'), "Your code should draw a map with ggplot().")
  fail_if(!.is_map(.result), "Draw the map with geom_sf().")
  f <- .fill(.result)
  fail_if(is.null(f), "Fill the shapes by a column of the data, inside aes(): aes(fill = ...).")
  fail_if(is.null(f$value), "ggplot can't find the column you filled by. Check its name, and that you've made it with mutate() before ggplot().")
"""

FINISH = """  fail_if(!.binned(.result), "Use a binned colour scale, such as scale_fill_viridis_b(), with breaks that you choose.")
  fail_if(is.null(.labs(.result)$title), "Add a title with labs(title = ...).")
  fail_if(is.null(.labs(.result)$fill) || identical(.labs(.result)$fill, f$var), "Give the legend a clear title, with labs(fill = ...).")
  fail_if(is.null(.labs(.result)$caption), "Add a caption, with labs(caption = ...), giving the source of the data.")
  fail_if(!.void(.result), "Remove the background, grid and axis labels with theme_void().")
"""


def check(body):
    return "gradethis::grade_this({\n" + PRELUDE + body + "})"


EX = []
_N = """laureate_counts <- laureates |> count(iso_birth_country_now, name = 'laureates')
nobel_map <- worldmap |> filter(type != 'Dependency') |> left_join(laureate_counts, by = c('iso_a3_eh' = 'iso_birth_country_now')) |> mutate(laureates = replace_na(laureates, 0)"""
NOBEL_W1 = _N + """)
ggplot() + geom_sf(data = nobel_map, aes(fill = laureates)) + scale_fill_viridis_b()"""
NOBEL_W2 = _N + """, per_million = laureates / pop_est * 1000000)
ggplot() + geom_sf(data = nobel_map, aes(fill = per_million)) + scale_fill_viridis_b()"""

EX.append(dict(
    id=1, title="Count the natural sites",
    text="""Make a table with **one row per country code**, and the number of **Natural** sites (`category == 'Natural'`) in each, in a column called `natural_sites`. Sites that cross borders should count once for each country they're in.

There's very little code to start with this week: look back at [Choropleth maps](https://yann-ryan.github.io/cultural_analytics_book/46_choropleth.html#step-4-summarise-your-data) if you need to.""",
    setup=[WHC], starter="whc_sites |>\n  ",
    hint="Three steps: `filter()` the natural sites, split the codes with `separate_rows(iso_codes, sep = ', ')`, then `count()` the codes, with `name = 'natural_sites'`.",
    solution=NATCOUNTS.split("<- ", 1)[1],
    check=check("""  fail_if(!is.data.frame(.result), "Your code should give a table.")
  fail_if(!all(c('iso_codes', 'natural_sites') %in% names(.result)), "Your table should have two columns: iso_codes and natural_sites. Use count(iso_codes, name = 'natural_sites').")
  fail_if(nrow(.result) == 105, "Nearly: but the sites that cross borders are counted under codes like 'BY, PL'. Split them with separate_rows() before you count.")
  fail_if(nrow(.result) != 111, paste0("Your table has ", nrow(.result), " rows, but 111 countries have natural sites. Did you keep only the Natural sites?"))
  pass_if(.same_table(.result, .solution), "Correct: 111 countries have at least one natural site. China has the most (15), then the USA (13) and Australia (12).")
  fail("The table has the right shape, but some of the numbers are different. Compare your steps with the hint.")
"""),
    wrong=["whc_sites |> filter(category == 'Natural') |> count(iso_codes, name = 'natural_sites')",
           "whc_sites |> separate_rows(iso_codes, sep = ', ') |> count(iso_codes, name = 'natural_sites')"],
    right=["whc_sites |> separate_rows(iso_codes, sep = ', ') |> filter(category == 'Natural') |> count(iso_codes, name = 'natural_sites') |> arrange(desc(natural_sites))"],
))

EX.append(dict(
    id=2, title="Why not join on names?",
    text="""The chapter says it's safer to join on codes than on country names. How much safer?

Count the sites that are in **a single country** (`transboundary == FALSE`) by the country's name, in the column `states`, with the count in a column called `sites`. Then keep only the names that **don't** appear in the map's `name` column, `worldmap$name`. These are the countries that would be lost in a join on names.""",
    setup=[WM, WHC], starter="",
    hint="`count(states, name = 'sites')`, then `filter(!states %in% worldmap$name)`. The `!` means 'not'.",
    solution="""whc_sites |>
  filter(transboundary == FALSE) |>
  count(states, name = 'sites') |>
  filter(!states %in% worldmap$name)""",
    check=check("""  fail_if(!is.data.frame(.result), "Your code should give a table.")
  fail_if(!all(c('states', 'sites') %in% names(.result)), "Your table should have two columns: states and sites.")
  fail_if(nrow(.result) > 100, "Keep only the names that are not in worldmap$name: filter(!states %in% worldmap$name).")
  pass_if(.same_table(.result, .solution), "Correct. 27 countries, with 200 sites between them (one in six), wouldn't match: 'Viet Nam' and 'Vietnam', 'Türkiye' and 'Turkey', 'Netherlands (Kingdom of the)' and 'Netherlands'. And none of them would give an error: they'd just be grey on the map.")
  fail("Not quite. Did you keep only the sites with transboundary == FALSE, and use ! to keep the names that are not in the map?")
"""),
    wrong=["whc_sites |> count(states, name = 'sites') |> filter(!states %in% worldmap$name)",
           "whc_sites |> filter(transboundary == FALSE) |> count(states, name = 'sites') |> filter(states %in% worldmap$name)"],
    right=[],
))

EX.append(dict(
    id=3, title="Join, and fix the join",
    text="""`natural_counts` is the table from exercise 1. Join it to the world map, so that:

-   the result is still a **map** (an sf object), with every country in it
-   the 'Dependency' territories, which share their country's code, are removed
-   countries without natural sites have `0`, not `NA`

Your code should end with the joined map, so that it's printed.""",
    setup=[WM, WHC, NATCOUNTS], starter="",
    hint="`worldmap |> filter(...) |> left_join(natural_counts, by = c('iso_a2_eh' = 'iso_codes')) |> mutate(natural_sites = replace_na(natural_sites, 0))`",
    solution=NATMAP.split("<- ", 1)[1],
    check=check("""  fail_if(!is.data.frame(.result), "Your code should end with the joined map.")
  fail_if(!inherits(.result, 'sf'), "The result isn't a map any more. Put the map on the left: worldmap |> left_join(natural_counts, ...).")
  fail_if(!'natural_sites' %in% names(.result), "The result has no natural_sites column. Did you join natural_counts?")
  fail_if(nrow(.result) > nrow(.solution), "There are still some 'Dependency' territories in the map: filter(type != 'Dependency').")
  fail_if(nrow(.result) < nrow(.solution), "Some countries have gone. Keep every country, apart from the Dependencies: is the map on the left of left_join()?")
  fail_if(anyNA(.result$natural_sites), "Countries without natural sites are NA. Replace them with 0, with replace_na().")
  pass_if(.same_table(.result[c('name', 'natural_sites')], .solution[c('name', 'natural_sites')]), "Correct. 213 countries, 102 of them with no natural sites.")
  fail("Not quite: some numbers are different. Did you join by c('iso_a2_eh' = 'iso_codes')?")
"""),
    wrong=["natural_counts |> left_join(worldmap, by = c('iso_codes' = 'iso_a2_eh'))",
           "worldmap |> left_join(natural_counts, by = c('iso_a2_eh' = 'iso_codes')) |> mutate(natural_sites = replace_na(natural_sites, 0))",
           "worldmap |> filter(type != 'Dependency') |> left_join(natural_counts, by = c('iso_a2_eh' = 'iso_codes'))"],
    right=[],
))

EX.append(dict(
    id=4, title="Map the natural sites",
    text="""`natural_map` is the joined map from exercise 3. Make a finished map of it, with:

-   each country filled by `natural_sites`, with thin borders
-   a **binned** colour scale, with breaks you choose, and the countries with the most sites the darkest
-   the Equal Earth projection
-   a title, a clear legend title, and a caption with the source (UNESCO)
-   `theme_void()`

This one is checked by looking at the map you make, so there's no single right answer.""",
    setup=[WM, WHC, NATCOUNTS, NATMAP], starter="",
    hint="Start from the map at the end of step 6 in the chapter, with `scale_fill_viridis_b(breaks = c(...), direction = -1)` and `coord_sf(crs = '+proj=eqearth')`.",
    solution="""ggplot() +
  geom_sf(data = natural_map, aes(fill = natural_sites), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(1, 3, 5, 10), direction = -1) +
  coord_sf(crs = '+proj=eqearth') +
  labs(title = 'Where are the natural World Heritage sites?',
       subtitle = 'Number of natural UNESCO World Heritage sites in each country',
       fill = 'Natural sites',
       caption = 'Data: UNESCO (CC BY-SA 4.0), Natural Earth') +
  theme_void()""",
    check=check(MAP_BASICS + """  fail_if(f$var != 'natural_sites', "Fill the countries by natural_sites.")
  fail_if(!grepl('eqearth', .crs(.result)), "Use the Equal Earth projection: coord_sf(crs = '+proj=eqearth').")
""" + FINISH + """  pass("Well done. Look at your map: big countries like China, Russia, the USA, Canada and Australia stand out. Is that because they have more nature worth protecting, or more room for it? The next exercises normalise.")
"""),
    wrong=["ggplot() + geom_sf(data = natural_map, aes(fill = natural_sites)) + scale_fill_viridis_c() + coord_sf(crs = '+proj=eqearth') + labs(title = 'x', fill = 'Sites', caption = 'UNESCO') + theme_void()",
           "ggplot() + geom_sf(data = natural_map, aes(fill = natural_sites)) + scale_fill_viridis_b() + coord_sf(crs = '+proj=eqearth') + labs(title = 'x', caption = 'UNESCO') + theme_void()",
           "ggplot() + geom_sf(data = natural_map, aes(fill = natural_sites)) + scale_fill_viridis_b() + labs(title = 'x', fill = 'Sites', caption = 'UNESCO') + theme_void()"],
    right=["natural_map |> ggplot(aes(fill = natural_sites)) + geom_sf(colour = 'grey90') + scale_fill_fermenter(palette = 'YlGn', direction = 1, breaks = c(2, 5, 10)) + coord_sf(crs = '+proj=eqearth') + labs(title = 'x', fill = 'Sites', caption = 'UNESCO') + theme_void()"],
))

EX.append(dict(
    id=5, title="Cultural sites in Europe",
    text="""Now all the steps on your own. Make a map of the number of **Cultural** sites (`category == 'Cultural'`) in each country of Europe:

-   count, join, and fix the join as in exercises 1-3
-   use the projection with the EPSG code 3035, and zoom in on Europe, as in the [projections chapter](https://yann-ryan.github.io/cultural_analytics_book/44_projections.html#projections-for-smaller-areas) (remember `default_crs`)
-   fill by the number of sites; any colour scale you like

Which countries stand out? Does that surprise you?""",
    setup=[WM, WHC], starter="",
    hint="`coord_sf(crs = 3035, default_crs = 4326, xlim = c(-25, 45), ylim = c(34, 72))` zooms in using longitude and latitude, but draws the map in EPSG 3035.",
    solution="""cultural_counts <- whc_sites |>
  filter(category == 'Cultural') |>
  separate_rows(iso_codes, sep = ', ') |>
  count(iso_codes, name = 'cultural_sites')

cultural_map <- worldmap |>
  filter(type != 'Dependency') |>
  left_join(cultural_counts, by = c('iso_a2_eh' = 'iso_codes')) |>
  mutate(cultural_sites = replace_na(cultural_sites, 0))

ggplot() +
  geom_sf(data = cultural_map, aes(fill = cultural_sites), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(5, 10, 20, 40), direction = -1) +
  coord_sf(crs = 3035, default_crs = 4326, xlim = c(-25, 45), ylim = c(34, 72)) +
  theme_void()""",
    check=check(MAP_BASICS + """  keys <- c('Italy', 'France', 'Germany', 'Spain', 'Poland')
  got <- .lookup(f, 'name', keys)
  want <- .lookup(.fill(.solution), 'name', keys)
  fail_if(anyNA(got), "Some of the big European countries have no value. Is the map on the left of the join, and did you join on iso_a2_eh?")
  fail_if(all(got > want), "The numbers are too high: count only the Cultural sites.")
  fail_if(all(got < want), "The numbers are too low: did you split the cross-border sites with separate_rows() before counting?")
  fail_if(!isTRUE(all.equal(as.numeric(got), as.numeric(want))), "Some of the numbers are different from the model answer. Check your count against exercise 1.")
  fail_if(!grepl('3035', .crs(.result)), "Use the projection with the EPSG code 3035: coord_sf(crs = 3035, ...).")
  fail_if(is.null(.result$coordinates$limits$x), "Zoom in on Europe with xlim and ylim in coord_sf().")
  pass("Correct. Italy (56 cultural sites), Germany and France have the most. Europe and North America have almost half of all the sites on the list: what does that say about who has decided what counts as 'world heritage'?")
"""),
    wrong=[],
    right=[],
))

EX.append(dict(
    id=6, title="Sites in danger",
    text="""58 sites are on UNESCO's List of World Heritage in Danger (`danger == TRUE`). Make a table with one row per country code, and these columns:

-   `sites`: the total number of sites in that country
-   `in_danger`: how many of them are in danger
-   `pct_danger`: the percentage of its sites that are in danger

Count cross-border sites for each of their countries.

Then think: a map of `in_danger` and a map of `pct_danger` would tell different stories. Which would you use, and what's misleading about a country with 100%?""",
    setup=[WHC], starter="",
    hint="After `separate_rows()`, `group_by(iso_codes)` and `summarise(sites = n(), in_danger = sum(danger))`. `sum()` of TRUE/FALSE values counts the TRUEs. Then `mutate()` the percentage.",
    solution="""whc_sites |>
  separate_rows(iso_codes, sep = ', ') |>
  group_by(iso_codes) |>
  summarise(sites = n(), in_danger = sum(danger)) |>
  mutate(pct_danger = in_danger / sites * 100)""",
    check=check("""  fail_if(!is.data.frame(.result), "Your code should give a table.")
  miss <- setdiff(c('iso_codes', 'sites', 'in_danger', 'pct_danger'), names(.result))
  fail_if(length(miss) > 0, paste0("Your table is missing the column ", miss[1], "."))
  fail_if(nrow(.result) != nrow(.solution), "There should be one row per country code. Did you split the cross-border sites with separate_rows(), then group_by(iso_codes)?")
  fail_if(isTRUE(all.equal(sort(.result$pct_danger), sort(.solution$pct_danger / 100))), "Nearly: multiply by 100 to make it a percentage.")
  pass_if(.same_table(.result, .solution), "Correct. Syria has 6 sites, all in danger; Libya and Yemen 4 out of 5. But Afghanistan, South Sudan and Guinea are also 100%, with only one or two sites each: a percentage of a very small number can look dramatic. And one site has no country code at all: the Old City of Jerusalem, proposed by Jordan.")
  fail("Not quite. Check that sites counts all the sites, and in_danger only those where danger is TRUE.")
"""),
    wrong=["whc_sites |> group_by(iso_codes) |> summarise(sites = n(), in_danger = sum(danger)) |> mutate(pct_danger = in_danger / sites * 100)",
           "whc_sites |> separate_rows(iso_codes, sep = ', ') |> group_by(iso_codes) |> summarise(sites = n(), in_danger = sum(danger)) |> mutate(pct_danger = in_danger / sites)"],
    right=["whc_sites |> separate_rows(iso_codes, sep = ', ') |> group_by(iso_codes) |> summarise(in_danger = sum(danger == TRUE), sites = n()) |> mutate(pct_danger = 100 * in_danger / sites) |> arrange(desc(pct_danger))"],
))

EX.append(dict(
    id=7, title="Nobel laureates per million people",
    text="""`laureates` is the Nobel Prize data from earlier in the course: one row per prize. The column `iso_birth_country_now` has the *three-letter* ISO code of the country where each laureate was born (as it is now), and the matching column in the map is `iso_a3_eh`.

Make a map of the number of laureates born in each country **per million people** (`pop_est`):

-   countries with no laureates should have 0
-   leave out countries with under one million people (set them to `NA`), and draw them in light grey with `na.value =`
-   a binned colour scale

Is per million people the right thing to divide by? What else could you use?""",
    setup=[WM, NOBEL], starter="",
    hint="Count `iso_birth_country_now`, join it to `worldmap` (without the Dependencies), `replace_na()`, then in `mutate()`: `per_million = laureates / pop_est * 1000000`, and `if_else(pop_est >= 1000000, per_million, NA)`.",
    solution="""laureate_counts <- laureates |>
  count(iso_birth_country_now, name = 'laureates')

nobel_map <- worldmap |>
  filter(type != 'Dependency') |>
  left_join(laureate_counts, by = c('iso_a3_eh' = 'iso_birth_country_now')) |>
  mutate(laureates = replace_na(laureates, 0),
         per_million = laureates / pop_est * 1000000,
         per_million = if_else(pop_est >= 1000000, per_million, NA))

ggplot() +
  geom_sf(data = nobel_map, aes(fill = per_million), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(0.1, 0.5, 1, 2), direction = -1, na.value = 'grey85') +
  coord_sf(crs = '+proj=eqearth') +
  theme_void()""",
    check=check(MAP_BASICS + """  keys <- c('United States of America', 'Sweden', 'United Kingdom', 'India', 'Germany')
  got <- as.numeric(.lookup(f, 'name', keys))
  want <- as.numeric(.lookup(.fill(.solution), 'name', keys))
  fail_if(anyNA(got), "Some countries with laureates have no value. Is the map on the left of the join, and did you join by c('iso_a3_eh' = 'iso_birth_country_now')?")
  fail_if(any(got > 50), "These look like counts, not counts per million people. Divide by pop_est, and multiply by 1000000.")
  fail_if(!isTRUE(all.equal(got, want, tolerance = 1e-4)), "Some of the values are different from the model answer. per_million should be laureates / pop_est * 1000000.")
  mc <- .lookup(f, 'name', 'Monaco')
  fail_if(isTRUE(!is.na(mc)), "Set the countries with fewer than one million people to NA, with if_else(pop_est >= 1000000, ..., NA).")
  fail_if(!.binned(.result), "Use a binned colour scale, such as scale_fill_viridis_b().")
  pass("Correct. Sweden (about 3 per million), Norway, Denmark, Switzerland and Austria are the darkest, while the USA, with by far the most laureates, has fewer than one per million. But the prizes are awarded by Swedish and Norwegian committees, and many laureates were born in one country and worked in another: what would a map of where they worked look like?")
"""),
    wrong=[NOBEL_W1, NOBEL_W2],
    right=[],
))

EX.append(dict(
    id=8, title="Read a map file",
    text="""The starting code downloads a map of the 12 Dutch provinces, as a GeoJSON file. It's already in your working directory, like a file you've downloaded yourself.

1.  Read it into R with `st_read()`, and call it `provinces`. Look at it: what's the column of codes?
2.  Make a map of the provinces, filled by the **total** number of national monuments in each (`monuments`, with `type_of_monument == 'Listed monuments total'`), joining on the **codes**.

The last thing your code does should be the map.""",
    setup=[MON],
    starter="""download.file('BASEnl_provinces_2023.geojson', 'nl_provinces_2023.geojson')

""".replace('BASE', BASE),
    hint="`provinces <- st_read('nl_provinces_2023.geojson')`. Province codes in `monuments` start with `'PV'`: `filter(str_detect(region_code, 'PV'), ...)`. Then `left_join(..., by = c('statcode' = 'region_code'))`, with `provinces` on the left.",
    solution="""download.file('BASEnl_provinces_2023.geojson', 'nl_provinces_2023.geojson')
provinces <- st_read('nl_provinces_2023.geojson')

monuments_provinces <- monuments |>
  filter(str_detect(region_code, 'PV'), type_of_monument == 'Listed monuments total')

provinces |>
  left_join(monuments_provinces, by = c('statcode' = 'region_code')) |>
  ggplot() +
  geom_sf(aes(fill = monuments), colour = 'white') +
  theme_void()""".replace('BASE', BASE),
    check=check(MAP_BASICS + """  fail_if(!inherits(f$data, 'sf'), "The data isn't a map: put provinces on the left of left_join().")
  fail_if(nrow(f$data) != 12, paste0("There should be 12 provinces, but your map has ", nrow(f$data), " shapes. Filter the monuments to the provinces ('PV') and the total, before you join."))
  fail_if(all(is.na(f$value)), "Nothing matched. Join on the codes: c('statcode' = 'region_code').")
  pass_if(isTRUE(all.equal(sort(as.numeric(f$value)), sort(as.numeric(.fill(.solution)$value)))), "Correct. Noord-Holland has the most (14,060), Flevoland the fewest (109): most of it was still under water until the 1950s and 60s.")
  fail("Not quite: the values are different from the model answer. Fill by monuments, for the type 'Listed monuments total'.")
"""),
    wrong=["download.file('BASEnl_provinces_2023.geojson', 'nl_provinces_2023.geojson')\nprovinces <- st_read('nl_provinces_2023.geojson')\nprovinces |> left_join(monuments, by = c('statcode' = 'region_code')) |> ggplot() + geom_sf(aes(fill = monuments))".replace('BASE', BASE)],
    right=[],
))

EX.append(dict(
    id=9, title="Make the name join work",
    text="""This code tries to join the total number of national monuments to the Dutch provinces **by name**, but every value is `NA`.

**Without using the codes**, make the join work: change the `region` column of `monuments_provinces` so that the names match the map. Your code should end with the joined map.""",
    setup=[MON, PROV],
    starter="""monuments_provinces <- monuments |>
  filter(str_detect(region_code, 'PV'), type_of_monument == 'Listed monuments total')

provinces |>
  left_join(monuments_provinces, by = c('statnaam' = 'region'))""",
    hint="Remove the ' (PV)' with `mutate(region = str_remove(region, ...))`. But careful: brackets are special characters in a regular expression. Put two backslashes in front of each: `' \\\\(PV\\\\)'`.",
    solution="""monuments_provinces <- monuments |>
  filter(str_detect(region_code, 'PV'), type_of_monument == 'Listed monuments total') |>
  mutate(region = str_remove(region, ' \\\\(PV\\\\)'))

provinces |>
  left_join(monuments_provinces, by = c('statnaam' = 'region'))""",
    check=check("""  fail_if(!inherits(.result, 'sf'), "Your code should end with the joined map, with provinces on the left.")
  fail_if(!'monuments' %in% names(.result), "The result has no monuments column: did you join monuments_provinces?")
  fail_if(nrow(.result) != 12, "There should be 12 provinces. Did you filter the monuments to the provinces and the total?")
  fail_if(all(is.na(.result$monuments)), "Still nothing matches. If you used str_remove(region, ' (PV)'), the brackets are the problem: in a regular expression they're special characters. Try ' \\\\\\\\(PV\\\\\\\\)'.")
  fail_if(anyNA(.result$monuments), "Some provinces still don't match. Look at the names in both: provinces$statnaam and monuments_provinces$region.")
  pass_if(.same_table(.result[c('statnaam', 'monuments')], .solution[c('statnaam', 'monuments')]), "Correct. It works here, but only because the names match exactly once ' (PV)' is gone, including the â in Fryslân. With codes you don't have to hope.")
  fail("Not quite: some numbers are different.")
"""),
    wrong=["monuments_provinces <- monuments |> filter(str_detect(region_code, 'PV'), type_of_monument == 'Listed monuments total') |> mutate(region = str_remove(region, ' (PV)'))\nprovinces |> left_join(monuments_provinces, by = c('statnaam' = 'region'))"],
    right=["monuments_provinces <- monuments |> filter(str_detect(region_code, 'PV'), type_of_monument == 'Listed monuments total') |> mutate(region = str_remove(region, fixed(' (PV)')))\nprovinces |> left_join(monuments_provinces, by = c('statnaam' = 'region'))"],
))

EX.append(dict(
    id=10, title="Farms and mills per square kilometre",
    text="""Make a map dataset of the Dutch municipalities with a column `farms_per_km2`: the number of national monuments of the type `'Farms, mills and businesses'` per square kilometre. Your code should end with the map dataset.

The monuments data uses the municipal boundaries of 2025 (*indeling 2025*), so `municipalities` is the map of 2025. What would happen if you joined it to a map from 2020?

To measure the area of each municipality in km², use this inside `mutate()` (it's explained in the exercises at the end of [Finding and reading map files](https://yann-ryan.github.io/cultural_analytics_book/47_map-files.html#exercises)):

``` r
area_km2 = as.numeric(st_area(st_transform(geometry, 28992))) / 1000000
```""",
    setup=[MON, MUN], starter="",
    hint="Filter `monuments` to the municipalities (`'GM'`) and the type, join it to `municipalities` by code, then `mutate()` the area and `farms_per_km2 = monuments / area_km2`.",
    solution=FARMS.split("farms_map <- ", 1)[0] + FARMS.split("farms_map <- ", 1)[1],
    check=check("""  fail_if(!inherits(.result, 'sf'), "Your code should end with the joined map, with municipalities on the left.")
  fail_if(!'farms_per_km2' %in% names(.result), "Make a column called farms_per_km2.")
  fail_if(nrow(.result) != 342, paste0("There should be 342 municipalities, but there are ", nrow(.result), ". Did you filter the monuments to the municipalities ('GM') and one type?"))
  fail_if(sum(is.na(.result$farms_per_km2)) == 3, "Three municipalities are NA: did you join by name? The Hague, Groningen and Utrecht are called '... (municipality)' in the CBS data. Join on the codes.")
  fail_if(anyNA(.result$farms_per_km2), "Some municipalities are NA. Join on the codes: c('statcode' = 'region_code').")
  pass_if(.same_table(.result[c('statcode', 'farms_per_km2')], .solution[c('statcode', 'farms_per_km2')]), "Correct. The median municipality has about 0.25 per km², or one every 4 km².")
  fail("Not quite: some numbers are different. Check the type of monument, and that you divided by the area.")
"""),
    wrong=[],
    right=[],
))

EX.append(dict(
    id=11, title="Map the farms and mills",
    text="""`farms_map` is ready, with the column `farms_per_km2` from exercise 10. Make a finished map of it, with a **binned** colour scale with breaks you choose, a title, legend title and caption (the data is from CBS), and `theme_void()`.

A few municipalities have far more than the rest. Use `summary(farms_map$farms_per_km2)` or `arrange()` to choose your breaks, so that the differences between ordinary municipalities show up. Where are the farms and mills, and why might some small municipalities near cities come out on top?""",
    setup=[MON, MUN, FARMS], starter="",
    hint="Start from the municipality map in the chapter. Breaks something like `c(0.1, 0.25, 0.5, 1, 2)`.",
    solution="""ggplot() +
  geom_sf(data = farms_map, aes(fill = farms_per_km2), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(0.1, 0.25, 0.5, 1, 2), direction = -1) +
  labs(title = 'Farms and mills are protected in the east and south',
       subtitle = 'National monuments of the type farms, mills and businesses, per km², 2024',
       fill = 'Per km²',
       caption = 'Data: CBS (CC BY 4.0). Boundaries: CBS, via cartomap') +
  theme_void()""",
    check=check(MAP_BASICS + """  fail_if(f$var != 'farms_per_km2', "Fill the municipalities by farms_per_km2.")
""" + FINISH + """  pass("Well done. Small municipalities with an old village core (Blaricum, Vaals, Schiedam with its windmills) top the list: dividing by area favours small places. South Limburg stands out; the new land of Flevoland has almost none (19 in the whole province), because it's younger than nearly every monument.")
"""),
    wrong=[],
    right=[],
))

EX.append(dict(
    id=12, title="Find the bugs",
    text="""This code should draw the total number of national monuments in each Dutch municipality, with a binned colour scale. It has **three** bugs. Run it, read the error, fix one bug, and run it again.""",
    setup=[MON, MUN],
    starter="""monuments_total <- monuments |>
  filter(str_detect(region_code, 'GM'), type_of_monument == 'Listed monuments total')

monuments_total |>
  left_join(municipalities, by = c('region' = 'statnaam')) |>
  ggplot() +
  geom_sf(aes(fill = monuments), colour = 'white', linewidth = 0.1) +
  scale_colour_viridis_b(breaks = c(50, 100, 250, 500, 1000, 2500), direction = -1) +
  theme_void()""",
    hint="(1) Which side of `left_join()` should the map be on? (2) Once it draws, three big cities are grey: why? (3) Which aesthetic is the colour scale for?",
    solution="""monuments_total <- monuments |>
  filter(str_detect(region_code, 'GM'), type_of_monument == 'Listed monuments total')

municipalities |>
  left_join(monuments_total, by = c('statcode' = 'region_code')) |>
  ggplot() +
  geom_sf(aes(fill = monuments), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(50, 100, 250, 500, 1000, 2500), direction = -1) +
  theme_void()""",
    check=check(MAP_BASICS + """  fail_if(!inherits(f$data, 'sf'), "The data isn't a map: put municipalities on the left of left_join().")
  fail_if(sum(is.na(f$value)) > 0, "Some municipalities are grey (NA): The Hague, Groningen and Utrecht are called '... (municipality)' in the CBS data. Join on the codes instead of the names.")
  fail_if(!.binned(.result), "The colour scale isn't working: scale_colour_ changes the borders. The municipalities are filled, so use scale_fill_viridis_b().")
  pass_if(isTRUE(all.equal(sort(f$value), sort(.fill(.solution)$value))), "All three fixed: the map on the left, a join on codes, and a fill scale for a fill aesthetic.")
  fail("It draws, but the numbers are different from the model answer. Did you keep the filter as it was?")
"""),
    wrong=["monuments_total <- monuments |> filter(str_detect(region_code, 'GM'), type_of_monument == 'Listed monuments total')\nmunicipalities |> left_join(monuments_total, by = c('statnaam' = 'region')) |> ggplot() + geom_sf(aes(fill = monuments)) + scale_fill_viridis_b() + theme_void()",
           "monuments_total <- monuments |> filter(str_detect(region_code, 'GM'), type_of_monument == 'Listed monuments total')\nmunicipalities |> left_join(monuments_total, by = c('statcode' = 'region_code')) |> ggplot() + geom_sf(aes(fill = monuments)) + scale_colour_viridis_b() + theme_void()"],
    right=[],
))


# ---------------------------------------------------------------- revisions (v2)
EX = [e for e in EX if e['id'] != 2]
for e in EX:
    if e['id'] > 2:
        e['id'] -= 1
    e.setdefault('checknote', '')

UPD = {
1: dict(text="""Make a table with **one row per country code**, and the number of **Natural** sites (`category == 'Natural'`) in each, in a column called `natural_sites`.

Sites that cross borders have several codes in one cell, such as `'BY, PL'`. To count them for each country they're in, split them into one row per country with:

``` r
separate_rows(iso_codes, sep = ', ')
```""",
        hint="Filter, then split, then count."),
2: dict(text="""Join your table from exercise 1, saved as `natural_counts`, to the world map, so that:

-   the result is still a **map**, with every country in it
-   the 'Dependency' territories are removed, because they share their country's code and would get its sites: `filter(type != 'Dependency')`
-   countries without natural sites have `0`, not `NA`. Inside `mutate()`, `replace_na(natural_sites, 0)` replaces the `NA` values in a column with 0

Save the result as `natural_map`.""",
        checknote="Your code should end with the joined map, so that it's printed.",
        hint="Which side of `left_join()` should the map be on?"),
3: dict(text="""Make a finished map of `natural_map`, with:

-   each country filled by `natural_sites`, with thin borders
-   a **binned** colour scale, with breaks you choose: `scale_fill_viridis_b(breaks = c(...))`. Add `direction = -1` to make the highest values the darkest
-   the Equal Earth projection
-   a title, a clear legend title, and a caption with the source (UNESCO)
-   `theme_void()`""",
        checknote="This one is checked by looking at the map you make, so there's no single right answer.",
        hint="Look at the range of `natural_sites` before you choose the breaks."),
4: dict(text="""Now all the steps on your own. Make a map of the number of **Cultural** sites (`category == 'Cultural'`) in each country of Europe:

-   count, join, and fix the join, as in exercises 1 and 2
-   use the projection with the EPSG code 3035, zoomed in on Europe. To give the limits in longitude and latitude while drawing the map in EPSG 3035, add `default_crs = 4326`: `coord_sf(crs = 3035, default_crs = 4326, xlim = c(-25, 45), ylim = c(34, 72))`
-   fill by the number of sites, with any colour scale you like

Which countries stand out? Does that surprise you?""",
        hint="Exercises 1 and 2, with a different filter."),
5: dict(text="""58 sites are on UNESCO's List of World Heritage in Danger (`danger == TRUE`). Make a table with one row per country code, and these columns:

-   `sites`: the total number of sites in that country
-   `in_danger`: how many of them are in danger. `sum()` of a TRUE/FALSE column counts the TRUEs: `sum(danger)`
-   `pct_danger`: the percentage of its sites that are in danger

Count cross-border sites for each of their countries.

Then think: a map of `in_danger` and a map of `pct_danger` would tell different stories. Which would you use, and what's misleading about a country with 100%?""",
        hint="`group_by()` the code, then `summarise()`, then `mutate()`."),
6: dict(text="""`laureates` is the Nobel Prize data from earlier in the course: one row per prize. The column `iso_birth_country_now` has the *three-letter* ISO code of the country where each laureate was born (as it is now), and the matching column in the map is `iso_a3_eh`.

Make a map of the number of laureates born in each country **per million people** (`pop_est`):

-   countries with no laureates should have 0
-   leave out countries with under one million people. Inside `mutate()`, `if_else(pop_est >= 1000000, per_million, NA)` sets them to `NA`. Draw them in light grey by adding `na.value = 'grey85'` to the colour scale
-   a binned colour scale

Is per million people the right thing to divide by? What else could you use?""",
        hint="The same steps as exercises 1 and 2, but joining on three-letter codes."),
7: dict(text="""The file `nl_provinces_2023.geojson` is a map of the 12 Dutch provinces. It's already downloaded into your working directory.

1.  Read it into R with `st_read('nl_provinces_2023.geojson')`, and save it as `provinces`. Look at it: which column has the codes?
2.  Make a map of the provinces, filled by the **total** number of national monuments in each (`monuments`, with `type_of_monument == 'Listed monuments total'`), joining on the **codes**. The province codes in `monuments` start with `'PV'`: keep them with `filter(str_detect(region_code, 'PV'))`.""",
        checknote="The last thing your code does should be the map.",
        hint="The codes are `statcode` in the map and `region_code` in the data.",
        setup=[MON, "download.file('" + BASE + "nl_provinces_2023.geojson', 'nl_provinces_2023.geojson')"],
        starter=""),
8: dict(text="""This code tries to join the total number of national monuments to the Dutch provinces **by name**, but every value is `NA`.

**Without using the codes**, make the join work, by changing the `region` column of `monuments_provinces` so that the names match the map.

`str_remove(region, pattern)` removes the text that matches a pattern. Careful: brackets are special characters in a pattern, so write them as `\\(` and `\\)`.""",
        checknote="Your code should end with the joined map.",
        hint="Use `mutate()` before the join."),
9: dict(text="""Make a map dataset of the Dutch municipalities with a column `farms_per_km2`: the number of national monuments of the type `'Farms, mills and businesses'` per square kilometre. Save it as `farms_map`.

To measure the area of each municipality in km², use this inside `mutate()`:

``` r
area_km2 = as.numeric(st_area(st_transform(geometry, 28992))) / 1000000
```

The monuments data uses the municipal boundaries of 2025 (*indeling 2025*), so `municipalities` is the map of 2025. What would happen if you joined it to a map from 2020?""",
        checknote="Your code should end with the map dataset.",
        hint="Municipality codes start with `'GM'`."),
10: dict(text="""Make a finished map of `farms_map` from exercise 9, with a **binned** colour scale with breaks you choose, a title, legend title and caption (the data is from CBS), and `theme_void()`.

A few municipalities have far more than the rest. Look at `summary(farms_map$farms_per_km2)` before you choose your breaks, so that the differences between ordinary municipalities show up. Where are the farms and mills, and why might some small municipalities come out on top?""",
        hint="Bins that get wider as the numbers grow."),
11: dict(hint="Fix one bug at a time, and read the error message each time."),
}
for e in EX:
    e.update(UPD.get(e['id'], {}))

# the solution for exercise 7 no longer downloads the file
for e in EX:
    if e['id'] == 7:
        e['solution'] = "\n".join(l for l in e['solution'].splitlines() if not l.startswith('download.file'))

# ---------------------------------------------------------------- write qmd
head = """---
title: "Digital Mapping 2: Practice Exercises"
subtitle: "joining data to maps, checking joins, binned scales, normalising, and map files"
format: live-html
webr:
  packages: ['dplyr', 'tidyr', 'readr', 'stringr', 'ggplot2', 'sf', 'rnaturalearth', 'rnaturalearthdata']
  cell-options:
    persist: true
---

{{< include ./_extensions/r-wasm/live/_knitr.qmd >}}
{{< include ./_extensions/r-wasm/live/_gradethis.qmd >}}

These exercises practise the *Digital Mapping 2* part of the course book: [Choropleth maps](https://yann-ryan.github.io/cultural_analytics_book/46_choropleth.html) and [Finding and reading map files](https://yann-ryan.github.io/cultural_analytics_book/47_map-files.html).

They're **harder** than the earlier practice exercises, and most start with an empty box: you write the code yourself, as you will for Report 2. Look back at the chapters as much as you like.

Because there's more than one right way to write each answer, your code isn't compared to a model answer. Instead, the checker looks at your **result**: the table your code makes, or what your map actually draws (which column the fill comes from, the values in it, the scale, the projection and the labels). So the last thing your code does should be the table or the map.

The data is the same as in the chapters: `whc_sites` (the UNESCO World Heritage List), `worldmap` (Natural Earth, without Antarctica), and the Dutch `provinces`, `municipalities` and `monuments`. It takes a few seconds to load the first time.

"""

parts = {1: "## World Heritage sites\n\n", 7: "## The Netherlands: map files\n\n"}

body = []
for e in EX:
    if e['id'] in parts:
        body.append(parts[e['id']])
    lab = f"ex_{e['id']}"
    setup = "\n\n".join(e['setup'])
    body.append(f"""### Exercise {e['id']}: {e['title']}

{e['text'] + ((chr(10)*2 + e['checknote']) if e['checknote'] else '')}

```{{webr}}
#| exercise: {lab}
#| setup: true
{setup}
```

```{{webr}}
#| exercise: {lab}
{e['starter']}
```

::: {{ .hint exercise="{lab}" }}
{e['hint']}
:::

::: {{ .solution exercise="{lab}" }}
#### Solution

```{{webr}}
#| exercise: {lab}
#| solution: true
{e['solution']}
```
:::

```{{webr}}
#| exercise: {lab}
#| check: true
{e['check']}
```

""")

open(OUT_QMD, 'w').write(head + "".join(body))
json.dump([dict(id=e['id'], setup="\n\n".join(e['setup']), solution=e['solution'], check=e['check'],
                starter=e['starter'], wrong=e['wrong'], right=e['right']) for e in EX],
          open(OUT_JSON, 'w'), indent=1)
print("wrote", OUT_QMD)

# ---------------------------------------------------------------- R Studio version + book chapter
OUT_RMD = sys.argv[3]
OUT_CH = sys.argv[4]

RSETUP = """library(tidyverse)
library(sf)
library(rnaturalearth)"""

RDATA = f"""# Download the data into your project folder
base <- "{BASE}"
download.file(paste0(base, "whc_sites.csv"), "whc_sites.csv")
download.file(paste0(base, "nl_monuments_2024.csv"), "nl_monuments_2024.csv")
download.file(paste0(base, "nl_provinces_2023.geojson"), "nl_provinces_2023.geojson")
download.file(paste0(base, "nl_municipalities_2025.geojson"), "nl_municipalities_2025.geojson")
download.file("https://raw.githubusercontent.com/yann-ryan/infovis_data/main/nobel/laureates_df.csv", "laureates_df.csv")

# Read it in (the provinces are read in exercise 7)
whc_sites <- read_csv("whc_sites.csv", na = "")   # na = "": Namibia's code is NA
laureates <- read_csv("laureates_df.csv")
monuments <- read_csv("nl_monuments_2024.csv")
municipalities <- st_read("nl_municipalities_2025.geojson")

worldmap <- ne_countries(scale = 'medium', returnclass = 'sf') |>
  filter(continent != 'Antarctica')"""

def rmd_chunk(e):
    code = e['starter']
    if code.strip().endswith('|>'):
        code = ''
    opts = ', error = TRUE' if e['id'] == 11 else ''
    if e['id'] == 8:
        code = "provinces <- st_read('nl_provinces_2023.geojson')\n\n" + code
    return f"```{{r ex{e['id']}{opts}}}\n{code.rstrip()}\n\n```"

rmd = [f"""---
title: "Digital Mapping 2: practice exercises"
output: html_document
---

These exercises practise the chapters *Choropleth maps* and *Finding and reading map files* in the course book. Write your code in the empty chunks. Run the first two chunks first: they load the packages and download the data into your project folder.

```{{r setup, message = FALSE}}
{RSETUP}
```

```{{r data, message = FALSE}}
{RDATA}
```
"""]
for e in EX:
    if e['id'] in parts:
        rmd.append("\n" + parts[e['id']].replace("## ", "# "))
    rmd.append(f"\n## Exercise {e['id']}: {e['title']}\n\n{e['text']}\n\n{rmd_chunk(e)}\n")
open(OUT_RMD, 'w').write("".join(rmd))

CHALLENGE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'challenge.md')).read()

ch = [f"""---
title: "Practice exercises: choropleths and map files"
---

There are three ways to practise what you've learned in [Choropleth maps](46_choropleth.qmd) and [Finding and reading map files](47_map-files.qmd):

1.  **[In R Studio](#option-1-in-r-studio)**: the main version. The same tasks as below, in a .Rmd file which downloads the data for you.
2.  **[In the browser](#option-2-in-the-browser)**, with automatic checking: a backup, if R Studio isn't working for you, or if you'd like to check your answers.
3.  **[An open problem](#option-3-an-open-problem)**, for students who'd like a challenge: just a question and the data.

These exercises are harder than the earlier ones, and you'll write most of the code yourself, as you will for Report 2. Where you need a function you've hardly used, the code is given in the task.

## Option 1: in R Studio

Download **[digital-mapping-2-practice.Rmd](exercises/digital-mapping-2-practice.Rmd){{download="digital-mapping-2-practice.Rmd"}}**, save it in your `cultural_analytics` project folder, and open it in R Studio. Run the first two chunks, which load the packages and download the data, then write your code in the empty chunks.

Or make your own .Rmd file (File -\\> New File -\\> R Markdown), and start with this code:

```{{r}}
#| eval: false

{RSETUP}

{RDATA}
```
"""]
for e in EX:
    if e['id'] in parts:
        ch.append("\n" + parts[e['id']].replace("## ", "### "))
    starter = e['starter'].strip()
    show = f"\n\n```{{r}}\n#| eval: false\n\n{starter}\n```" if starter and not starter.endswith('|>') else ""
    ch.append(f"""
#### Exercise {e['id']}: {e['title']}

{e['text']}{show}

::: {{.callout-tip collapse="true"}}
## Hint

{e['hint']}
:::
""")
ch.append("""
## Option 2: in the browser

The same exercises, which run in your browser and check your answers. Because there's more than one right way to write each answer, they're checked by looking at your **result** (the table you make, or what your map draws), not by comparing your code to a model answer. The data takes a few seconds to load the first time.

```{=html}
<iframe class="exercise-frame" src="https://yann-ryan.github.io/cultural-analytics-exercises/digital-mapping-2.html" width="100%" height="800" style="border: 1px solid #ddd; border-radius: 6px;" loading="lazy"></iframe>
```

""")
ch.append(CHALLENGE)
open(OUT_CH, 'w').write("".join(ch))
print("wrote", OUT_RMD, OUT_CH)
