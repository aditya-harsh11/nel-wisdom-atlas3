#!/usr/bin/env bash
# Download every raw input the atlas is built from into data/raw/ (about 40 MB after filtering).
# Usage: bash pipeline/fetch_data.sh [raw_dir]
# Takes several minutes: the Census ACS tables are large national files that are filtered to county rows.
set -euo pipefail
RAW="${1:-data/raw}"
mkdir -p "$RAW/acs" "$RAW/cb"
dl() { echo "  $1"; curl -fsSL --retry 3 -o "$RAW/$1" "$2"; }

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
json.dump(rows, open(f"{raw}/wisdom_rows.json", "w"))
print(f"  wisdom_rows.json ({len(rows)} rows)")
EOF

echo "County boundaries, Census cartographic file 2024"
dl cb_county_5m.zip "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_5m.zip"
unzip -o -q "$RAW/cb_county_5m.zip" -d "$RAW/cb"

echo "American Community Survey 2020-2024 5-year tables (county rows only)"
for t in b01003 b15003 b19013 b17001 b03002 b05002 b19083 b19001 b19001h b19001b; do
  curl -fsSL --retry 3 "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-$t.dat" \
    | awk -F'|' 'NR==1 || $1 ~ /^0500000US/' > "$RAW/acs/$t.dat"
  echo "  acs/$t.dat ($(($(wc -l < "$RAW/acs/$t.dat") - 1)) counties)"
done

echo "Other county data"
dl elec2024.csv "https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master/2024_US_County_Level_Presidential_Results.csv"
dl chr2025.csv "https://www.countyhealthrankings.org/sites/default/files/media/document/analytic_data2025.csv"
dl sc_county.csv "https://data.humdata.org/dataset/85ee8e10-0c66-4635-b997-79b6fad44c71/resource/ec896b64-c922-4737-b759-e4bd7f73b8cc/download/social_capital_county.csv"
dl oa_county.csv "https://opportunityinsights.org/wp-content/uploads/2018/10/county_outcomes_simple.csv"
dl wapo.csv "https://raw.githubusercontent.com/washingtonpost/data-police-shootings/master/v2/fatal-police-shootings-data.csv"
echo "Done. Next: python3 -I pipeline/build_data.py $RAW site"
