# Images for slides/week6-thu.qmd, saved to images/week6-thu/
suppressMessages({library(tidyverse); library(sf); library(rnaturalearth)})
whc <- read_csv("data/whc_sites.csv", na = "", show_col_types = FALSE)
worldmap <- ne_countries(scale = 'medium', returnclass = 'sf') |> filter(continent != 'Antarctica')
pts <- whc |> filter(!is.na(latitude), !is.na(longitude)) |>
  st_as_sf(coords = c('longitude', 'latitude'), crs = 4326)
p <- ggplot() +
  geom_sf(data = worldmap, fill = 'grey90', colour = 'white', linewidth = 0.1) +
  geom_sf(data = pts, aes(colour = category), size = 1.2, alpha = 0.6) +
  scale_colour_manual(values = c(Cultural = '#C0392B', Mixed = '#8E44AD', Natural = '#27AE60')) +
  coord_sf(crs = '+proj=eqearth') +
  labs(title = 'The UNESCO World Heritage List', colour = 'Category',
       caption = 'Data: UNESCO (CC BY-SA 4.0). Basemap: Natural Earth') +
  theme_void(base_size = 16)
ggsave('images/week6-thu/points-whc.png', p, width = 11, height = 6, dpi = 150, bg = 'white')
