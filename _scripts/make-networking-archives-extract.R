# Make the Networking Archives teaching extract for the Digital Mapping 3 exercises:
#   data/na_stuart_letters.csv  one row per letter in the Stuart State Papers
#   data/na_stuart_places.csv   the places the letters were sent from, with coordinates
# Source: Networking Archives merged dataset (Oct 2026), ~/repos/networking-archives-data-v2/na-merged
# Licence of the source data: CC BY-NC-SA 4.0
suppressMessages(library(tidyverse))
src <- "~/repos/networking-archives-data-v2/na-merged"

network <- read_csv(file.path(src, "na-network/universal_network.csv"), col_types = cols(.default = "c")) |>
  filter(source == "stuart")
people <- read_csv(file.path(src, "na-people/universal_people.csv"), col_types = cols(.default = "c")) |>
  select(person_key, main_name)
series <- read_csv(file.path(src, "na-source-info/spo_stuart_series_info.csv"), col_types = cols(.default = "c")) |>
  distinct(letter_id, .keep_all = TRUE) |>
  transmute(letter_id, series = str_remove(series_level_3, "^State Papers,? "))
places <- read_csv(file.path(src, "na-places/universal_places.csv"), show_col_types = FALSE) |>
  filter(dataset == "stuart")

letters <- network |>
  # one row per letter: a letter with several authors or recipients has several rows; keep the first
  distinct(letter_identifier, .keep_all = TRUE) |>
  mutate(year = as.integer(substr(date_one, 1, 4)),
         year = if_else(year == 0, NA, year),
         # 64 letters name two places ('between Cork and Waterford'): leave their place empty
         place_key = if_else(str_detect(place_key, ";"), NA, place_key)) |>
  left_join(people, by = c("author_key" = "person_key")) |> rename(author = main_name) |>
  left_join(people, by = c("recipient_key" = "person_key")) |> rename(recipient = main_name) |>
  left_join(series, by = c("letter_identifier" = "letter_id")) |>
  transmute(letter_id = letter_identifier, year, author, recipient, place_id = place_key, series)

places_out <- places |>
  filter(place_id %in% letters$place_id) |>
  transmute(place_id, place_name, latitude = round(coordinates_latitude, 4), longitude = round(coordinates_longitude, 4))

write_csv(letters, "data/na_stuart_letters.csv", na = "")
write_csv(places_out, "data/na_stuart_places.csv", na = "")

cat("letters:", nrow(letters), " with a year:", sum(!is.na(letters$year)), " with a place:", sum(!is.na(letters$place_id)), "\n")
print(count(letters, series))
cat("places:", nrow(places_out), " with coordinates:", sum(!is.na(places_out$latitude)), "\n")
cat("letters whose place has no coordinates:", sum(letters$place_id %in% places_out$place_id[is.na(places_out$latitude)]), "\n")
