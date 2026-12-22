#!/usr/bin/env bash
# Build site/geo.json: simplified, pre-projected (Albers USA) county shapes as TopoJSON, keyed by 5-digit FIPS.
# Needs data/raw/cb from fetch_data.sh and `npm install` (for mapshaper).
# Usage: bash pipeline/build_geo.sh [raw_dir] [site_dir]
set -euo pipefail
RAW="${1:-data/raw}"
SITE="${2:-site}"
npx mapshaper "$RAW/cb/cb_2024_us_county_5m.shp" \
  -filter 'parseInt(STATEFP) <= 56' \
  -proj albersusa \
  -simplify 12% keep-shapes \
  -clean \
  -each 'id=GEOID' \
  -filter-fields GEOID \
  -rename-layers counties \
  -o "$SITE/geo.json" format=topojson quantization=8000 id-field=GEOID

# Congressional district outlines (119th Congress), same projection, drawn over a selected district.
npx mapshaper "$RAW/cb/cb_2024_us_cd119_5m.shp" \
  -filter 'parseInt(STATEFP) <= 56' \
  -proj albersusa \
  -simplify 12% keep-shapes \
  -clean \
  -each 'id=GEOID' \
  -filter-fields GEOID \
  -rename-layers districts \
  -o "$SITE/cd.json" format=topojson quantization=8000 id-field=GEOID
