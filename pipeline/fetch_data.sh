#!/usr/bin/env bash
# Download every raw input the atlas is built from into data/raw/ (about 40 MB after filtering).
# Usage: bash pipeline/fetch_data.sh [raw_dir]
# Takes several minutes: the Census ACS tables are large national files that are filtered to county rows.
set -euo pipefail
RAW="${1:-data/raw}"
mkdir -p "$RAW/acs" "$RAW/cb"
dl() { echo "  $1"; curl -fsSL --retry 3 -o "$RAW/$1" "$2"; }
# data.humdata.org refuses requests without a browser-style User-Agent (and countyhealthrankings.org refuses them with one)
dlb() { echo "  $1"; curl -fsSL --retry 3 -A "Mozilla/5.0" -o "$RAW/$1" "$2"; }

echo "WISDOM county and state estimates (public ArcGIS layer behind the IDS map)"
LAYER="https://services9.arcgis.com/BFYSApPn519hzSD5/arcgis/rest/services/USA_Combined_Local_Joined_Q1/FeatureServer/0/query"
off=0
while :; do
  curl -fsSL --retry 3 -o "$RAW/wisdom_$off.json" \
    "$LAYER?where=1%3D1&outFields=*&returnGeometry=false&orderByFields=OBJECTID&resultOffset=$off&resultRecordCount=2000&f=json"
  n=$(python3 -I -c "import json,sys; print(len(json.load(open(sys.argv[1]))['features']))" "$RAW/wisdom_$off.json")
  echo "  wisdom_$off.json ($n rows)"
  [ "$n" -lt 2000 ] && break
  off=$((off + 2000))
done
python3 -I - "$RAW" <<'EOF'
import glob, json, sys
raw = sys.argv[1]
rows = []
for f in sorted(glob.glob(f"{raw}/wisdom_*.json"), key=lambda p: int(p.rsplit("_", 1)[1].split(".")[0])):
    rows += [x["attributes"] for x in json.load(open(f))["features"]]
if not any(r["Geography"] == "National" for r in rows):
    # The layer dropped its national row on 2026-12-17 (county and state values were unchanged), so the national
    # row alone is taken from the snapshot. Check docs/DATA.md before trusting it if county values have moved since.
    snap = json.load(open("data/snapshots/wisdom_rows_2026-11-24.json"))
    rows += [r for r in snap if r["Geography"] == "National"]
    print("  live layer has no national row: added it from data/snapshots/wisdom_rows_2026-11-24.json")
json.dump(rows, open(f"{raw}/wisdom_rows.json", "w"))
print(f"  wisdom_rows.json ({len(rows)} rows)")
EOF

echo "County boundaries, Census cartographic file 2024"
dl cb_county_5m.zip "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_5m.zip"
unzip -o -q "$RAW/cb_county_5m.zip" -d "$RAW/cb"

echo "American Community Survey 2020-2024 5-year tables (county rows only)"
for t in b01003 b15003 b19013 b17001 b03002 b05002 b19083 b19001 b19001h b19001b b01002 b25003; do
  curl -fsSL --retry 3 "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-$t.dat" \
    | awk -F'|' 'NR==1 || $1 ~ /^0500000US/' > "$RAW/acs/$t.dat"
  echo "  acs/$t.dat ($(($(wc -l < "$RAW/acs/$t.dat") - 1)) counties)"
done

echo "Other county data"
dl elec2024.csv "https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master/2024_US_County_Level_Presidential_Results.csv"
# countyhealthrankings.org sits behind a bot check that refuses curl (since Dec 2026). If this fails,
# open the URL in a normal browser and save the file as $RAW/chr2025.csv.
CHR_URL="https://www.countyhealthrankings.org/sites/default/files/media/document/analytic_data2025.csv"
[ -s "$RAW/chr2025.csv" ] && echo "  chr2025.csv (already here)" || dl chr2025.csv "$CHR_URL" || echo "  chr2025.csv BLOCKED: download $CHR_URL in a browser into $RAW/"
dlb sc_county.csv "https://data.humdata.org/dataset/85ee8e10-0c66-4635-b997-79b6fad44c71/resource/ec896b64-c922-4737-b759-e4bd7f73b8cc/download/social_capital_county.csv"
dl oa_county.csv "https://opportunityinsights.org/wp-content/uploads/2018/10/county_outcomes_simple.csv"
dl wapo.csv "https://raw.githubusercontent.com/washingtonpost/data-police-shootings/master/v2/fatal-police-shootings-data.csv"
dl svi2022.csv "https://svi.cdc.gov/Documents/Data/2022/csv/states_counties/SVI_2022_US_county.csv"
dl vera.csv "https://raw.githubusercontent.com/vera-institute/incarceration-trends/main/incarceration_trends_county.csv"

echo "FEMA National Risk Index, county table (FEMA's public ArcGIS layer; the zip download refuses connections)"
NRI="https://services.arcgis.com/XG15cJAlne2vxtgt/arcgis/rest/services/National_Risk_Index_Counties/FeatureServer/0/query"
NRI_F="STCOFIPS,NRI_VER,RISK_SCORE,SOVI_SCORE,RESL_SCORE,HWAV_RISKS,WFIR_RISKS,IFLD_RISKS"
off=0
while :; do
  curl -fsSL --retry 3 -o "$RAW/nri_$off.json" \
    "$NRI?where=1%3D1&outFields=$NRI_F&returnGeometry=false&orderByFields=STCOFIPS&resultOffset=$off&resultRecordCount=2000&f=json"
  n=$(python3 -I -c "import json,sys; print(len(json.load(open(sys.argv[1]))['features']))" "$RAW/nri_$off.json")
  echo "  nri_$off.json ($n rows)"
  [ "$n" -lt 2000 ] && break
  off=$((off + 2000))
done

echo "Search: city populations by county, and congressional districts (119th Congress)"
dl sub_est2024.csv "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024.csv"
dl cd119_county.txt "https://www2.census.gov/geo/docs/maps-data/data/rel2020/cd-sld/tab20_cd11920_county20_natl.txt"
dl cb_cd119_5m.zip "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_cd119_5m.zip"
unzip -o -q "$RAW/cb_cd119_5m.zip" -d "$RAW/cb"
echo "Done. Next: python3 -I pipeline/build_data.py $RAW site && python3 -I pipeline/build_search.py $RAW site && bash pipeline/build_geo.sh $RAW site"
