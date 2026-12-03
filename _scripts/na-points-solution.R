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
# B1. Spatial join: which state (in 1650) was each place in?
#     With longitude/latitude, sf works on the sphere, where one 1650 shape is invalid
#     ('Loop 0 is not valid: Edge 0 crosses edge 2'), so join in a projected CRS
points_3035 <- st_transform(place_points, 3035)
map_1650_3035 <- map_1650 |> select(state = NAME) |> st_transform(3035)
place_states <- st_join(points_3035, map_1650_3035)
nrow(place_states)                                              # 4826
sum(place_states$letters[is.na(place_states$state)])            # 12971 letters in no state
place_states |> st_drop_geometry() |> filter(is.na(state)) |>
  count(place_name, wt = letters, sort = TRUE) |> head(8)       # Portsmouth, Lisbon, The Downs, Great Yarmouth...
# fix: any state within 10 km. Places near a border now match two states: more rows than points
place_states <- st_join(points_3035, map_1650_3035, join = st_is_within_distance, dist = 10000)
nrow(place_states)                                              # 4904
sum(place_states$letters[is.na(place_states$state)])            # 2040: The Downs, Berwick-upon-Tweed...

# B2. Foreign letters by state, as a choropleth on the 1650 map
foreign_by_state <- place_states |> st_drop_geometry() |>
  filter(series == 'Foreign') |>
  count(state, wt = letters, name = 'letters', sort = TRUE)
head(foreign_by_state, 8)   # Portugal, Holy Roman Empire, Dutch Republic, England and Ireland, Tsardom of Muscovy...
foreign_map <- map_1650 |> left_join(foreign_by_state, by = c('NAME' = 'state'))
ggplot() +
  geom_sf(data = foreign_map, aes(fill = letters), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(10, 100, 1000), direction = -1, na.value = 'grey92') +
  coord_sf(crs = 3035, default_crs = 4326, xlim = c(-12, 35), ylim = c(34, 64)) + theme_void()

# B3. Distance: how far from Whitehall was each letter sent?
whitehall <- place_points |> filter(place_id == 'SP8208') |> slice(1)
place_points <- place_points |>
  mutate(km_from_whitehall = as.numeric(st_distance(geometry, whitehall)) / 1000)
place_points |> st_drop_geometry() |> group_by(period) |>
  summarise(median_km = median(rep(km_from_whitehall, letters)),
            share_over_500km = sum(letters[km_from_whitehall > 500]) / sum(letters))

# B4. Buffer: letters sent from within 30 km of Whitehall
london_area <- st_buffer(whitehall, dist = 30000)   # metres
near <- st_filter(place_points, london_area)
sum(near$letters) / sum(place_points$letters)

