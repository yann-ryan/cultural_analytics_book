# Model solutions for the two open problems in chapter 64
# (47a_digital-mapping-2-exercises.qmd, "Option 3: an open problem").
# For the instructor: these are one possible answer each, not the only one.
#
# Run it from anywhere. It works in a folder called dm2-challenge-output in
# your home folder, so that the downloaded data and the two saved maps
# (A.png and B.png) don't end up in the book repo.

library(tidyverse)
library(sf)
library(rnaturalearth)

out <- file.path(path.expand('~'), 'dm2-challenge-output')
dir.create(out, showWarnings = FALSE)
setwd(out)

base <- "https://raw.githubusercontent.com/yann-ryan/cultural_analytics_book/main/data/"
download.file(paste0(base, "nl_monuments_2024.csv"), "nl_monuments_2024.csv")
download.file(paste0(base, "nl_municipalities_2025.geojson"), "nl_municipalities_2025.geojson")
download.file(paste0(base, "whc_sites.csv"), "whc_sites.csv")


# =============================================================================
# Problem A: what kind of monument is typical of each part of the Netherlands?
# =============================================================================
#
# The idea: half of all national monuments are houses, so "the most common type"
# is houses almost everywhere. Instead, for each municipality, compare the share
# of each type there with that type's share in the whole country:
#
#     ratio = (share of this type in the municipality) / (share in the country)
#
# A ratio of 3 means "three times as common here as in the country as a whole".
# The 'typical' type of a municipality is the one with the highest ratio.
# (Geographers call this ratio a "location quotient".)

monuments <- read_csv("nl_monuments_2024.csv")
municipalities <- st_read("nl_municipalities_2025.geojson")

# The data has one row per region per type. Keep the municipalities only
# (codes starting 'GM', not the provinces, 'PV'), and drop the 'total' rows,
# which would otherwise be counted as a type of their own.
municipality_types <- monuments |>
  filter(str_detect(region_code, 'GM'),
         type_of_monument != 'Listed monuments total')

# Step 1: the national share of each type.
# Add up each type over all municipalities, then divide by the grand total.
# Houses come out at about 0.50, farms and mills 0.16, castles 0.09, and so on.
national <- municipality_types |>
  group_by(type_of_monument) |>
  summarise(n = sum(monuments)) |>
  mutate(national_share = n / sum(n))

print(national |> arrange(desc(national_share)))

# Step 2: the local share of each type, and the ratio.
typical <- municipality_types |>
  # Within each municipality: its total number of monuments, and each type's
  # share of that total. mutate() (not summarise()) keeps one row per type.
  group_by(region_code) |>
  mutate(total = sum(monuments),
         local_share = monuments / total) |>
  ungroup() |>
  # Bring in the national share of each type, matching on the type name.
  # This is an ordinary join between two tables, not a map join.
  left_join(national |> select(type_of_monument, national_share),
            by = 'type_of_monument') |>
  # The location quotient.
  mutate(ratio = local_share / national_share) |>
  # Leave out municipalities with very few monuments: with, say, 4 monuments,
  # one archaeological site is 25% of the total, and its ratio is about 11.
  # The cut-off of 20 is a judgement call, and a student should say what they
  # chose and why. These 33 municipalities end up grey on the map.
  filter(total >= 20) |>
  # Keep the row with the highest ratio in each municipality.
  # with_ties = FALSE keeps exactly one row if two types are tied.
  group_by(region_code) |>
  slice_max(ratio, n = 1, with_ties = FALSE) |>
  ungroup()

# How many municipalities get each type? All 13 types appear, which makes the
# map hard to read: a strong answer would group the types (for example
# 'farming and rural', 'defence', 'religious') or show only the most common ones.
print(count(typical, type_of_monument, sort = TRUE))

# Step 3: join to the map, municipalities on the left, on the CBS code.
map_a <- municipalities |>
  left_join(typical, by = c('statcode' = 'region_code'))

# Check the join: the only NAs should be the municipalities with under 20
# monuments that were filtered out above.
sum(is.na(map_a$type_of_monument))

