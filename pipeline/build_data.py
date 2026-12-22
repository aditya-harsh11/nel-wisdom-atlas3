"""Build the atlas data bundle: counties.csv, states.csv, catalog.json.

Usage: python3 -I build_data.py <raw_dir> <site_dir>
Every input is a file downloaded from its primary source (see catalog 'sources').
"""
import csv, json, sys, math, datetime
import numpy as np
import pandas as pd
import shapefile
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

RAW, SITE = sys.argv[1], sys.argv[2]
NA = float("nan")

# ---------------------------------------------------------------- geography
sf = shapefile.Reader(f"{RAW}/cb/cb_2024_us_county_5m.shp")
flds = [f[0] for f in sf.fields[1:]]
geo_rows, polys = [], []
for sr in sf.iterShapeRecords():
    rec = dict(zip(flds, sr.record))
    if int(rec["STATEFP"]) > 56:
        continue
    geo_rows.append(dict(fips=rec["GEOID"], name=rec["NAMELSAD"], st=rec["STUSPS"],
                         state=rec["STATE_NAME"], land_sqmi=rec["ALAND"] / 2.58999e6))
    polys.append(shape(sr.shape.__geo_interface__))
base = pd.DataFrame(geo_rows).set_index("fips").sort_index()
fips_of_poly = [g["fips"] for g in geo_rows]
assert len(base) == 3144, len(base)

# ---------------------------------------------------------------- WISDOM
W = json.load(open(f"{RAW}/wisdom_rows.json"))
WISDOM_ITEMS = [
 # key, short label, section, exact wording, response scale
 ("discrim_minority", "Discrimination against racial minorities is serious", "problem",
  "Is discrimination against racial/ethnic minority groups a serious problem in the US today?", "yes"),
 ("discrim_women", "Discrimination against women is serious", "problem",
  "Is discrimination against women a serious problem in the US today?", "yes"),
 ("discrim_religious", "Discrimination against religious minorities is serious", "problem",
  "Is discrimination against religious minorities (for example Jews, Muslims) a serious problem in the US today?", "yes"),
 ("discrim_disability", "Discrimination against people with disabilities is serious", "problem",
  "Is discrimination against people with disabilities a serious problem in the US today?", "yes"),
 ("discrim_lgbtq", "Discrimination against LGBTQ people is serious", "problem",
  "Is discrimination against LGBTQ people a serious problem in the US today?", "yes"),
 ("discrim_immigrant", "Discrimination against immigrants is serious", "problem",
  "Is discrimination against immigrants a serious problem in the US today?", "yes"),
 ("diversity_success", "Diversity helps companies succeed", "belief",
  "Diversity of employee backgrounds – including race, gender, age, and life experiences – helps companies be more successful.", "agree"),
 ("white_discrim_equal", "White people face as much discrimination", "belief",
  "White people face as much discrimination as people of color in the U.S. today.", "agree"),
 ("racial_disparities_societal", "Racial disparities are caused by society", "belief",
  "What are racial disparities in education and wealth due to? (slider from individual factors to societal factors)", "slider"),
 ("favor_di_programs", "In favor of proven diversity programs", "policy",
  "I am in favor of diversity and inclusion programs that have been shown to be effective in rigorous evaluation studies.", "agree"),
 ("fund_disparity_research", "Fund research on reducing disparities", "policy",
  "We should fund more research on the best methods to reduce disparities between groups defined by race, gender, and other demographic characteristics.", "agree"),
 ("training_blame_white", "Diversity training blames White people", "policy",
  "Many diversity training workshops blame White people or try to make them feel guilty.", "agree"),
 ("favor_protection_policies", "Protect minorities from discrimination", "policy",
  "I am in favor of policies that protect members of minority groups from discrimination.", "agree"),
 ("affordable_housing_integration", "Affordable housing for racial integration", "policy",
  "It is important to develop affordable housing options in middle-class neighborhoods to promote racial integration.", "agree"),
 ("schools_not_teach_racism", "Schools need not teach history of racism", "policy",
  "Public schools should not be required to teach the history of racism and discrimination in the U.S.", "agree"),
 ("reduce_policing_disparities", "Reduce racial disparities in policing", "policy",
  "I support policies aimed at reducing racial disparities in policing.", "agree"),
 ("reduce_health_disparities", "Reduce racial disparities in health", "policy",
  "I support policies aimed at reducing racial disparities in health outcomes.", "agree"),
 ("equal_access_employment", "Equal access to employment", "policy",
  "I support policies that promote equality of access to employment regardless of race, gender, religion, disabilities, and sexual orientation.", "agree"),
 ("welcoming_environment", "I create a welcoming environment", "behavior",
  "I frequently try to create a welcoming environment for individuals from other racial groups in my community.", "agree"),
 ("confront_discrimination", "I would confront a friend who discriminates", "behavior",
  "I would confront a friend if they discriminated against someone else.", "agree"),
 ("hesitant_biased_company", "Hesitant to work for a biased company", "behavior",
  "I would be hesitant to apply for a job at a company that is known to be biased against a particular social group defined by race, gender, or another demographic characteristic.", "agree"),
 ("uncomfortable_interaction", "Uncomfortable interacting with other races", "behavior",
  "I feel uncomfortable interacting with people whose race or cultural background is different from my own.", "agree"),
 ("officials_equal_opportunity", "Officials should legislate equal access", "act",
  "Elected officials should put forth legislation that ensures equal access to personal and professional opportunity.", "agree"),
 ("leaders_accountable_inclusion", "Leaders accountable for inclusion", "act",
  "Leaders in organizations should be held accountable for fostering an inclusive workplace culture and achieving measurable diversity goals.", "agree"),
 ("bothered_white_minority", "Bothered by White people becoming a minority", "change",
  "I am bothered by the projection that White people will eventually be a numerical minority in the U.S.", "agree"),
]
wkeys = [w[0] for w in WISDOM_ITEMS]
wc = pd.DataFrame([r for r in W if r["Geography"] == "County"])
wc["fips"] = wc["GEOID"].map(lambda g: f"{int(g):05d}")
wc = wc.set_index("fips")[wkeys] * 100
ws = pd.DataFrame([r for r in W if r["Geography"] == "State"]).drop_duplicates("GEOID")
ws["sfips"] = ws["GEOID"].map(lambda g: f"{int(g):02d}")
ws = ws.set_index("sfips")[wkeys] * 100
wn = [r for r in W if r["Geography"] == "National"][0]
national = {k: round(wn[k] * 100, 1) for k in wkeys}
assert set(wc.index) == set(base.index), set(wc.index) ^ set(base.index)
assert len(ws) == 51, len(ws)

