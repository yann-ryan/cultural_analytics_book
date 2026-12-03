# Model solution for the Networking Archives points-map exercise (chapter 49a), and the target map
# for the slides (images/week6-thu/na-letters-target.png). Instructor only.
library(tidyverse)
library(sf)
library(rnaturalearth)

letters <- read_csv("data/na_stuart_letters.csv")
places <- read_csv("data/na_stuart_places.csv")
worldmap <- ne_countries(scale = 'medium', returnclass = 'sf')

# Stage 1: filter. Letters with a place, a series, and a year in the Stuart period
letters_filtered <- letters |>
  filter(!is.na(place_id), !is.na(series), year >= 1603, year <= 1714)
nrow(letters_filtered)

# Stage 2: periods, with case_when()
letters_filtered <- letters_filtered |>
  mutate(period = case_when(year <= 1624 ~ '1603-1624 James I',
                            year <= 1648 ~ '1625-1648 Charles I',
                            year <= 1659 ~ '1649-1659 Civil wars and Interregnum',
                            year <= 1684 ~ '1660-1684 Charles II',
                            TRUE ~ '1685-1714 Later Stuarts'))
count(letters_filtered, period)

# Stage 3: summarise. One row per place, period and series
place_counts <- letters_filtered |>
  count(place_id, period, series, name = 'letters')
nrow(place_counts)
place_counts |> arrange(desc(letters)) |> print(n = 5)

# Stage 4: join to the coordinates, check, and make points
place_points <- place_counts |>
  left_join(places, by = 'place_id')
sum(is.na(place_points$latitude))                     # rows with no coordinates
sum(place_points$letters[is.na(place_points$latitude)]) # letters they hold
place_points <- place_points |>
  filter(!is.na(latitude)) |>
  st_as_sf(coords = c('longitude', 'latitude'), crs = 4326)
nrow(place_points)

# Stage 5: a historical basemap (historical-basemaps, A. Ourednik, GPL-3.0)
hb <- "https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/"
download.file(paste0(hb, "world_1650.geojson"), file.path(tempdir(), "world_1650.geojson"))
map_1650 <- st_read(file.path(tempdir(), "world_1650.geojson"))
nrow(map_1650)                       # 778 shapes

# Stage 6: the map
p <- ggplot() +
  geom_sf(data = map_1650, fill = 'grey92', colour = 'white', linewidth = 0.2) +
  geom_sf(data = place_points, aes(size = letters, colour = series), alpha = 0.6) +
  scale_size_area(max_size = 8, breaks = c(10, 100, 1000, 5000)) +
  scale_colour_brewer(palette = 'Dark2') +
  coord_sf(crs = 3035, default_crs = 4326, xlim = c(-12, 30), ylim = c(35, 62)) +
  facet_wrap(~ period) +
  labs(title = 'Where were letters to the Stuart state sent from?',
       subtitle = 'Letters in the State Papers, by place of sending, period and series, 1603-1714',
       size = 'Letters', colour = 'Series',
       caption = 'Data: Networking Archives (CC BY-NC-SA 4.0). Basemap: borders in 1650, historical-basemaps (A. Ourednik)') +
  theme_void(base_size = 13)
dir.create('images/week6-thu', showWarnings = FALSE)
ggsave('images/week6-thu/na-letters-target.png', p, width = 11, height = 7.5, dpi = 150, bg = 'white')

# for the slides: the top places overall
letters_filtered |> count(place_id, sort = TRUE) |> left_join(places, by = 'place_id') |> head(8)

# ---------------------------------------------------------------------------
# Bonus: more sf
# B1. Spatial join: which (modern) country is each place in?
#     st_join() matches each point to the polygon it falls inside.
worldmap_valid <- worldmap |> select(country = name) |> st_make_valid()
place_countries <- st_join(place_points, worldmap_valid)
# about 13,700 letters fall in no country: ports (Portsmouth, Lisbon, Plymouth, Harwich, Dover)
# are on the coast, and on a simplified basemap the coast is in slightly the wrong place
sum(place_countries$letters[is.na(place_countries$country)])
place_countries |> st_drop_geometry() |> filter(is.na(country)) |>
  count(place_name, wt = letters, sort = TRUE) |> head(8)
# fix: match to any country within 10 km. But now places near a border match two countries,
# so there are more rows than points: check, as with any join
place_countries <- st_join(place_points, worldmap_valid, join = st_is_within_distance, dist = 10000)
c(nrow(place_points), nrow(place_countries))
sum(place_countries$letters[is.na(place_countries$country)])
foreign_by_country <- place_countries |> st_drop_geometry() |>
  filter(series == 'Foreign') |>
  count(country, wt = letters, name = 'letters', sort = TRUE)
head(foreign_by_country, 8)   # Portugal, Germany, the Netherlands, Russia (Moscow), ...
# ... and back onto the map as a choropleth (Tuesday's recipe, with country names as the key)
foreign_map <- worldmap |> left_join(foreign_by_country, by = c('name' = 'country'))
pb1 <- ggplot() +
  geom_sf(data = foreign_map, aes(fill = letters), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(10, 100, 1000), direction = -1, na.value = 'grey92') +
  coord_sf(crs = 3035, default_crs = 4326, xlim = c(-12, 35), ylim = c(34, 64)) + theme_void()
ggsave('images/week6-thu/bonus-foreign-choropleth.png', pb1, width = 7, height = 6, dpi = 120, bg = 'white')

# B2. Distance: how far from Whitehall was each letter sent?
whitehall <- place_points |> filter(place_id == 'SP8208') |> slice(1)
place_points <- place_points |>
  mutate(km_from_whitehall = as.numeric(st_distance(geometry, whitehall)) / 1000)
place_points |> st_drop_geometry() |> group_by(period) |>
  summarise(median_km = median(rep(km_from_whitehall, letters)),
            share_over_500km = sum(letters[km_from_whitehall > 500]) / sum(letters))

# B3. Buffer: letters sent from within 30 km of Whitehall
london_area <- st_buffer(whitehall, dist = 30000)   # metres
near <- st_filter(place_points, london_area)
sum(near$letters) / sum(place_points$letters)

