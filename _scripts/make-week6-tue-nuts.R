# NUTS images for slides/week6-tue.qmd, saved to images/week6-tue/
# Boundaries: Eurostat GISCO, NUTS 2024, 1:20 million. Data: Eurostat tour_occ_nin2.
suppressMessages({library(tidyverse); library(sf)})
out <- "images/week6-tue"
tmp <- tempdir()
gisco <- "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_20M_2024_4326_LEVL_"
nuts <- map(1:3, function(l) {
  f <- file.path(tmp, paste0("nuts", l, ".geojson"))
  if (!file.exists(f)) download.file(paste0(gisco, l, ".geojson"), f, quiet = TRUE)
  st_read(f, quiet = TRUE) |> select(NUTS_ID, LEVL_CODE, CNTR_CODE, NUTS_NAME)
})
names(nuts) <- c("NUTS 1", "NUTS 2", "NUTS 3")

europe_view <- coord_sf(crs = 3035, xlim = c(2500000, 6500000), ylim = c(1400000, 5400000))
cap <- '© EuroGeographics for the administrative boundaries'

# 1. the three levels, side by side, with the Netherlands highlighted
levels <- bind_rows(map2(nuts, names(nuts), ~ mutate(.x, level = .y))) |>
  mutate(nl = CNTR_CODE == 'NL')
p <- ggplot(levels) +
  geom_sf(aes(fill = nl), colour = 'white', linewidth = 0.1) +
  scale_fill_manual(values = c('FALSE' = 'grey70', 'TRUE' = '#e8833a'), guide = 'none') +
  facet_wrap(~level) + europe_view + labs(caption = cap) +
  theme_void(base_size = 18) + theme(plot.caption = element_text(size = 10, colour = 'grey40'))
ggsave(file.path(out, 'nuts-levels.png'), p, width = 12, height = 4.8, dpi = 150, bg = 'white')

# the Netherlands at each level, for the codes
for (i in 1:3) print(nuts[[i]] |> st_drop_geometry() |> filter(CNTR_CODE == 'NL') |> arrange(NUTS_ID))

# 2. a choropleth: nights in tourist accommodation per 1,000 inhabitants, NUTS 2, 2023
f <- file.path(tmp, "tour.csv")
if (!file.exists(f)) download.file("https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/tour_occ_nin2?format=SDMX-CSV&startPeriod=2023&endPeriod=2023", f, quiet = TRUE)
tour <- read_csv(f, show_col_types = FALSE) |>
  filter(c_resid == 'TOTAL', unit == 'P_THAB', nace_r2 == 'I551-I553', nchar(geo) == 4) |>
  select(geo, nights_per_1000 = OBS_VALUE)
tour_map <- nuts[["NUTS 2"]] |> left_join(tour, by = c('NUTS_ID' = 'geo'))
cat("NUTS 2 regions:", nrow(tour_map), " without data:", sum(is.na(tour_map$nights_per_1000)), "\n")
print(tour_map |> st_drop_geometry() |> filter(is.na(nights_per_1000)) |> pull(NUTS_ID))
print(summary(tour$nights_per_1000))
print(tour_map |> st_drop_geometry() |> arrange(desc(nights_per_1000)) |> select(NUTS_ID, NUTS_NAME, nights_per_1000) |> head(6))
print(tour_map |> st_drop_geometry() |> filter(CNTR_CODE == 'NL') |> select(NUTS_ID, NUTS_NAME, nights_per_1000))
p <- ggplot(tour_map) +
  geom_sf(aes(fill = nights_per_1000), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_b(breaks = c(2000, 4000, 8000, 16000, 32000), direction = -1, na.value = 'grey85',
                       labels = scales::label_comma()) +
  europe_view +
  labs(title = 'Where do tourists stay?',
       subtitle = 'Nights spent in tourist accommodation per 1,000 inhabitants, NUTS 2 regions, 2023',
       fill = 'Nights per\n1,000 people',
       caption = paste0('No data in grey. Data: Eurostat (tour_occ_nin2). ', cap)) +
  theme_void(base_size = 15) + theme(plot.caption = element_text(size = 9, colour = 'grey40'))
ggsave(file.path(out, 'nuts-tourism.png'), p, width = 8, height = 7.5, dpi = 150, bg = 'white')