# ---------------------------------------------------------------- ACS 2020-2024
def acs(table):
    d = pd.read_csv(f"{RAW}/acs/{table}.dat", sep="|", dtype=str)
    d["fips"] = d["GEO_ID"].str[-5:]
    d = d.set_index("fips")
    d = d[[c for c in d.columns if "_E" in c]].apply(pd.to_numeric, errors="coerce")
    d = d.where(d > -1e8)  # Census jam values
    return d

a = pd.concat([acs(t) for t in ["b01003", "b15003", "b19013", "b17001", "b03002", "b05002",
                                 "b19083", "b19001", "b19001h", "b19001b", "b01002", "b25003"]], axis=1)
a = a.reindex(base.index)
counts = pd.DataFrame(index=base.index)
counts["pop"] = a["B01003_E001"]
counts["land"] = base["land_sqmi"]
counts["ed_den"] = a["B15003_E001"]
counts["ed_ba"] = a[["B15003_E022", "B15003_E023", "B15003_E024", "B15003_E025"]].sum(axis=1, min_count=4)
counts["pov_den"] = a["B17001_E001"]; counts["pov_num"] = a["B17001_E002"]
counts["race_den"] = a["B03002_E001"]
for nm, col in [("nhw", "003"), ("nhb", "004"), ("aian", "005"), ("asian", "006"), ("nhpi", "007"),
                ("other", "008"), ("multi", "009"), ("hisp", "012")]:
    counts[nm] = a[f"B03002_E{col}"]
counts["fb_den"] = a["B05002_E001"]; counts["fb_num"] = a["B05002_E013"]
counts["hh"] = a["B19001_E001"]
counts["hh_lo"] = a[[f"B19001_E{i:03d}" for i in (2, 3, 4, 5)]].sum(axis=1, min_count=4)
counts["hh_hi"] = a[[f"B19001_E{i:03d}" for i in (14, 15, 16, 17)]].sum(axis=1, min_count=4)
counts["hh_w_hi"] = a[[f"B19001H_E{i:03d}" for i in (14, 15, 16, 17)]].sum(axis=1, min_count=4)
counts["hh_b_lo"] = a[[f"B19001B_E{i:03d}" for i in (2, 3, 4, 5)]].sum(axis=1, min_count=4)
counts["medinc_x_pop"] = a["B19013_E001"] * counts["pop"]
counts["gini_x_pop"] = a["B19083_E001"] * counts["pop"]
counts["age_x_pop"] = a["B01002_E001"] * counts["pop"]
counts["tenure_den"] = a["B25003_E001"]; counts["owner"] = a["B25003_E002"]

