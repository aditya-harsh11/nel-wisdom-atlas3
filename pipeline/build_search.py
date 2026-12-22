"""Build the search lists for the map: cities and congressional districts.

Usage: python3 -I build_search.py <raw_dir> <site_dir>
Writes:
  places.json     every incorporated U.S. city, town and village with the county (or counties) it lies in
  districts.json  every congressional district of the 119th Congress with the counties it covers
District shapes (cd.json) are built by build_geo.sh.
"""
import json, re, sys
import pandas as pd

RAW, SITE = sys.argv[1], sys.argv[2]

counties = pd.read_csv(f"{SITE}/counties.csv", dtype=str, usecols=["fips", "name", "st", "pop"])
cpop = dict(zip(counties["fips"], pd.to_numeric(counties["pop"]).fillna(0)))
fips_ok = set(counties["fips"])
st_of = {f[:2]: s for f, s in zip(counties["fips"], counties["st"])}

# ---------------------------------------------------------------- cities (Census city and town population estimates, 2024)
e = pd.read_csv(f"{RAW}/sub_est2024.csv", dtype=str, encoding="latin-1")
e["pop"] = pd.to_numeric(e["POPESTIMATE2024"], errors="coerce")
# A, B, C are active places. F marks the "(balance)" part of a merged city-county (Indianapolis, Nashville,
# Louisville, Augusta, Athens, Butte) and N is Washington, DC: both are what people search for.
e = e[e["FUNCSTAT"].isin(["A", "B", "C", "F", "N"]) & (e["STATE"].astype(int) <= 56)]
place_key = e["STATE"] + e["PLACE"]
totals = e[e["SUMLEV"] == "162"].set_index(place_key[e["SUMLEV"] == "162"])
parts = e[e["SUMLEV"] == "157"].assign(key=place_key, fips=e["STATE"] + e["COUNTY"])
parts = parts[parts["fips"].isin(fips_ok)]

# Census type words are lower case ("Carson City" is a name, "Madison city" a type)
TYPE = re.compile(r"\s+(city|town|village|borough|municipality|city and borough|urban county|metro township|"
                  r"consolidated government|unified government|metropolitan government|metro government|corporation)"
                  r"(\s+\(balance\))?$")
def clean(name):
    name = re.sub(r"\s+\(balance\)$", "", name)
    name = re.sub(r"^(.*?)[-/].*(metropolitan|metro|consolidated|unified) government$", r"\1", name, flags=re.I)
    return TYPE.sub("", name).strip()

rows = []
for key, grp in parts.groupby("key"):
    if key not in totals.index:
        continue
    t = totals.loc[key]
    grp = grp.sort_values("pop", ascending=False)
    cs = grp["fips"].tolist()
    tot = grp["pop"].sum()
    main_share = round(float(grp["pop"].iloc[0] / tot), 2) if tot > 0 else 1.0
    rows.append([clean(t["NAME"]), st_of[key[:2]], cs[0], int(t["pop"]) if pd.notna(t["pop"]) else 0, cs[1:], main_share,
                 t["FUNCSTAT"], re.sub(r"\s+\(balance\)$", "", t["NAME"])])
# a "(balance)" row that repeats an active place of the same name (Milford, CT) is dropped
active = {(r[0], r[1]) for r in rows if r[6] != "F"}
rows = [r for r in rows if not (r[6] == "F" and (r[0], r[1]) in active)]
# New York City's boroughs are counties, but people search for them by borough name
for boro, f in [("Manhattan", "36061"), ("Brooklyn", "36047"), ("Queens", "36081"), ("The Bronx", "36005"), ("Staten Island", "36085")]:
    rows.append([boro, "NY", f, int(cpop[f]), [], 1.0, "S", boro])
# Honolulu is not incorporated: the estimates file lists it as "Urban Honolulu CDP" (status S, like the many
# "Balance of … County" rows), so it is added on its own.
hnl = pd.read_csv(f"{RAW}/sub_est2024.csv", dtype=str, encoding="latin-1").query('SUMLEV == "162" and NAME == "Urban Honolulu CDP"')
assert len(hnl) == 1
rows.append(["Honolulu", "HI", "15003", int(hnl["POPESTIMATE2024"].iloc[0]), [], 1.0, "S", "Urban Honolulu"])
rows.sort(key=lambda r: -r[3])
# the same cleaned name twice in one state (a city and a town of the same name): keep the Census name with its type
seen = {}
for r in rows:
    seen[(r[0], r[1])] = seen.get((r[0], r[1]), 0) + 1
