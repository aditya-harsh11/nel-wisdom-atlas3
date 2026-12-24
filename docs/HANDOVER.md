# Handover

Written 2026-12-16 by Alexander Mueller for Aditya, who is taking the project over. Randy Lee (Niedenthal Emotions Lab, UW–Madison) is the project contact.

## Where things stand

The live site is a single map page. It shows any of the 25 WISDOM survey items, or any of 60 outside county measures, for every U.S. county or state. Visitors can search for a place, zoom to a state, switch between a full 0–100% color scale and one fitted to the values on the map, and change the text size. A side panel shows the selected place's value and population, with its state and the U.S. for comparison.

The correlation analysis the project was set up for is **built but not on the live site**. The first version had a two-measure correlation view and a full correlation matrix. Both were taken off the live site on 2026-12-10 at the study lead's request, which was to keep the map as the main page and put correlations on a separate page. Their code is in [archive/v1-full-atlas-2026-11-24](../archive/v1-full-atlas-2026-11-24/), and the correlation engine itself is still inside `site/index.html` (the `Stats` block), unused.

## Version 3 (branch `wisdom-atlas3`, 2026-12-21, local only)

Built by Aditya from Markus Brauer's email of 2026-12-16 ("WISDOM - Logos, tabs, donations") and the meeting with Randy and Alexander the same day. Not pushed or published yet.

- **Look:** a white masthead with the institute's own logo (files sent by Markus, in `site/assets/`), a UW-red bar, Red Hat fonts and a dark footer. It follows UW–Madison's style without copying the university's site code. An "Unofficial preview" label and a footer line say it is not yet an official page. The page has one scrollbar: the side panels grow to full length, and on wide screens the map or chart stays in view beside them while you scroll.
- **The eight WISDOM tabs** sit in the red bar. Maps is this site. The other seven open the matching tab of ids.wisc.edu/wisdom in a new browser tab (links like `https://ids.wisc.edu/wisdom/?tab=faq#faq`). Feedback stays on the IDS site because it is too elaborate to rebuild.
- **Donate box** at the bottom of both pages, with the same wording and UW Foundation link as the IDS page.
- **Color scheme:** "1 Full scale / 2 Only values" is now "Color scheme: Absolute / Relative", in the legend under the map, with a "What is this?" pop-up.
- **Explore associations:** a link (since the second round, a red button in the side panel) opens `site/explore.html`, version 1's Correlate, Matrix and Data and methods views on their own page. It opens on a pair that covers nearly all 3,144 counties (proven diversity programs vs. racialized economic segregation) and started with a one-line warning that WISDOM values are modeled (removed in the second round). A place's "full profile" link opens the map at that place (`index.html?place=<FIPS>`).
- **Accessibility:** the faint grey labels are darker, so the automated scan passes on both pages.

## Version 3, second round (2026-12-22 meeting with Randy, local only)

- **Map page:** the Highest and Lowest lists are gone (feedback: the extremes are small counties and mislead). "Explore associations" is now a red button under the county, state and U.S. table.
- **Search** finds counties, states, cities and congressional districts. A city opens its county, with a line saying so (WISDOM has no city estimates). A district (type `WI-2`, `Wisconsin 2nd district` or `Ohio districts`) fades every other county, outlines the district, zooms to it and lists its counties with their values under the selected county's numbers; split counties show the share of their land inside. There is deliberately no single district value yet: Randy is asking Markus how county estimates should be combined. District lines are the 119th Congress's; several states redrew for 2026. Links like `index.html?place=5502` open a district.
- **Explore page:** the yellow "Read before quoting a number" line is removed (the Data and methods view still explains why WISDOM values follow demographics).
- **22 more outside measures** for the correlations: CDC Social Vulnerability Index (4), FEMA National Risk Index (heat, wildfire, flooding, overall risk, resilience), Vera Institute jail and prison rates and the Black-to-White jail ratio, and from County Health Rankings and the Census: unemployment, broadband, suicide, overdose and firearm deaths, food insecurity, frequent mental distress, fine-particle air pollution, median age, homeownership. Every original number is unchanged.
- **Not done:** Neighborhood Atlas (Area Deprivation Index) needs a sign-up and is by block group; Social Explorer is paid; the Justice Map is drawn from Census race and income data the atlas already has; there is no county violent crime measure (see `docs/DATA.md`). The GitHub repo is renamed to `wisdom-atlas`, as Randy asked; the site is at https://aditya-harsh11.github.io/wisdom-atlas/.