def acs_measures(c):
    """Same formulas for a county row or a state sum of counts."""
    m = pd.DataFrame(index=c.index)
    m["pop"] = c["pop"]
    m["density"] = c["pop"] / c["land"]
    m["ba_plus"] = 100 * c["ed_ba"] / c["ed_den"]
    m["med_income"] = c["medinc_x_pop"] / c["pop"]
    m["poverty"] = 100 * c["pov_num"] / c["pov_den"]
    m["pct_nhwhite"] = 100 * c["nhw"] / c["race_den"]
    m["pct_black"] = 100 * c["nhb"] / c["race_den"]
    m["pct_hispanic"] = 100 * c["hisp"] / c["race_den"]
    m["pct_foreign"] = 100 * c["fb_num"] / c["fb_den"]
    shares = np.stack([(c[k] / c["race_den"]).to_numpy(float)
                       for k in ["nhw", "nhb", "aian", "asian", "nhpi", "other", "multi", "hisp"]])
    m["diversity_index"] = 100 * (1 - (shares ** 2).sum(axis=0))
    m["gini"] = c["gini_x_pop"] / c["pop"]
    m["ice_race_income"] = (c["hh_w_hi"] - c["hh_b_lo"]) / c["hh"]
    m["ice_income"] = (c["hh_hi"] - c["hh_lo"]) / c["hh"]
    m["med_age"] = c["age_x_pop"] / c["pop"]
    m["owner_occ"] = 100 * c["owner"] / c["tenure_den"]
    return m

county = acs_measures(counts)
sgroup = base["st"]
sfips_of = pd.Series(base.index.str[:2], index=base.index)
state_counts = counts.groupby(sfips_of).sum(min_count=1)
state = acs_measures(state_counts)

# ---------------------------------------------------------------- 2024 presidential vote
e = pd.read_csv(f"{RAW}/elec2024.csv", dtype={"county_fips": str})
e["sf"] = e["county_fips"].str[:2]
ec = e.set_index("county_fips")
county["trump24"] = (100 * ec["votes_gop"] / ec["total_votes"]).reindex(base.index)
es = e.groupby("sf")[["votes_gop", "total_votes"]].sum()
state["trump24"] = (100 * es["votes_gop"] / es["total_votes"]).reindex(state.index)

# ---------------------------------------------------------------- County Health Rankings 2025
rd = csv.reader(open(f"{RAW}/chr2025.csv", encoding="utf-8-sig"))
h1 = next(rd); h2 = next(rd)
chr_ = pd.DataFrame(list(rd), columns=h2).set_index("fipscode")
def cv(code):
    return pd.to_numeric(chr_[code], errors="coerce")
CHR = {
 "life_exp": cv("v147_rawvalue"),
 "prem_mort": cv("v127_rawvalue"),
 "le_gap_bw": cv("v147_race_white") - cv("v147_race_black"),
 "prem_ratio_bw": cv("v127_race_black") / cv("v127_race_white"),
 "infant_mort": cv("v129_rawvalue"),
 "uninsured": 100 * cv("v085_rawvalue"),
 "mental_days": cv("v042_rawvalue"),
 "child_pov": 100 * cv("v024_rawvalue"),
 "inc_ratio_bw": cv("v063_race_black") / cv("v063_race_white"),
 "seg_bw": cv("v141_rawvalue"),
 "school_seg": cv("v167_rawvalue"),
 "turnout": 100 * cv("v177_rawvalue"),
 "pay_gap": cv("v151_rawvalue"),
 "homicide": cv("v015_rawvalue"),
 "unemployment": 100 * cv("v023_rawvalue"),
 "broadband": 100 * cv("v166_rawvalue"),
 "suicide": cv("v161_rawvalue"),
 "overdose": cv("v138_rawvalue"),
 "firearm_deaths": cv("v148_rawvalue"),
 "food_insecure": 100 * cv("v139_rawvalue"),
 "mental_distress": 100 * cv("v145_rawvalue"),
 "air_pm25": cv("v125_rawvalue"),
}
chr_state_fips = {f"{int(k):02d}000": f"{int(k):02d}" for k in state.index}
for k, s in CHR.items():
    county[k] = s.reindex(base.index)
    st_vals = s.reindex(list(chr_state_fips.keys()))
    st_vals.index = [chr_state_fips[i] for i in st_vals.index]
    state[k] = st_vals.reindex(state.index)   # CHR publishes its own state values

# ---------------------------------------------------------------- Social Capital Atlas (Chetty et al. 2022)
sc = pd.read_csv(f"{RAW}/sc_county.csv")
sc["fips"] = sc["county"].map(lambda v: f"{int(v):05d}")
sc = sc.set_index("fips")
SC = {"ec": "ec_county", "exposure": "exposure_grp_mem_county", "friend_bias": "bias_grp_mem_county",
      "clustering": "clustering_county", "support_ratio": "support_ratio_county",
      "volunteering": "volunteering_rate_county", "civic_orgs": "civic_organizations_county"}
for k, col in SC.items():
    v = pd.to_numeric(sc[col], errors="coerce")
    if k == "volunteering":
        v = v * 100
    if k == "civic_orgs":
        v = v * 1000
    county[k] = v.reindex(base.index)

