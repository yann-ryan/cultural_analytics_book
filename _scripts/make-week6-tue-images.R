# Images for slides/week6-tue.qmd (Digital Mapping 2), saved to images/week6-tue/
suppressMessages({library(tidyverse); library(sf); library(rnaturalearth)})
out <- "images/week6-tue"
whc <- read_csv("data/whc_sites.csv", na = "", show_col_types = FALSE)
worldmap <- ne_countries(scale = 'medium', returnclass = 'sf') |> filter(continent != 'Antarctica')
site_counts <- whc |> separate_rows(iso_codes, sep = ', ') |> count(iso_codes, name = 'sites')
print(site_counts |> filter(iso_codes %in% c('BE', 'NL', 'LU')))

# 1. small shape icons for the 'map table'
for (code in c('BE', 'NL', 'LU')) {
  shp <- worldmap |> filter(iso_a2_eh == code)
  if (code == 'NL') shp <- st_crop(shp, xmin = 3, xmax = 8, ymin = 50, ymax = 54)
  p <- ggplot(shp) + geom_sf(fill = 'grey60', colour = 'grey30', linewidth = 0.3) + theme_void()
  ggsave(file.path(out, paste0('shape-', code, '.png')), p, width = 1.2, height = 1.2, dpi = 150, bg = 'transparent')
}

# 2. the joined Benelux map
benelux <- worldmap |> filter(iso_a2_eh %in% c('BE', 'NL', 'LU')) |>
  st_crop(xmin = 2, xmax = 8, ymin = 49, ymax = 54) |>
  left_join(site_counts, by = c('iso_a2_eh' = 'iso_codes'))
p <- ggplot(benelux) + geom_sf(aes(fill = sites), colour = 'white', linewidth = 0.4) +
  geom_sf_text(aes(label = sites), size = 7, colour = 'white', fontface = 'bold') +
  scale_fill_viridis_c(direction = -1, begin = 0.3, end = 0.9, guide = 'none') + theme_void()
ggsave(file.path(out, 'benelux.png'), p, width = 4, height = 4.4, dpi = 150, bg = 'white')

# world maps
whc_map <- worldmap |> filter(type != 'Dependency') |>
  left_join(site_counts, by = c('iso_a2_eh' = 'iso_codes')) |>
  mutate(sites = replace_na(sites, 0),
         per_million = if_else(pop_est >= 1000000, sites / pop_est * 1000000, NA))
base <- list(coord_sf(crs = '+proj=eqearth'), theme_void(base_size = 16), theme(legend.position = 'right'))
save_map <- function(p, f, width = 11, height = 5) ggsave(file.path(out, f), p, width = width, height = height, dpi = 150, bg = "white")

save_map(ggplot(whc_map) + geom_sf(aes(fill = sites), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_c(direction = -1) + labs(fill = 'Sites') + base, 'world-continuous.png')
save_map(ggplot(whc_map) + geom_sf(aes(fill = sites), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(1, 5, 10, 20, 40), direction = -1) + labs(fill = 'Sites') + base, 'world-binned.png')
save_map(ggplot(whc_map) + geom_sf(aes(fill = sites), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(10, 20, 30, 40, 50), direction = -1) + labs(fill = 'Sites') + base, 'world-binned-10.png')
save_map(ggplot(whc_map) + geom_sf(aes(fill = per_million), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(0.1, 0.25, 0.5, 1, 2), direction = -1, na.value = 'grey80') +
  labs(fill = 'Sites per\nmillion people') + base, 'world-per-million.png')

# a broken join: iso_a2 instead of iso_a2_eh, NA in red
broken <- worldmap |> filter(type != 'Dependency') |> left_join(site_counts, by = c('iso_a2' = 'iso_codes'))
save_map(ggplot(broken) + geom_sf(aes(fill = sites), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(1, 5, 10, 20, 40), direction = -1, na.value = '#d9482b') +
  coord_sf(crs = 3035, default_crs = 4326, xlim = c(-12, 35), ylim = c(35, 70)) +
  labs(fill = 'Sites') + theme_void(base_size = 16), 'europe-broken-join.png', width = 7, height = 6)

# the Netherlands
base_url <- "https://raw.githubusercontent.com/yann-ryan/cultural_analytics_book/main/data/"
provinces <- st_read("data/nl_provinces_2023.geojson", quiet = TRUE)
municipalities <- st_read("data/nl_municipalities_2025.geojson", quiet = TRUE)
monuments <- read_csv("data/nl_monuments_2024.csv", show_col_types = FALSE)
p <- ggplot(provinces) + geom_sf(fill = 'grey85', colour = 'white') + theme_void()
ggsave(file.path(out, 'nl-provinces.png'), p, width = 4, height = 4.6, dpi = 150, bg = 'white')
mm <- municipalities |> left_join(monuments |> filter(str_detect(region_code, 'GM'), type_of_monument == 'Listed monuments total'),
                                   by = c('statcode' = 'region_code'))
p <- ggplot(mm) + geom_sf(aes(fill = monuments), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(50, 100, 250, 500, 1000, 2500), direction = -1) +
  labs(fill = 'Monuments') + theme_void(base_size = 14)
ggsave(file.path(out, 'nl-municipalities.png'), p, width = 6, height = 6, dpi = 150, bg = 'white')