## The project's goal

Correlate the WISDOM county estimates with other county-level measures of bias, stigma and discrimination, following the method of published work that does this with Implicit Association Test (IAT) data. The end product is a public website where anyone can explore those correlations. The reference papers Randy supplied:

| Paper | What it did | What the atlas took from it |
| --- | --- | --- |
| Leitner, Hehman, Ayduk & Mendoza-Denton (2016), *Psychological Science* 27(10) | County racial attitudes against Black and White circulatory death rates | White–Black life expectancy gap; Black-to-White premature death ratio |
| Hehman, Flake & Calanchini (2018), *Social Psychological and Personality Science* 9(4) | Residents' regional racial bias against police use of lethal force beyond Black population share | Black over-representation in fatal police shootings, 2015–2024 |
| Henderson, Powers, Claibourn, Brown-Iannuzzi & Trawalter (2021), *PNAS* 118(42) | Confederate memorials against lynching victims, county level, 11 Southern states | Nothing yet: the memorial and lynching counts are not loaded |
| Zhang et al. (2023), *JAMA Oncology* 9(1) | Racial and economic segregation (Index of Concentration at the Extremes) against cancer mortality, state-clustered, population-weighted | The same segregation index from the Census; population weighting; within-state comparison |
| Chetty et al. (2022), *Nature* 608 | Social capital measured from Facebook friendships | Economic connectedness and six related measures; the Social Capital Atlas was the model for the site |

## The one finding everyone should know first

**WISDOM county values are modeled, not measured.** One national survey of 4,775 adults (Ipsos KnowledgePanel, July 2026) was turned into estimates for 3,144 counties with multilevel regression and post-stratification. That is about 1.5 respondents per county. Each county's value is predicted from the age, sex, race, education, income and 2024 vote of the people who live there, plus county education, diversity and density.