# ---------------------------------------------------------------- Opportunity Atlas
oa = pd.read_csv(f"{RAW}/oa_county.csv")
oa["fips"] = (oa["state"] * 1000 + oa["county"]).map(lambda v: f"{int(v):05d}")
oa = oa.set_index("fips")
county["mobility"] = (100 * oa["kfr_pooled_pooled_p25"]).reindex(base.index)
county["mobility_gap_bw"] = (100 * (oa["kfr_white_pooled_p25"] - oa["kfr_black_pooled_p25"])).reindex(base.index)

# ---------------------------------------------------------------- Police killings (Washington Post Fatal Force, 2015-2024)
wp = pd.read_csv(f"{RAW}/wapo.csv")
wp["year"] = wp["date"].str[:4].astype(int)
wp = wp[(wp["year"] >= 2015) & (wp["year"] <= 2024)]
n_years = 10
tree = STRtree(polys)
hits = []
for lon, lat in zip(wp["longitude"], wp["latitude"]):
    f = None
    if not (pd.isna(lon) or pd.isna(lat)):
        p = Point(float(lon), float(lat))
        for i in tree.query(p):
            if polys[i].contains(p):
                f = fips_of_poly[i]; break
    hits.append(f)
wp["fips"] = hits
# fallback for records without coordinates: match the county name within the state
import re
def norm(n):
    n = re.sub(r"\s+(County|Parish|Borough|Census Area|Municipality|City and Borough|Planning Region)$", "", str(n), flags=re.I)
    return re.sub(r"[^a-z]", "", n.lower())
name_ix = {}
for f, r in base.iterrows():
    name_ix.setdefault((r["st"], norm(r["name"])), []).append(f)
def by_name(row):
    c = name_ix.get((row["state"], norm(row["county"])), [])
    return c[0] if len(c) == 1 else None
miss = wp["fips"].isna() & wp["county"].notna()
wp.loc[miss, "fips"] = wp[miss].apply(by_name, axis=1)
wp_located = wp.dropna(subset=["fips"])
tot = wp_located.groupby("fips").size().reindex(base.index).fillna(0)
county["police_rate"] = 1e6 * tot / county["pop"] / n_years
race_known = wp_located[wp_located["race"].notna() & (wp_located["race"] != "")]
known = race_known.groupby("fips").size().reindex(base.index).fillna(0)
black = race_known[race_known["race"].str.contains("B")].groupby("fips").size().reindex(base.index).fillna(0)
disp = 100 * black / known.where(known >= 10) - county["pct_black"]
county["police_black_disp"] = disp
police_meta = dict(total=int(len(wp)), located=int(len(wp_located)),
                   counties_with_disp=int(disp.notna().sum()))

# ---------------------------------------------------------------- CDC/ATSDR Social Vulnerability Index 2022
svi = pd.read_csv(f"{RAW}/svi2022.csv", dtype={"FIPS": str})
svi = svi.set_index(svi["FIPS"].str.zfill(5))
SVI = {"svi": "RPL_THEMES", "svi_ses": "RPL_THEME1", "svi_household": "RPL_THEME2", "svi_housing": "RPL_THEME4"}
for k, col in SVI.items():
    v = pd.to_numeric(svi[col], errors="coerce")
    county[k] = (100 * v.where(v >= 0)).reindex(base.index)   # -999 marks missing

# ---------------------------------------------------------------- FEMA National Risk Index
import glob
nri_rows = []
for f in sorted(glob.glob(f"{RAW}/nri_*.json")):
    nri_rows += [x["attributes"] for x in json.load(open(f))["features"]]
nri = pd.DataFrame(nri_rows).drop_duplicates("STCOFIPS").set_index("STCOFIPS")
nri_version = str(nri["NRI_VER"].dropna().iloc[0])
NRI = {"nri_risk": "RISK_SCORE", "nri_resilience": "RESL_SCORE", "heat_risk": "HWAV_RISKS",
       "wildfire_risk": "WFIR_RISKS", "flood_risk": "IFLD_RISKS"}
for k, col in NRI.items():
    county[k] = pd.to_numeric(nri[col], errors="coerce").reindex(base.index)

# ---------------------------------------------------------------- Vera Institute Incarceration Trends, 2019
# 2019 is the last year before COVID-era releases and has the widest coverage (prison data stops after 2019).
vr = pd.read_csv(f"{RAW}/vera.csv", low_memory=False)
vr = vr[vr["year"] == 2019].copy()
vr["fips"] = vr["county_fips"].map(lambda v: f"{int(v):05d}")
vr = vr.set_index("fips")
VCOLS = ["total_jail_pop", "total_pop_15to64", "black_jail_pop", "black_pop_15to64",
         "white_jail_pop", "white_pop_15to64", "total_prison_pop"]
