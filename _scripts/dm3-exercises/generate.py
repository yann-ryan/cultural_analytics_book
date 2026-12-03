#!/usr/bin/env python3
"""Generate the Digital Mapping 3 browser exercises (Nobel laureates' birthplaces, gradethis).
Usage: python3 generate.py <out.qmd> <tests.json>
Test the checks with: Rscript ../dm2-exercises/test.R <tests.json>"""
import json, sys

OUT_QMD, OUT_JSON = sys.argv[1], sys.argv[2]
URL = "https://raw.githubusercontent.com/yann-ryan/cultural_analytics_book/main/data/nobel_birthplaces.csv"

WM = """worldmap <- ne_countries(scale = 'medium', returnclass = 'sf') |>
  filter(continent != 'Antarctica')"""
NOBEL = f"""download.file('{URL}', 'nobel_birthplaces.csv')
nobel <- read_csv('nobel_birthplaces.csv', show_col_types = FALSE)"""
POINTS = """nobel_points <- nobel |>
  filter(!is.na(latitude), !is.na(longitude)) |>
  st_as_sf(coords = c('longitude', 'latitude'), crs = 4326)"""
PERIOD = """nobel_points <- nobel_points |>
  mutate(period = case_when(year < 1950 ~ '1901-1949',
                            year < 2000 ~ '1950-1999',
                            TRUE ~ '2000-2026'))"""
CITIES = """city_counts <- nobel |>
  filter(!is.na(latitude), !is.na(longitude)) |>
  count(birth_city, latitude, longitude, name = 'laureates') |>
  st_as_sf(coords = c('longitude', 'latitude'), crs = 4326)"""

PRELUDE = r"""  .tbl <- function(x) {
    if (inherits(x, 'sf')) x <- sf::st_drop_geometry(x)
    as.data.frame(dplyr::ungroup(x))
  }
  .is_ggplot <- function(p) inherits(p, 'ggplot')
  .layer_data <- function(p, l) { d <- l$data; if (!is.data.frame(d)) d <- p$data; d }
  .geomtype <- function(d) if (inherits(d, 'sf')) as.character(sf::st_geometry_type(d, by_geometry = FALSE)) else ''
  .sf_layers <- function(p) Filter(function(l) inherits(l$geom, 'GeomSf'), p$layers)
  .point_layers <- function(p) Filter(function(l) grepl('POINT', .geomtype(.layer_data(p, l))), .sf_layers(p))
  .poly_layers <- function(p) Filter(function(l) grepl('POLYGON', .geomtype(.layer_data(p, l))), .sf_layers(p))
  .aes <- function(p, l, a) {
    m <- l$mapping[[a]]
    if (is.null(m) && isTRUE(l$inherit.aes)) m <- p$mapping[[a]]
    if (is.null(m)) NULL else rlang::as_label(m)
  }
  .crs <- function(p) if (inherits(p$coordinates, 'CoordSf')) paste(format(unlist(p$coordinates$crs)), collapse = ' ') else ''
  .void <- function(p) inherits(p$theme$axis.text, 'element_blank')
"""

def check(body):
    return "gradethis::grade_this({\n" + PRELUDE + body + "})"

POINTMAP = """  fail_if(!.is_ggplot(.result), "Your code should draw a map with ggplot().")
  pts <- .point_layers(.result)
  fail_if(length(pts) == 0, "There are no points on the map: add a geom_sf() layer with nobel_points.")
  fail_if(length(.poly_layers(.result)) == 0, "Add the world map as a basemap: a geom_sf() layer with worldmap.")
  fail_if(which(vapply(.result$layers, function(l) grepl('POLYGON', .geomtype(.layer_data(.result, l))), logical(1)))[1] >
          which(vapply(.result$layers, function(l) grepl('POINT', .geomtype(.layer_data(.result, l))), logical(1)))[1],
          "The basemap is drawn on top of the points, hiding them. Layers are drawn in order: put the basemap first.")
"""