# Step 4: a categorical map. viridis_d gives 13 distinct colours; na.value
# draws the left-out municipalities in light grey.
plot_a <- ggplot() +
  geom_sf(data = map_a, aes(fill = type_of_monument), colour = 'white', linewidth = 0.1) +
  scale_fill_viridis_d(na.value = 'grey90') +
  labs(title = 'What kind of monument is typical where?',
       subtitle = 'The type of national monument that is most over-represented in each municipality,\ncompared with the Netherlands as a whole, 2024',
       fill = 'Type of monument',
       caption = 'Municipalities with fewer than 20 monuments in grey. Data: CBS (CC BY 4.0). Boundaries: CBS, via cartomap') +
  theme_void()

ggsave("A.png", plot_a, width = 9, height = 8, bg = "white")


# =============================================================================
# Problem B: has the World Heritage List become more global?
# =============================================================================
#
# The idea: split the sites into periods by the year they were added to the
# list, count the sites per country in each period, and draw one map per period
# side by side (small multiples, with facet_wrap()).
#
# The tricky part: a country with sites in one period but not another needs a 0
# for the missing period, not a missing row. Otherwise it is grey (no data) in
# that period's map instead of 'none'. The pivot_wider() then pivot_longer()
# below solves that.

whc_sites <- read_csv("whc_sites.csv", na = "")   # na = "": Namibia's code is NA

# The years run from 1978 to 2026.
summary(whc_sites$date_inscribed)

worldmap <- ne_countries(scale = 'medium', returnclass = 'sf') |>
  filter(continent != 'Antarctica',
         type != 'Dependency')   # dependencies share their country's code

# Step 1: one row per country per period, with the number of sites.
# The periods are a choice: 1990 and 2005 roughly split the list into thirds,
# and 1994 (the Global Strategy) falls in the middle period.
counts <- whc_sites |>
  mutate(period = case_when(date_inscribed < 1990 ~ '1978-1989',
                            date_inscribed < 2005 ~ '1990-2004',
                            TRUE ~ '2005-2026')) |>
  # Cross-border sites count once for each of their countries, as in chapter 62.
  separate_rows(iso_codes, sep = ', ') |>
  count(iso_codes, period, name = 'sites') |>
  # Make it wide: one row per country, one column per period.
  # values_fill = 0 puts a 0 wherever a country had no sites in a period.
  pivot_wider(names_from = period, values_from = sites, values_fill = 0)

# Step 2: join to the map, then make it long again, so there's one row (and
# one shape) per country per period, which is what facet_wrap() needs.
# pivot_longer() works on an sf object, and the result is still a map:
# each country's shape is simply repeated three times.
map_b <- worldmap |>
  left_join(counts, by = c('iso_a2_eh' = 'iso_codes')) |>
  pivot_longer(c('1978-1989', '1990-2004', '2005-2026'),
               names_to = 'period', values_to = 'sites') |>
  # Countries with no sites at all didn't match the join, so they're NA in
  # every period: here 'not on the list' really does mean 0.
  mutate(sites = replace_na(sites, 0))

# Three times the number of countries: 213 x 3 = 639 rows.
nrow(map_b)

# Step 3: small multiples, one map per period, with the same binned scale for
# all three so that they can be compared.
plot_b <- ggplot() +
  geom_sf(data = map_b, aes(fill = sites), colour = NA) +
  facet_wrap(~period, ncol = 1) +
  scale_fill_viridis_b(breaks = c(1, 5, 10, 20), direction = -1) +
  coord_sf(crs = '+proj=eqearth') +
  labs(title = 'Where were new World Heritage sites listed?',
       subtitle = 'Number of sites added to the list in each country, by period',
       fill = 'Sites added',
       caption = 'Cross-border sites are counted for each country. Data: UNESCO (CC BY-SA 4.0), Natural Earth') +
  theme_void()

ggsave("B.png", plot_b, width = 7, height = 10, bg = "white")

# Step 4: a number to go with the maps. Europe and North America's share of
# the new sites in each period: 46%, then 54%, then 39%. So the list became
# *more* European in the 1990s and 2000s, despite the Global Strategy, and less
# so only after 2005. A good answer notices this, and doesn't rely on the maps
# alone.
whc_sites |>
  mutate(period = case_when(date_inscribed < 1990 ~ '1978-1989',
                            date_inscribed < 2005 ~ '1990-2004',
                            TRUE ~ '2005-2026')) |>
  count(period, region) |>
  group_by(period) |>
  mutate(pct = round(100 * n / sum(n))) |>
  filter(region == 'Europe and North America')
