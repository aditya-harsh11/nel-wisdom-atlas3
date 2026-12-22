# WISDOM Correlation Atlas

An interactive county and state map of the **Wisconsin Diversity Opinion Maps (WISDOM)**, the Institute for Diversity Science's estimates of what U.S. adults think about diversity and discrimination. The site also carries 60 outside county measures (vote, Census demographics, health, segregation, social capital, mobility, policing and incarceration, social vulnerability, climate and natural hazards) for the correlation work the project was set up to do.

It is an unofficial prototype built for Randy Lee and the WISDOM project team. It is not a product of the Institute for Diversity Science or UW–Madison.

- **Live now:** https://alexmueller07.github.io/wisdom-atlas/ (served from Alexander Mueller's personal site, not from this repo; see [Hosting](#hosting))
- **WISDOM itself:** https://ids.wisc.edu/wisdom/

## Start here

| If you want to… | Read |
| --- | --- |
| Understand where the project stands and what is left to do | [docs/HANDOVER.md](docs/HANDOVER.md) |
| Know where every number comes from, and its limits | [docs/DATA.md](docs/DATA.md) |
| Know what is and is not accessible yet | [docs/ACCESSIBILITY.md](docs/ACCESSIBILITY.md) |
| See the earlier versions (correlation views, accessible redesign) | [archive/README.md](archive/README.md) |

## What is in this repo

```
site/                 The site. Static files, no build step.
  index.html          The map page: styles, markup and JavaScript in one file
  explore.html        "Explore associations": scatterplot, correlation matrix, data and methods
  frame.css           Shared header, WISDOM tabs, donate box and footer for both pages
  assets/             Institute for Diversity Science logos (from the institute)
  counties.csv        3,144 counties x 85 measures (25 WISDOM items + 60 outside measures)
  states.csv          51 states (incl. DC) x the same 85 measures
  catalog.json        Labels, units, groups, survey wording and sources for every measure
  geo.json            County shapes as TopoJSON, already projected (Albers USA)
  places.json         Cities and towns with their counties, for the search box
  districts.json      Congressional districts (119th Congress) with the counties they cover
  cd.json             Congressional district outlines, same projection as geo.json
pipeline/             Rebuilds the data files from their public sources
  fetch_data.sh       Downloads every raw input into data/raw/
  build_data.py       Merges them into counties.csv, states.csv and catalog.json
  build_search.py     Builds places.json and districts.json
  build_geo.sh        Builds geo.json and cd.json from the Census shapefiles
data/snapshots/       The WISDOM estimates as downloaded on 2026-11-24 (in case the source changes)
tests/
  check_site.js       Loads the site in a headless browser, tests every control, runs an accessibility scan
  stats_crosscheck.py Checks the page's correlation code against numpy and scipy
archive/              Earlier versions of the site, kept for their code
.github/workflows/    Publishes site/ to GitHub Pages (once Pages is switched on)
```

## Run it locally

```bash
python3 -m http.server 8000 --directory site
# open http://localhost:8000
```

Opening `index.html` straight from disk does not work, because the page loads its data files over HTTP.

## Rebuild the data

```bash
pip install -r pipeline/requirements.txt
npm install
bash pipeline/fetch_data.sh                 # about 110 MB, several minutes
python3 -I pipeline/build_data.py data/raw site
python3 -I pipeline/build_search.py data/raw site
bash pipeline/build_geo.sh                  # only if the county or district shapes need rebuilding
```

countyhealthrankings.org now blocks scripted downloads, so `fetch_data.sh` may ask you to save `analytic_data2025.csv` from a browser into `data/raw/`. The December 2026 rebuild left every one of the original 63 columns unchanged and added 22; see `docs/DATA.md`.

## Test

```bash
npm install && npx playwright install chromium
npm test              # site checks; screenshots land in tests/out/
npm run test:stats    # correlation code vs. Python, should report differences around 1e-15
```

`npm test` checks both pages, including an automated WCAG 2.1 AA scan of each. All checks pass on the `wisdom-atlas3` branch.

## Hosting

The live copy sits in the `wisdom-atlas/` folder of the [alexmueller07.github.io](https://github.com/alexmueller07/alexmueller07.github.io) repo. To serve the site from this repo instead:

1. In this repo, go to Settings, then Pages, and set Source to **GitHub Actions**.
2. In the Actions tab, run **Deploy site** once. After that, every push that changes `site/` redeploys it.
3. The site will then live at `https://<owner>.github.io/WISDOM-Correlation-Atlas/`.

The page tells search engines not to index it (`<meta name="robots" content="noindex, nofollow">`). Remove that line when the project is ready to be found.

## Libraries

Loaded from CDNs at run time: [D3](https://d3js.org) 7.9.0 and [topojson-client](https://github.com/topojson/topojson-client) 3.0.2 from cdnjs, and the Red Hat Display and Red Hat Text fonts (the fonts UW–Madison uses) from Google Fonts. Nothing else.