def alias(name):
    """A second name the search treats as exact: Lexington for Lexington-Fayette, Macon for Macon-Bibb County,
    Boise for Boise City, Ventura for San Buenaventura (Ventura)."""
    m = re.search(r"\(([^)]+)\)", name)
    if m: return m.group(1)
    if name == "New York": return "NYC"
    if re.search(r"[-/]", name): return re.split(r"[-/]", name)[0].strip()
    if name.endswith(" City") and len(name) > 5: return name[:-5]
    return ""
for r in rows:
    full = r.pop(); r.pop()
    if seen[(r[0], r[1])] > 1:
        r[0] = full
    r.append(alias(r[0]))
json.dump(dict(vintage="Census Bureau city and town population estimates, July 2024",
               cols=["name", "st", "county", "pop", "also", "share_in_county", "alias"], rows=rows),
          open(f"{SITE}/places.json", "w"), separators=(",", ":"))
print("places", len(rows), "names shared within a state", sum(1 for v in seen.values() if v > 1))

# ---------------------------------------------------------------- congressional districts, 119th Congress
r = pd.read_csv(f"{RAW}/cd119_county.txt", sep="|", dtype=str, encoding="utf-8-sig")
r = r[r["GEOID_CD119_20"].notna() & r["GEOID_COUNTY_20"].notna()]
r = r[~r["GEOID_CD119_20"].str.endswith("ZZ")]
r["land"] = pd.to_numeric(r["AREALAND_PART"]); r["cland"] = pd.to_numeric(r["AREALAND_COUNTY_20"])
r = r[(r["land"] > 0) & (r["GEOID_CD119_20"].str[:2].astype(int) <= 56)]
# The relationship file uses 2020 county codes. Connecticut replaced its counties with planning regions in 2022,
# so for Connecticut the overlap is measured from the district and county shapes instead.
r = r[~r["GEOID_COUNTY_20"].str.startswith("09")]
# slivers under half a percent of a county's land are boundary noise, not part of the district
# (a small share of a huge county can still be a town: CA-40 holds Chino Hills, 0.2% of San Bernardino County)
MIN_SHARE, MIN_LAND = 0.005, 2e6   # share of the county's land, square meters
cover = {gid: [[c, round(float(l / cl), 3)] for c, l, cl in zip(g["GEOID_COUNTY_20"], g["land"], g["cland"])
               if c in fips_ok and (l / cl >= MIN_SHARE or l >= MIN_LAND)]
         for gid, g in r.groupby("GEOID_CD119_20")}

import shapefile
from shapely.geometry import shape
def shapes(path, key):
    sf = shapefile.Reader(path); flds = [f[0] for f in sf.fields[1:]]
    return {dict(zip(flds, sr.record))[key]: shape(sr.shape.__geo_interface__) for sr in sf.iterShapeRecords()}
cty = {k: v for k, v in shapes(f"{RAW}/cb/cb_2024_us_county_5m.shp", "GEOID").items() if k.startswith("09")}
cds = shapes(f"{RAW}/cb/cb_2024_us_cd119_5m.shp", "GEOID")
for gid, g in cds.items():
    if gid.startswith("09"):
        cover[gid] = [[c, round(g.intersection(p).area / p.area, 3)] for c, p in cty.items() if g.intersection(p).area / p.area >= MIN_SHARE]

districts = []
for gid in sorted(cover):
    if int(gid[:2]) > 56 or gid.endswith("ZZ"):
        continue
    cs = sorted(cover[gid], key=lambda x: -x[1])
    districts.append(dict(id=gid, st=st_of[gid[:2]], n=int(gid[2:]), c=cs))
json.dump(dict(vintage="119th Congress (2025–2027)", source="Census Bureau 2020 congressional district to county relationship file, 119th Congress",
               note="Share is the share of the county's land inside the district.", d=districts),
          open(f"{SITE}/districts.json", "w"), separators=(",", ":"))
print("districts", len(districts), "states", len({d['st'] for d in districts}))
