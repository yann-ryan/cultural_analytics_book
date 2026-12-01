## Option 3: an open problem

For students who'd like to work something out entirely on their own. You get a question and the data, and that's all: no starter code and no hints. Deciding how to answer the question is the problem. Pick one.

For either one, make a knitted .Rmd with one or more finished maps, and a paragraph saying what they show, and what choices you made along the way (and why). It's good practice for Report 2.

### Problem A: what's typical where?

Every Dutch municipality has its own mix of national monuments: houses, farms and mills, churches, castles, fortifications, and more. Half of all the national monuments in the country are houses, so houses are the most common type almost everywhere, which doesn't tell us much.

**What kind of monument is typical of each part of the Netherlands: more common there than in the country as a whole?**

The data: the number of national monuments of each type in each municipality in 2024, from CBS, and a map of the municipalities in 2025.

```{r}
#| eval: false

base <- "https://raw.githubusercontent.com/yann-ryan/cultural_analytics_book/main/data/"
download.file(paste0(base, "nl_monuments_2024.csv"), "nl_monuments_2024.csv")
download.file(paste0(base, "nl_municipalities_2025.geojson"), "nl_municipalities_2025.geojson")
```

### Problem B: has the World Heritage List become more global?

The first twelve World Heritage sites were listed in 1978. Since 1994, UNESCO has tried to make the list more representative of the whole world.

**Has the geography of the World Heritage List changed since 1978? Where have the new sites been listed?**

The data: the World Heritage List (the column `date_inscribed` is the year each site was added), and the Natural Earth world map, from `ne_countries()`.

```{r}
#| eval: false

base <- "https://raw.githubusercontent.com/yann-ryan/cultural_analytics_book/main/data/"
download.file(paste0(base, "whc_sites.csv"), "whc_sites.csv")
```