In this data, five county measures (2024 Trump vote share, bachelor's degree share, non-Hispanic White share, population density, median income) reproduce a **median of 94%** of the county-to-county variation in the 25 items, from 49% to 97% by item. The items also move together: a typical pair of items correlates at about 0.83 across counties.

So a raw correlation between a WISDOM item and an outside measure is mostly a correlation with vote and demographics. In the original matrix, the median correlation was 0.21 across 825 item-by-measure pairs. Holding those five measures constant cut it to 0.10. Any analysis or paper needs to lead with this, and the reference papers' IAT approach does not carry over directly, because IAT county scores come from real responses aggregated over very large samples.

## History

| Date | What happened |
| --- | --- |
| 2026-11-24 | Plan written. WISDOM data found: the official download was "under construction", so the estimates were read from the public ArcGIS layer behind the institute's map. |
| 2026-11-25 | Version 1 built and put at alexmueller07.github.io/wisdom-atlas: map, two-measure correlation view, correlation matrix, data and methods page. |
| 2026-12-10 | Randy shared it with the person running the study. Their feedback: make it look like a UW–Madison site; keep the map as the main page with correlations on a second page; a fixed blue-to-red "thermometer" scale plus a "customize your own map" option; less busy and friendlier for older readers, without losing anything; and an ADA accessibility audit. |
| 2026-12-10 | Version 2 built: a three-page accessible redesign with the customize panel, an embed page and an audit. Kept in [archive/v2-accessible-redesign-2026-12-10](../archive/v2-accessible-redesign-2026-12-10/). |
| 2026-12-10 | Alexander restored version 1, tried a full-screen variant of version 2 and dropped it, then made five edits to version 1. That is the live site now: correlation, matrix and methods views removed; a "1 Full scale / 2 Only values" switch; a simpler side panel; a red header; a text size control. |

The request to copy UW–Madison's site HTML, crest and footer exactly was declined: an exact copy of the university's site on a non-university address would pass as an official page. The legitimate route is for the institute's web contact to put the map inside a page on ids.wisc.edu, where the university's own web theme supplies the branding. Version 2 has an `embed/` page built for that.

## What the study lead asked for, against the live site

| Request | Live site | Where to find more |
| --- | --- | --- |
| UW–Madison look | Version 3: IDS logo, UW-red bar, Red Hat fonts, footer | Full university branding still needs the institute's web contact (above) |
| Map as the main page, correlations on a second page | Version 3: done (`explore.html`, linked from the map) | |
| Fixed blue-to-red scale plus "customize your own map" | A two-way switch (full scale or fitted). The default "Value" shading is light-to-dark blue, not blue-to-red | Version 2 has the blue-to-red standard scale and the full customize panel |
| Less busy, friendly for older readers | Simplified side panel and a text size control | Version 2 went further |
| ADA accessibility | One known automated failure, other gaps | [ACCESSIBILITY.md](ACCESSIBILITY.md) |

## Open items, in rough order

1. **Permission for the data.** The county estimates come from the institute's public map layer, not an official release. On 2026-12-16 the institute's data download was still "under construction". This repo is public and publishes those estimates (`site/` and `data/snapshots/`), as does the live site. Confirm with the WISDOM team (Markus Brauer and Angela Byars-Winston started the project) that this is acceptable, or make the repo private.
2. **Where the site lives.** It is on Alexander's personal site. Decide whether to serve it from this repo (see the README), from a lab or institute account, or inside ids.wisc.edu. Then remove the copy at alexmueller07.github.io/wisdom-atlas.
3. **Accessibility before any public launch.** See [ACCESSIBILITY.md](ACCESSIBILITY.md). The grey label fix is one line; keyboard access to the map and a table view are larger.
4. **Bring correlations back** as a second page, if the study lead still wants them. The engine is tested ([tests/stats_crosscheck.py](../tests/stats_crosscheck.py)), and version 1 has a working interface for it.
5. **Data still missing** for the reference-paper comparisons:
    - Project Implicit county averages for the race, sexuality and disability IATs. The public files are individual responses and need their own aggregation step.
    - FBI hate crime counts.
    - Confederate memorial counts (Southern Poverty Law Center) and lynching records (Equal Justice Initiative), for the Henderson comparison.
    - Uncertainty for the WISDOM estimates and checks against direct state survey averages. Both need the respondent-level file from the WISDOM team.
6. **Questions still open with the WISDOM team** from the original plan: the project brief mentioned about 32 survey items, but the institute's site publishes 25; whether there are unreleased items; and whether the respondent-level data can be shared.

## How the live page works

Everything is in `site/index.html`, about 830 lines. The parts, in order:

| Part | Where | What it does |
| --- | --- | --- |
| Styles | `<style>` at the top | Design tokens in `:root`. Font sizes are in `rem` so the text size control can scale them |
| Markup | `<header class="top">`, `<section id="v-map">` | Header with text size and county/state switches; left controls, map, right panel |
| `Stats` | between `/*STATS-START*/` and `/*STATS-END*/` | Correlation engine: weighted Pearson and Spearman, within-state demeaning, partial correlation by weighted least squares, state-cluster bootstrap intervals. Not used by the live page |
| `S` | `const S = {…}` | All page state: selected measure, geography, shading, scale range, text size, selected place |
| `mapColor()` | | Chooses the color scale. `S.mapRange` is `full` (0–100% for survey items, lowest to highest otherwise) or `fit` (2nd to 98th percentile) |
| `renderMap()`, `renderProfile()`, `renderDistrict()` | | Draw the map, legend, the side panel and, when a congressional district is picked, its county list |
| `searchAll()`, `parseDistrict()`, `loadSearch()` | | The Find a place box: counties, states, cities (`places.json`) and districts (`districts.json`, outlines in `cd.json`), loaded on first use |
| `wire()` | | Connects every control |
| `start()` | bottom | Loads the four data files, then draws |

The two `window.claude?.hot` lines at the very end come from the page's first home as a Claude artifact. They do nothing in a normal browser and can be deleted. The text size choice is saved in the browser under the key `wisdom-atlas-text`.

## Access to hand over

- **This repo** belongs to alexmueller07 and is public. Add Aditya as a collaborator (Settings, then Collaborators) or transfer it (Settings, then Transfer ownership).
- **The live copy** is in the alexmueller07.github.io repo. Only Alexander can change or remove it.
- **Claude workspace items** Aditya cannot see unless they are shared with him: the first published version of the atlas as a Claude page, and the accessibility audit document for version 2. Everything in them that still matters is in this repo.