vc = vr[VCOLS].apply(pd.to_numeric, errors="coerce").reindex(base.index)
def jail_measures(c):
    m = pd.DataFrame(index=c.index)
    m["jail_rate"] = 1e5 * c["total_jail_pop"] / c["total_pop_15to64"]
    ok = (c["black_pop_15to64"] >= 1000) & (c["white_pop_15to64"] >= 1000) & (c["white_jail_pop"] > 0)
    m["jail_ratio_bw"] = ((c["black_jail_pop"] / c["black_pop_15to64"]) /
                          (c["white_jail_pop"] / c["white_pop_15to64"])).where(ok)
    m["prison_rate"] = 1e5 * c["total_prison_pop"] / c["total_pop_15to64"]
    return m
jm = jail_measures(vc)
for k in jm.columns:
    county[k] = jm[k]

# ---------------------------------------------------------------- state values for county-only sources
W_ONLY = list(SC.keys()) + ["mobility", "mobility_gap_bw", "police_rate", "police_black_disp"] + list(SVI) + list(NRI)
for k in W_ONLY:
    v, w = county[k], county["pop"]
    ok = v.notna() & w.notna()
    num = (v[ok] * w[ok]).groupby(sfips_of[ok]).sum()
    den = w[ok].groupby(sfips_of[ok]).sum()
    state[k] = (num / den).reindex(state.index)
# police measures are exact at state level, recompute from counts
st_tot = tot.groupby(sfips_of).sum()
state["police_rate"] = 1e6 * st_tot / state["pop"] / n_years
st_known = known.groupby(sfips_of).sum(); st_black = black.groupby(sfips_of).sum()
state["police_black_disp"] = 100 * st_black / st_known.where(st_known >= 10) - state["pct_black"]
# jail and prison measures from summed counts, over counties that report (unified-jail states have none)
vc_st = vc.dropna(subset=["total_pop_15to64"]).groupby(sfips_of).sum(min_count=1)
for col in ["total_jail_pop", "black_jail_pop", "white_jail_pop", "total_prison_pop"]:
    has = vc[col].notna()
    vc_st[col] = vc.loc[has, col].groupby(sfips_of[has]).sum()
    pop_col = {"total_jail_pop": "total_pop_15to64", "total_prison_pop": "total_pop_15to64",
               "black_jail_pop": "black_pop_15to64", "white_jail_pop": "white_pop_15to64"}[col]
    vc_st[col + "_den"] = vc.loc[has, pop_col].groupby(sfips_of[has]).sum()
js = pd.DataFrame(index=state.index)
js["jail_rate"] = 1e5 * vc_st["total_jail_pop"] / vc_st["total_jail_pop_den"]
# the ratio uses one set of counties: those reporting both Black and White jail counts
both = vc[["black_jail_pop", "white_jail_pop"]].notna().all(axis=1)
bw = vc[both].groupby(sfips_of[both])[["black_jail_pop", "black_pop_15to64", "white_jail_pop", "white_pop_15to64"]].sum()
js["jail_ratio_bw"] = ((bw["black_jail_pop"] / bw["black_pop_15to64"]) /
                       (bw["white_jail_pop"] / bw["white_pop_15to64"])).where(bw["black_pop_15to64"] >= 1000)
js["prison_rate"] = 1e5 * vc_st["total_prison_pop"] / vc_st["total_prison_pop_den"]
for k in js.columns:
    state[k] = js[k].reindex(state.index)

county = pd.concat([wc.reindex(base.index), county], axis=1)
state = pd.concat([ws.reindex(state.index), state], axis=1)