EX = [
dict(id=1, title="From coordinates to points",
 text="""`nobel` has one row per Nobel Prize awarded to a person, with the city where the laureate was born, and its `latitude` and `longitude`. A few have no coordinates.

Remove the rows without coordinates, and turn the rest into an sf object of points with `st_as_sf()`. Remember which coordinate comes first.""",
 setup=[NOBEL],
 starter="""nobel |>
  filter(______) |>
  st_as_sf(coords = ______, crs = 4326)""",
 hint="`coords = c('longitude', 'latitude')`: longitude is x, so it comes first.",
 solution=POINTS.split("<- ", 1)[1],
 check=check("""  fail_if(!inherits(.result, 'sf'), "The result should be an sf object: use st_as_sf().")
  fail_if(nrow(.result) != 979, paste0("There should be 979 laureates with coordinates, but you have ", nrow(.result), ". Remove the rows where latitude or longitude is NA."))
  xy <- sf::st_coordinates(.result)
  fail_if(abs(xy[1, 'X'] - 4.49) > 0.01, "The coordinates are the wrong way round: van 't Hoff was born in Rotterdam (longitude 4.49, latitude 51.93). Put the longitude first in coords.")
  pass("Correct: 979 points. The first is Jacobus van 't Hoff, winner of the first Chemistry prize in 1901, born in Rotterdam.")
"""),
 wrong=["nobel |> filter(!is.na(latitude), !is.na(longitude)) |> st_as_sf(coords = c('latitude', 'longitude'), crs = 4326)"],
 right=["nobel |> filter(!is.na(longitude)) |> st_as_sf(coords = c('longitude', 'latitude'), crs = 4326)"]),

dict(id=2, title="Points on a basemap",
 text="""Draw `nobel_points` on top of the world map. Make the world map light grey (`'grey90'`) with white borders, so that it doesn't distract from the points, and remove the background with `theme_void()`.""",
 setup=[NOBEL, WM, POINTS],
 starter="""ggplot() +
  geom_sf(______) +
  geom_sf(______) +
  theme_void()""",
 hint="The basemap first: `geom_sf(data = worldmap, fill = 'grey90', colour = 'white')`.",
 solution="""ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = nobel_points) +
  theme_void()""",
 check=check(POINTMAP + """  fail_if(!.void(.result), "Remove the background with theme_void().")
  pass("Well done. Most of the points are in Europe and North America, and they're on top of each other: the next exercises deal with that.")
"""),
 wrong=["ggplot() + geom_sf(data = nobel_points) + geom_sf(data = worldmap, fill = 'grey90') + theme_void()",
        "ggplot() + geom_sf(data = nobel_points) + theme_void()"],
 right=[]),

dict(id=3, title="Colour by category",
 text="""Now colour the points by the prize `category`. With so many points on top of each other, make them small (`size = 1`) and partly transparent (`alpha = 0.5`). Use the Equal Earth projection.""",
 setup=[NOBEL, WM, POINTS],
 starter="""ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = nobel_points, ______) +
  coord_sf(______) +
  theme_void()""",
 hint="`colour = category` goes inside `aes()`; `size` and `alpha` are fixed values, so they go outside.",
 solution="""ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = nobel_points, aes(colour = category), size = 1, alpha = 0.5) +
  coord_sf(crs = '+proj=eqearth') +
  theme_void()""",
 check=check(POINTMAP + """  l <- pts[[length(pts)]]
  fail_if(identical(.aes(.result, l, 'colour'), NULL) && !is.null(l$aes_params$colour), "colour = category depends on the data, so it goes inside aes().")
  fail_if(!identical(.aes(.result, l, 'colour'), 'category'), "Colour the points by category, inside aes().")
  fail_if(is.null(l$aes_params$alpha) || l$aes_params$alpha >= 1, "Make the points partly transparent with alpha = 0.5, outside aes().")
  fail_if(!grepl('eqearth', .crs(.result)), "Use the Equal Earth projection: coord_sf(crs = '+proj=eqearth').")
  pass("Correct. Colour works for a few categories; with six, some are hard to tell apart, especially where the points overlap.")
"""),
 wrong=["ggplot() + geom_sf(data = worldmap) + geom_sf(data = nobel_points, aes(colour = category)) + coord_sf(crs = '+proj=eqearth')",
        "ggplot() + geom_sf(data = worldmap) + geom_sf(data = nobel_points, aes(colour = category, alpha = 0.5)) + coord_sf(crs = '+proj=eqearth')"],
 right=[]),

dict(id=4, title="Periods with case_when()",
 text="""Add a column `period` to `nobel_points`, using `case_when()`: `'1901-1949'` for prizes before 1950, `'1950-1999'` for prizes before 2000, and `'2000-2026'` for the rest.""",
 setup=[NOBEL, WM, POINTS],
 starter="""nobel_points |>
  mutate(period = case_when(______ ~ '1901-1949',
                            ______ ~ '1950-1999',
                            TRUE ~ '2000-2026'))""",
 hint="`case_when()` takes the conditions in order, so the second only needs `year < 2000`.",
 solution=PERIOD.split("<- ", 1)[1],
 check=check("""  fail_if(!is.data.frame(.result) || !'period' %in% names(.result), "Add a column called period with mutate().")
  got <- table(.result$period)
  want <- table(.solution$period)
  fail_if(!setequal(names(got), names(want)), "The periods should be called '1901-1949', '1950-1999' and '2000-2026'.")
  fail_if(!identical(as.vector(got[names(want)]), as.vector(want)), "Some prizes are in the wrong period. Check the years: < 1950, then < 2000.")
  pass("Correct: 234 prizes before 1950, 438 in the second half of the century, and 307 since 2000 (counting only laureates with coordinates).")
"""),
 wrong=["nobel_points |> mutate(period = case_when(year <= 1950 ~ '1901-1949', year <= 2000 ~ '1950-1999', TRUE ~ '2000-2026'))"],
 right=[]),

dict(id=5, title="A map for each period",
 text="""Make the map from exercise 3 again, with `nobel_points` (which now has the `period` column), but split it into a small map for each period with `facet_wrap()`.""",
 setup=[NOBEL, WM, POINTS, PERIOD],
 starter="""ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = nobel_points, aes(colour = category), size = 1, alpha = 0.5) +
  coord_sf(crs = '+proj=eqearth') +
  ______ +
  theme_void()""",
 hint="`facet_wrap(~ period)`",
 solution="""ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = nobel_points, aes(colour = category), size = 1, alpha = 0.5) +
  coord_sf(crs = '+proj=eqearth') +
  facet_wrap(~ period) +
  theme_void()""",
 check=check(POINTMAP + """  fail_if(!inherits(.result$facet, 'FacetWrap'), "Split the map with facet_wrap(~ period).")
  fail_if(!grepl('period', paste(deparse(.result$facet$params$facets), collapse = '')), "Facet by period.")
  pass("Well done. Compare the three maps: where were more of the laureates born in later periods? But the periods aren't the same length, and there are more prizes per year now, so compare patterns, not numbers of points.")
"""),
 wrong=[], right=[]),

dict(id=6, title="Summarise: one point per city",
 text="""New York has 55 laureates, all drawn on the same spot. Instead, make **one point per city**: count the laureates born in each city, keeping the coordinates, in a column called `laureates`. Then turn the result into points.

Count `birth_city`, `latitude` and `longitude` together, so that the coordinates are kept.""",
 setup=[NOBEL],
 starter="""nobel |>
  filter(!is.na(latitude), !is.na(longitude)) |>
  count(______, name = 'laureates') |>
  st_as_sf(______)""",
 hint="`count(birth_city, latitude, longitude, name = 'laureates')`, then `st_as_sf()` as in exercise 1.",
 solution=CITIES.split("<- ", 1)[1],
 check=check("""  fail_if(!inherits(.result, 'sf'), "Turn the counts into points with st_as_sf().")
  fail_if(!'laureates' %in% names(.result), "Name the count column laureates, with count(..., name = 'laureates').")
  fail_if(sum(.result$laureates) != 979, "The counts should add up to 979, the number of laureates with coordinates.")
  fail_if(nrow(.result) != nrow(.solution), paste0("There should be ", nrow(.solution), " cities, but you have ", nrow(.result), ". Count birth_city, latitude and longitude together."))
  pass_if(max(.result$laureates) == 55, "Correct: one point per city. New York has the most (55), then Paris (30) and London (21).")
  fail("Not quite: check the count.")
"""),
 wrong=["nobel |> filter(!is.na(latitude), !is.na(longitude)) |> st_as_sf(coords = c('longitude', 'latitude'), crs = 4326)"],
 right=[]),

dict(id=7, title="Size by count",
 text="""`city_counts` is the result of exercise 6. Make a map of it, zoomed in on Europe, with the **size** of each point showing the number of laureates. Use the projection with the EPSG code 3035, and `scale_size_area()`, so that the area of each point matches the number. Give the size legend a clear title.""",
 setup=[NOBEL, WM, CITIES],
 starter="""ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = city_counts, ______, colour = 'darkred', alpha = 0.6) +
  scale_size_area() +
  coord_sf(crs = 3035, default_crs = 4326, xlim = c(-12, 35), ylim = c(35, 65)) +
  labs(______) +
  theme_void()""",
 hint="`aes(size = laureates)` for the points, and `labs(size = 'Laureates')`.",
 solution="""ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = city_counts, aes(size = laureates), colour = 'darkred', alpha = 0.6) +
  scale_size_area() +
  coord_sf(crs = 3035, default_crs = 4326, xlim = c(-12, 35), ylim = c(35, 65)) +
  labs(size = 'Laureates') +
  theme_void()""",
 check=check(POINTMAP + """  l <- pts[[length(pts)]]
  fail_if(!identical(.aes(.result, l, 'size'), 'laureates'), "Size the points by laureates, inside aes().")
  fail_if(!grepl('3035', .crs(.result)), "Use the projection with the EPSG code 3035.")
  fail_if(is.null(.result$coordinates$limits$x), "Zoom in on Europe with xlim and ylim.")
  fail_if(is.null(.result$labels$size) || identical(.result$labels$size, 'laureates'), "Give the size legend a clear title, with labs(size = ...).")
  pass("Correct. Paris, London, Vienna and Berlin stand out. But this is a map of where laureates were born, not of where they did their prize-winning work: many moved, or fled.")
"""),
 wrong=["ggplot() + geom_sf(data = worldmap) + geom_sf(data = city_counts, size = 3) + coord_sf(crs = 3035, default_crs = 4326, xlim = c(-12, 35), ylim = c(35, 65))"],
 right=[]),

dict(id=8, title="Highlight the women",
 text="""Of 979 laureates with coordinates, only a few dozen are women. Make a map in which **all** the laureates are drawn as small grey points, and the **women** (`gender == 'female'`) are drawn on top, in a bright colour and a little bigger. Use `nobel_points` and the Equal Earth projection.""",
 setup=[NOBEL, WM, POINTS],
 starter="""women <- ______

ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  ______ +
  ______ +
  coord_sf(crs = '+proj=eqearth') +
  theme_void()""",
 hint="Make `women` with `filter()`. Then two point layers: first all of `nobel_points` in grey, then `women` in colour. The order of the layers matters.",
 solution="""women <- nobel_points |>
  filter(gender == 'female')

ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white') +
  geom_sf(data = nobel_points, colour = 'grey60', size = 0.5) +
  geom_sf(data = women, colour = '#C0392B', size = 2) +
  coord_sf(crs = '+proj=eqearth') +
  theme_void()""",
 check=check(POINTMAP + """  fail_if(length(pts) < 2, "You need two point layers: all the laureates in grey, then the women on top.")
  top <- .layer_data(.result, pts[[length(pts)]])
  bottom <- .layer_data(.result, pts[[1]])
  fail_if(nrow(bottom) < nrow(top), "The layers are the wrong way round: draw all the laureates first, then the women on top.")
  fail_if(!all(top$gender == 'female'), "The top layer should only contain the women: filter(gender == 'female').")
  pass_if(nrow(top) == nrow(.tbl(.solution$layers[[3]]$data)), "Well done. Only 68 of the 979 laureates (7%) are women, and more than half of them won their prize since 2000.")
  fail("Not quite: check your filter.")
"""),
 wrong=["women <- nobel_points |> filter(gender == 'female')\nggplot() + geom_sf(data = worldmap) + geom_sf(data = women, colour = 'red') + geom_sf(data = nobel_points, colour = 'grey')"],
 right=[]),
]

