# Earlier versions

Neither version here is live. They are kept because each has working code the live site no longer carries. The full commit history of both is in the [alexmueller07.github.io](https://github.com/alexmueller07/alexmueller07.github.io) repo (commits `459f5da` and `c4ac541`).

## v1-full-atlas-2026-11-24

The first version, as published on 2026-11-25. One page with four views:

- **Map**, much like the live site.
- **Correlate:** any two measures on a scatterplot, with population weighting, rank correlation, within-state comparison, controls you can hold constant, and a step-by-step view of how the correlation changes. Intervals come from resampling whole states.
- **Matrix:** every WISDOM item against every outside measure, raw or adjusted.
- **Data and methods:** sources, caveats and how each reference paper maps onto the tool. It also lets a visitor load their own county CSV.

To run it, copy `index.html` into a folder with the four data files from `site/` and serve that folder. The data files have not changed since this version.

## v2-accessible-redesign-2026-12-10

The redesign made after the study lead's feedback: a map page with a fixed blue-to-red standard scale and a "Customize your own map" panel, a separate correlations page, an About page, and an `embed/` page with no header or footer for placing the map inside a university page. Built for WCAG 2.1 AA: keyboard map controls, a table view, screen reader announcements, larger type (Atkinson Hyperlegible).

`src/` holds the shared stylesheet and scripts; `build_site.py` writes the pages. To build it:

```bash
python3 -I archive/v2-accessible-redesign-2026-12-10/build_site.py \
  archive/v2-accessible-redesign-2026-12-10/src site \
  archive/v1-full-atlas-2026-11-24/index.html /tmp/v2
python3 -m http.server 8000 --directory /tmp/v2
```

The third argument is where the build copies the correlation engine from.