# ---------------------------------------------------------------- catalog
GROUPS = [
 dict(id="problem", kind="wisdom", label="Is discrimination a serious problem?"),
 dict(id="belief", kind="wisdom", label="Beliefs about diversity and disparities"),
 dict(id="policy", kind="wisdom", label="Support for policies"),
 dict(id="behavior", kind="wisdom", label="Self-reported behavior"),
 dict(id="act", kind="wisdom", label="Who should act?"),
 dict(id="change", kind="wisdom", label="Demographic change"),
 dict(id="context", kind="outside", label="Politics and demographics"),
 dict(id="structure", kind="outside", label="Segregation and inequality"),
 dict(id="health", kind="outside", label="Health"),
 dict(id="social", kind="outside", label="Social capital"),
 dict(id="mobility", kind="outside", label="Economic mobility"),
 dict(id="policing", kind="outside", label="Policing and incarceration"),
 dict(id="vulnerability", kind="outside", label="Social vulnerability"),
 dict(id="climate", kind="outside", label="Climate and natural hazards"),
]
SOURCES = {
 "wisdom": dict(name="Wisconsin Diversity Opinion Maps (WISDOM)", org="Institute for Diversity Science, UW–Madison",
                vintage="Ipsos KnowledgePanel survey, July 2026 (n = 4,775), MRP estimates",
                url="https://ids.wisc.edu/wisdom/",
                note="Modeled share of adults who agree. Read from the public map layer; the official data download has not been released yet."),
 "acs": dict(name="American Community Survey 5-year estimates", org="U.S. Census Bureau", vintage="2020–2024",
             url="https://www.census.gov/programs-surveys/acs", note="Tables B01002, B01003, B03002, B05002, B15003, B17001, B19001, B19001B, B19001H, B19013, B19083, B25003."),
 "vote": dict(name="2024 presidential returns by county", org="Compiled by T. McGovern from state reporting", vintage="2024",
              url="https://github.com/tonmcg/US_County_Level_Election_Results_08-24", note="Alaska reports by election district, so Alaska boroughs have no value."),
 "chr": dict(name="County Health Rankings analytic data", org="University of Wisconsin Population Health Institute", vintage="2025 release",
             url="https://www.countyhealthrankings.org/", note="Race-specific values are suppressed where counts are small."),
 "sca": dict(name="Social Capital Atlas", org="Chetty et al. (2022), Opportunity Insights and Meta", vintage="2022 release",
             url="https://www.socialcapital.org/", note="Uses 2018 county boundaries, so Connecticut planning regions have no value."),
 "oa": dict(name="Opportunity Atlas county outcomes", org="Opportunity Insights", vintage="1978–83 birth cohorts",
            url="https://www.opportunityatlas.org/", note="Uses 2010 county boundaries."),
 "wapo": dict(name="Fatal Force database", org="The Washington Post", vintage="2015–2024",
              url="https://github.com/washingtonpost/data-police-shootings",
              note="Fatal police shootings, placed in counties by their coordinates."),
 "svi": dict(name="Social Vulnerability Index", org="CDC/ATSDR", vintage="2022 (built from ACS 2018–2022)",
             url="https://www.atsdr.cdc.gov/place-health/php/svi/", note="Percentile ranks among all counties. State values are population-weighted county averages."),
 "nri": dict(name="National Risk Index", org="FEMA", vintage=nri_version,
             url="https://hazards.fema.gov/nri/", note="Scores are percentiles among all counties. Read from FEMA's public map layer. State values are population-weighted county averages."),
 "vera": dict(name="Incarceration Trends", org="Vera Institute of Justice", vintage="2019",
              url="https://github.com/vera-institute/incarceration-trends",
              note="Jail and prison populations per 100,000 residents aged 15–64. Uses pre-2022 county lines, so Connecticut has no value; states with unified jail systems report no county jails."),
}
def V(key, label, group, unit, dec, src, desc, **kw):
    d = dict(key=key, label=label, group=group, unit=unit, dec=dec, src=src, desc=desc); d.update(kw); return d
VARS = [V(k, lab, sec, "%", 1, "wisdom",
          {"yes": "Estimated share of adults answering yes.",
           "agree": "Estimated share of adults who somewhat agree, agree or strongly agree.",
           "slider": "Estimated share of adults placing the slider on the societal side of the midpoint."}[sc_],
          q=q, nat=national[k]) for k, lab, sec, q, sc_ in WISDOM_ITEMS]
