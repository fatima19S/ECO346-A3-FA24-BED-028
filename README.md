# ECO346 Assignment 3: Remittances around the world
**Student:** FA24-BED-028 | **Language:** Python (geopandas) | **Focus country:** Barbados (BRB), k = 28

Run `python code/analysis.py` (needs internet; all files are read directly from the course repository). It prints every number below and writes the figures in `figures/`.

## Q1. From a raw World Bank file to a world map
**1.1** After reshaping to country-year and dropping rows with no Region in the metadata, **217 economies** remain, and **174** have a 2023 value. The join check matched 265 of the 266 codes in the raw file; the one unmatched code (INX) is not in the metadata, so it is dropped with the aggregates.

**1.2** Map units (out of 177) receiving a 2023 value:

| Key | Units with a value |
|---|---|
| ISO_A3 | 141 |
| ISO_A3_EH | 143 (best) |
| ADM0_A3 | 142 |

**1.3** Using ISO_A3_EH, the anti-joins leave 34 map units without a value and 31 World Bank economies without a map unit. Recoding **Kosovo** (`-99` on the map, `XKX` at the World Bank) gives **144 of 177** map units with a value.

*Why ISO_A3 misses two large countries / why many units still have no value (max 80 words):*
> ISO_A3 stores the placeholder code -99 for France and Norway, so neither matches the World Bank codes. ISO_A3_EH holds their real codes, which fixes this. Many map units still have no value for other reasons. The World Bank has no 2023 figure for some countries, such as Cuba and Iran. Some map units are territories or disputed areas the World Bank does not report, such as Greenland, Taiwan and Western Sahara. Antarctica has no data.

**1.4** Focus country **Barbados (BRB)**: 2023 value = **no value** (its 2023 entry is empty; the last value in the file for 2013 is 3.37% of GDP). It has **no map unit** after the join.

*Why Barbados has no map unit (one sentence):*
> Barbados has no map unit because it is a very small island, and the 110m-scale world map leaves out most small island states.

**1.5** Map: `figures/q1_remittances_2023_equal_earth.svg` (Equal Earth, EPSG:8857; Antarctica removed; sequential yellow-to-red palette; gray = no data).

## Q2. Projections change what a map says
**2.1** Share of total area by continent, Antarctica excluded (%):

| Continent | Web Mercator (EPSG:3857) | Equal Earth (EPSG:8857) |
|---|---|---|
| Africa | 10.2 | 22.2 |
| Asia | 14.4 | 23.1 |
| Europe | 31.1 | 17.1 |
| North America | 34.6 | 18.1 |
| Oceania | 3.3 | 6.3 |
| Seven seas (open ocean) | 0.0 | 0.0 |
| South America | 6.4 | 13.2 |

**2.2** Maps: `figures/q2_mercator_vs_equal_earth.svg` (Mercator on top, Equal Earth below).

**2.3** *Which projection for a choropleth and why (max 100 words, use the Africa and Europe numbers):*
> A choropleth should use an equal-area projection such as Equal Earth. Colour fills areas, so readers judge importance by how big a region looks. Web Mercator stretches areas away from the equator. In my numbers it gives Europe 31.1% of land area against 17.1% in Equal Earth, and it shrinks Africa to 10.2% against 22.2%. Africa really is larger than Europe, but Mercator makes it look much smaller. Equal Earth keeps area shares true, so the colours are not visually distorted.

## Q3. Mapping change, 2013 to 2023 (percentage points of GDP)
**3.1**
- Countries with a change on the map: **141** (167 in the full data; the rest are islands or states with no map unit).
- Countries on the map showing a **fall**: **57** (84 rose).
- Largest rise: **Nicaragua, +16.34 pp**. Largest fall: **Armenia, -13.32 pp**.
- Focus country (Barbados): **no change can be computed** (no 2023 value).

**3.2** Map: `figures/q3_change_2013_2023.svg` (diverging red-blue palette, midpoint 0, scale from -16.3 to +16.3).

**3.3** *Why the midpoint must be zero, and what happens if the sides differ in length (max 80 words):*
> Zero means no change, so it is the natural dividing point between a rise and a fall. If the midpoint is not zero, colours stop matching the sign: a small rise could look like a fall. If the two sides have different lengths, the same shade stands for different amounts of change on each side. A rise of 5 points and a fall of 5 points would look unequal, which biases the reader.

## Bonus. Dorling cartogram
Figure: `figures/bonus_dorling_cartogram.svg` (circle area = population 2023, colour = remittances % of GDP; positions from Equal Earth centroids; 144 countries).

*What it shows that the Q1 map hides (max 80 words):*
> The Q1 map gives space by land area, so huge, thinly populated countries such as Russia, Canada and Australia dominate, and small countries are nearly invisible. The Dorling cartogram sizes each country by population instead. India and China are the largest circles, and India (3.4%) and Pakistan (7.9%) show that big populations can depend meaningfully on remittances. China and the United States have very low shares.
