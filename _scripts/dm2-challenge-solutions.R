# Model solutions for the open problems in 47a_digital-mapping-2-exercises.qmd (instructor only)
suppressMessages({library(tidyverse); library(sf); library(rnaturalearth)})
setwd(tempdir())
base <- "https://raw.githubusercontent.com/yann-ryan/cultural_analytics_book/main/data/"
for (f in c("nl_monuments_2024.csv", "nl_municipalities_2025.geojson", "whc_sites.csv")) download.file(paste0(base, f), f, quiet = TRUE)

# Problem A: what kind of monument is typical of each municipality?
monuments <- read_csv("nl_monuments_2024.csv", show_col_types = FALSE)
municipalities <- st_read("nl_municipalities_2025.geojson", quiet = TRUE)
national <- monuments |>
  filter(str_detect(region_code, 'GM'), type_of_monument != 'Listed monuments total') |>
  group_by(type_of_monument) |> summarise(n = sum(monuments)) |> mutate(national_share = n / sum(n))
typical <- monuments |>
  filter(str_detect(region_code, 'GM'), type_of_monument != 'Listed monuments total') |>
  group_by(region_code) |>
  mutate(total = sum(monuments), local_share = monuments / total) |>
  ungroup() |>
  left_join(national |> select(type_of_monument, national_share), by = 'type_of_monument') |>
  mutate(ratio = local_share / national_share) |>
  filter(total >= 20) |>
  group_by(region_code) |>
  slice_max(ratio, n = 1, with_ties = FALSE) |>
  ungroup()
print(national |> arrange(desc(national_share)))
print(count(typical, type_of_monument, sort = TRUE))
mapA <- municipalities |> left_join(typical, by = c('statcode' = 'region_code'))
cat("NA municipalities (<20 monuments):", sum(is.na(mapA$type_of_monument)), "\n")
pA <- ggplot() + geom_sf(data = mapA, aes(fill = type_of_monument), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_d(na.value = 'grey90') + theme_void()
ggsave("A.png", pA, width = 9, height = 8)

# Problem B: has the World Heritage List become more global?
whc <- read_csv("whc_sites.csv", na = "", show_col_types = FALSE)
print(summary(whc$date_inscribed))
worldmap <- ne_countries(scale = 'medium', returnclass = 'sf') |> filter(continent != 'Antarctica', type != 'Dependency')
counts <- whc |>
  mutate(period = case_when(date_inscribed < 1990 ~ '1978-1989', date_inscribed < 2005 ~ '1990-2004', TRUE ~ '2005-2026')) |>
  separate_rows(iso_codes, sep = ', ') |>
  count(iso_codes, period, name = 'sites') |>
  pivot_wider(names_from = period, values_from = sites, values_fill = 0)
mapB <- worldmap |>
  left_join(counts, by = c('iso_a2_eh' = 'iso_codes')) |>
  pivot_longer(c('1978-1989', '1990-2004', '2005-2026'), names_to = 'period', values_to = 'sites') |>
  mutate(sites = replace_na(sites, 0))
print(class(mapB)); print(nrow(mapB))
pB <- ggplot() + geom_sf(data = mapB, aes(fill = sites), colour = NA) + facet_wrap(~period, ncol = 1) +
  scale_fill_viridis_b(breaks = c(1, 5, 10, 20), direction = -1) + coord_sf(crs = '+proj=eqearth') + theme_void()
ggsave("B.png", pB, width = 7, height = 10)
print(whc |> mutate(period = case_when(date_inscribed < 1990 ~ 'a', date_inscribed < 2005 ~ 'b', TRUE ~ 'c')) |> count(period, region) |> group_by(period) |> mutate(pct = round(100*n/sum(n))) |> filter(region == 'Europe and North America'))