VARS += [
 V("trump24", "Trump vote share, 2024", "context", "%", 1, "vote", "Share of all presidential votes cast for Donald Trump in 2024."),
 V("ba_plus", "Adults with a bachelor's degree", "context", "%", 1, "acs", "Share of adults 25 and older with a bachelor's degree or higher."),
 V("med_income", "Median household income", "context", "$", 0, "acs", "Median household income in the past 12 months."),
 V("poverty", "Poverty rate", "context", "%", 1, "acs", "Share of people below the federal poverty line."),
 V("density", "Population density", "context", "per sq mi", 1, "acs", "Residents per square mile of land. Analysed on a log scale.", log=True),
 V("pct_nhwhite", "Non-Hispanic White residents", "context", "%", 1, "acs", "Share of residents who are non-Hispanic White."),
 V("pct_black", "Black residents", "context", "%", 1, "acs", "Share of residents who are non-Hispanic Black."),
 V("pct_hispanic", "Hispanic residents", "context", "%", 1, "acs", "Share of residents who are Hispanic or Latino."),
 V("pct_foreign", "Foreign-born residents", "context", "%", 1, "acs", "Share of residents born outside the United States."),
 V("diversity_index", "Racial and ethnic diversity index", "context", "/100", 1, "acs", "Chance that two residents picked at random belong to different racial or ethnic groups."),
 V("ice_race_income", "Racialized economic segregation (ICE)", "structure", "", 3, "acs",
   "Index of Concentration at the Extremes: high-income White households minus low-income Black households, over all households. From −1 (deprived) to +1 (privileged). The exposure in Zhang et al. (2023)."),
 V("ice_income", "Income concentration (ICE)", "structure", "", 3, "acs", "Households earning $100,000 or more minus households under $25,000, over all households."),
 V("seg_bw", "Black/White residential segregation", "structure", "/100", 1, "chr", "Dissimilarity index: share of either group that would have to move for an even spread."),
 V("school_seg", "School segregation", "structure", "", 2, "chr", "How unevenly students of different races are spread across schools. 0 is even, 1 is fully segregated."),
 V("gini", "Income inequality (Gini)", "structure", "", 3, "acs", "Gini index of household income. 0 is perfect equality."),
 V("inc_ratio_bw", "Black-to-White household income ratio", "structure", "×", 2, "chr", "Median Black household income divided by median White household income."),
 V("pay_gap", "Women's pay per dollar of men's", "structure", "$", 2, "chr", "Women's median earnings for each dollar of men's median earnings."),
 V("life_exp", "Life expectancy", "health", "yrs", 1, "chr", "Average years a person can expect to live."),
 V("prem_mort", "Premature death rate", "health", "per 100k", 0, "chr", "Age-adjusted deaths before age 75 per 100,000 residents."),
 V("le_gap_bw", "White–Black life expectancy gap", "health", "yrs", 1, "chr", "White life expectancy minus Black life expectancy. The outcome family in Leitner et al. (2016)."),
 V("prem_ratio_bw", "Black-to-White premature death ratio", "health", "×", 2, "chr", "Black premature death rate divided by the White rate."),
 V("infant_mort", "Infant mortality", "health", "per 1k", 1, "chr", "Infant deaths per 1,000 live births."),
 V("uninsured", "Uninsured under 65", "health", "%", 1, "chr", "Share of residents under 65 without health insurance."),
 V("mental_days", "Poor mental health days", "health", "days", 1, "chr", "Average mentally unhealthy days reported in the past 30."),
 V("child_pov", "Children in poverty", "health", "%", 1, "chr", "Share of people under 18 in poverty."),
 V("homicide", "Homicide rate", "health", "per 100k", 1, "chr", "Deaths by homicide per 100,000 residents."),
 V("ec", "Economic connectedness", "social", "", 2, "sca", "How many high-income friends low-income residents have, relative to an even mix. The headline measure in Chetty et al. (2022)."),
 V("exposure", "Exposure to high-income people", "social", "", 2, "sca", "Share of high-income people in low-income residents' groups, relative to an even mix."),
 V("friend_bias", "Friending bias", "social", "", 3, "sca", "How much less low-income residents befriend the high-income people they are exposed to."),
 V("clustering", "Friendship clustering", "social", "", 3, "sca", "How often two friends of a person are friends with each other."),
 V("support_ratio", "Support ratio", "social", "", 2, "sca", "Share of friendships where the pair has at least one friend in common."),
 V("volunteering", "Volunteering rate", "social", "%", 1, "sca", "Share of Facebook users in volunteering or activism groups."),
 V("civic_orgs", "Civic organizations", "social", "per 1k", 2, "sca", "Facebook pages of civic organizations per 1,000 users."),
 V("turnout", "Voter turnout", "social", "%", 1, "chr", "Share of citizens 18 and older who voted in the 2020 presidential election."),
 V("mobility", "Upward mobility", "mobility", "pctile", 1, "oa", "Average adult income percentile of children raised by parents at the 25th percentile."),
 V("mobility_gap_bw", "White–Black mobility gap", "mobility", "pctile", 1, "oa", "White minus Black adult income percentile for children raised at the 25th percentile."),
 V("police_rate", "Fatal police shootings", "policing", "per 1M/yr", 2, "wapo", "People shot and killed by police per million residents per year, 2015–2024."),
 V("police_black_disp", "Black over-representation in police shootings", "policing", "pts", 1, "wapo",
   "Black share of people shot and killed by police minus the Black share of residents. Shown where at least 10 deaths have a known race. The outcome family in Hehman et al. (2018)."),
 V("med_age", "Median age", "context", "yrs", 1, "acs", "Median age of residents. State values are population-weighted county medians."),
 V("owner_occ", "Homeownership", "context", "%", 1, "acs", "Share of occupied homes lived in by their owner."),
 V("unemployment", "Unemployment rate", "context", "%", 1, "chr", "Share of the labor force aged 16 and older that is unemployed."),
 V("broadband", "Broadband access", "context", "%", 1, "chr", "Share of households with a broadband internet connection."),
 V("suicide", "Suicide rate", "health", "per 100k", 1, "chr", "Age-adjusted deaths by suicide per 100,000 residents."),
 V("overdose", "Drug overdose deaths", "health", "per 100k", 1, "chr", "Drug overdose deaths per 100,000 residents."),
 V("firearm_deaths", "Firearm deaths", "health", "per 100k", 1, "chr", "Deaths by firearms, including homicides, suicides and accidents, per 100,000 residents."),
 V("food_insecure", "Food insecurity", "health", "%", 1, "chr", "Share of residents without reliable access to enough food."),
 V("mental_distress", "Frequent mental distress", "health", "%", 1, "chr", "Share of adults reporting 14 or more mentally unhealthy days a month."),
 V("jail_rate", "Jail population", "policing", "per 100k", 0, "vera", "People held in local jails per 100,000 residents aged 15–64, 2019. Very high rates usually mean a small county whose jail holds people from elsewhere."),
 V("jail_ratio_bw", "Black-to-White jail rate ratio", "policing", "×", 2, "vera", "Black jail rate divided by the White jail rate, 2019. Shown where both groups have at least 1,000 residents aged 15–64."),
 V("prison_rate", "Prison population", "policing", "per 100k", 0, "vera", "People from the county held in state prison per 100,000 residents aged 15–64, 2019. Small counties can show extreme rates."),
 V("svi", "Social Vulnerability Index", "vulnerability", "pctile", 1, "svi", "Overall CDC vulnerability ranking from 16 Census measures. 100 is the most vulnerable county."),
 V("svi_ses", "Socioeconomic vulnerability", "vulnerability", "pctile", 1, "svi", "SVI theme for poverty, unemployment, housing cost, education and health insurance."),
 V("svi_household", "Household vulnerability", "vulnerability", "pctile", 1, "svi", "SVI theme for age, disability, single-parent homes and limited English."),
 V("svi_housing", "Housing and transportation vulnerability", "vulnerability", "pctile", 1, "svi", "SVI theme for multi-unit and mobile homes, crowding, no vehicle and group quarters."),
 V("nri_resilience", "Community resilience", "vulnerability", "pctile", 1, "nri", "FEMA's rating of a community's ability to prepare for and recover from hazards. 100 is the most resilient."),
 V("nri_risk", "Natural hazard risk", "climate", "pctile", 1, "nri", "FEMA's overall risk score across 18 natural hazards, combining expected losses, vulnerability and resilience."),
 V("heat_risk", "Heat wave risk", "climate", "pctile", 1, "nri", "FEMA's risk score for heat waves."),
 V("wildfire_risk", "Wildfire risk", "climate", "pctile", 1, "nri", "FEMA's risk score for wildfires."),
 V("flood_risk", "Inland flooding risk", "climate", "pctile", 1, "nri", "FEMA's risk score for river and inland flooding."),
 V("air_pm25", "Air pollution (fine particles)", "climate", "µg/m³", 1, "chr", "Average daily density of fine particulate matter (PM2.5)."),
]
var_keys = [v["key"] for v in VARS]
for v in VARS:
    assert v["key"] in county.columns and v["key"] in state.columns, v["key"]

