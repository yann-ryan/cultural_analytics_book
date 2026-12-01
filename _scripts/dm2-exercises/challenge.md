## Option 3: an open problem

For students who'd like to work something out entirely on their own. You get a question and the data, and that's all: no starter code, and only one tip, for a step you haven't seen before. Deciding how to answer the question is the problem. Pick one.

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

::: {.callout-tip collapse="true"}
## Tip: a map for each period, with zeros where there were no sites

If you make one map per period (with `facet_wrap()`), you'll run into a problem. After counting, there's only a row for a country *in a period when it had sites*. Here's a small, made-up example, counting sites per country and period:

| iso_codes | period    | sites |
|-----------|-----------|-------|
| NL        | 1990-2004 | 7     |
| NL        | 2005-2026 | 4     |
| BE        | 1978-1989 | 1     |
| BE        | 1990-2004 | 9     |

The Netherlands has no row for 1978-1989, so on that period's map it would have no value (`NA`, drawn grey, meaning 'no data'), when really it had **0** new sites. And a country with no sites at all would match no period, so after the join it would have `NA` as its period, and `facet_wrap()` would draw an extra map called `NA`.

The fix is to make the missing rows exist, with a 0. You can do that by changing the shape of the table twice: with `pivot_longer()`, from [Tidying data](19_tidying-data.qmd), and its opposite, `pivot_wider()`, which turns the values of one column into column names.

1.  **`pivot_wider()`, before the join:** one row per country, with a column for each period. `names_from` is the column whose values become the new column names (the periods), and `values_from` the column whose values fill them (the counts). Where a country has no row for a period, `pivot_wider()` would leave an empty cell (`NA`). The argument **`values_fill = 0`** fills those cells with 0 instead:

    ``` r
    pivot_wider(names_from = period, values_from = sites, values_fill = 0)
    ```

    | iso_codes | 1978-1989 | 1990-2004 | 2005-2026 |
    |-----------|-----------|-----------|-----------|
    | NL        | 0         | 7         | 4         |
    | BE        | 1         | 9         | 0         |

    This also gives you one row per country, which is what you need to join it to the map.

2.  **Join** it to the map, as usual. Countries with no sites at all don't match, so all three of their period columns are `NA`.

3.  **`pivot_longer()`, after the join:** back to one row per country per period, because `facet_wrap()` needs a column that says which map each row belongs to:

    ``` r
    pivot_longer(c('1978-1989', '1990-2004', '2005-2026'), names_to = 'period', values_to = 'sites')
    ```

    This works on a map too: each country's shape is simply repeated, once for each period. Then use `replace_na()` to make the countries with no sites at all 0 as well.

The column names start with a number, so you need the quotation marks when you name them in `pivot_longer()`.
:::