head = """---
title: "Digital Mapping 3: Practice Exercises"
subtitle: "points maps: coordinates, basemaps, colour, size, facets and highlights"
format: live-html
webr:
  packages: ['dplyr', 'readr', 'ggplot2', 'sf', 'rnaturalearth', 'rnaturalearthdata']
  cell-options:
    persist: true
---

{{< include ./_extensions/r-wasm/live/_knitr.qmd >}}
{{< include ./_extensions/r-wasm/live/_gradethis.qmd >}}

These exercises practise the *Digital Mapping 3* part of the course book, [Points maps](https://yann-ryan.github.io/cultural_analytics_book/48_points-map.html), step by step, with the Nobel Prize data: **where were the Nobel laureates born?** They're a simpler version of the Networking Archives project in the same chapter.

The data, `nobel`, has one row per prize awarded to a person (1901-2026), with the laureate's name, gender, prize category and year, and the city where they were born, with its coordinates (from the Nobel Prize Foundation). The basemap is `worldmap`, the Natural Earth map without Antarctica. The checker looks at what your map draws, so there's more than one way to pass. The data takes a few seconds to load the first time.

"""
body = []
for e in EX:
    lab = f"ex_{e['id']}"
    body.append(f"""## Exercise {e['id']}: {e['title']}

{e['text']}

```{{webr}}
#| exercise: {lab}
#| setup: true
{chr(10).join(['', '']).join(e['setup'])}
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
                starter=e['starter'], wrong=e['wrong'], right=e['right']) for e in EX], open(OUT_JSON, 'w'), indent=1)
print("wrote", OUT_QMD)