# coverage + summary printed for the build log
cov = {k: int(county[k].notna().sum()) for k in var_keys}
for v in VARS:
    v["n"] = cov[v["key"]]

def rnd(x, dec):
    return "" if (x is None or (isinstance(x, float) and math.isnan(x)) or not np.isfinite(x)) else f"{x:.{dec}f}"

def write(df, names, sts, path, id_name):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([id_name, "name", "st", "pop"] + var_keys)
        for i in df.index:
            w.writerow([i, names[i], sts[i], rnd(df.at[i, "pop"], 0)] +
                       [rnd(df.at[i, v["key"]], v["dec"] + (1 if v["src"] != "wisdom" else 0)) for v in VARS])

write(county, base["name"], base["st"], f"{SITE}/counties.csv", "fips")
st_name = base.groupby(sfips_of)["state"].first(); st_abbr = base.groupby(sfips_of)["st"].first()
write(state, st_name, st_abbr, f"{SITE}/states.csv", "fips")

# share of county-to-county variation in each WISDOM item reproduced by the five default controls (plain OLS)
ctl = county[["trump24", "ba_plus", "pct_nhwhite", "med_income"]].copy(); ctl["logdens"] = np.log10(county["density"])
r2s = []
for k in wkeys:
    ok = ctl.notna().all(axis=1) & county[k].notna()
    Xm = np.column_stack([np.ones(ok.sum()), ctl[ok].to_numpy(float)]); yv = county.loc[ok, k].to_numpy(float)
    beta, *_ = np.linalg.lstsq(Xm, yv, rcond=None); r2s.append(1 - np.var(yv - Xm @ beta) / np.var(yv))
r2 = dict(min=round(float(min(r2s)), 3), median=round(float(np.median(r2s)), 3), max=round(float(max(r2s)), 3))
print("R2 on five controls", r2)

catalog = dict(
    built=datetime.date.today().isoformat(), r2=r2,
    groups=GROUPS, sources=SOURCES, vars=VARS,
    controls=["trump24", "ba_plus", "pct_nhwhite", "density", "med_income"],
    police=police_meta,
)
json.dump(catalog, open(f"{SITE}/catalog.json", "w"), indent=1)

print("counties", county.shape, "states", state.shape)
print(county[var_keys[25:]].describe().T[["count", "mean", "min", "max"]].round(3).to_string())
print("police", police_meta)
print("state check WI:", state.loc["55", ["discrim_minority", "trump24", "ba_plus", "life_exp", "ec", "police_rate"]].round(2).to_dict())
print("county check Dane:", county.loc["55025", ["discrim_minority", "trump24", "ba_plus", "med_income", "pct_nhwhite", "ice_race_income", "life_exp", "ec", "mobility", "police_rate"]].round(3).to_dict())
