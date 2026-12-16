"""Check the browser's correlation code against an independent Python calculation.

The correlation engine (the `Stats` block between /*STATS-START*/ and /*STATS-END*/ in the page)
computes Pearson and Spearman correlations, population weighting, within-state comparison
(state fixed effects) and partial correlations holding controls constant. This script runs that
JavaScript on the real county data and recomputes the same numbers with numpy and scipy.

Usage: python3 tests/stats_crosscheck.py [page.html] [counties.csv]
Needs Node and the packages in pipeline/requirements.txt.
"""
import json, re, subprocess, sys, tempfile
import numpy as np
import pandas as pd
from scipy import stats

PAGE = sys.argv[1] if len(sys.argv) > 1 else "site/index.html"
CSV = sys.argv[2] if len(sys.argv) > 2 else "site/counties.csv"
CONTROLS = ["trump24", "ba_plus", "pct_nhwhite", "density", "med_income"]
PAIRS = [("discrim_minority", "trump24"), ("reduce_health_disparities", "le_gap_bw"), ("discrim_lgbtq", "ec"),
         ("reduce_policing_disparities", "police_rate"), ("uncomfortable_interaction", "ice_race_income")]

block = re.search(r"/\*STATS-START\*/(.*?)/\*STATS-END\*/", open(PAGE).read(), re.S).group(1)
js = block + r"""
const fs = require('fs');
const [csvPath, pairs, controls] = JSON.parse(process.argv[2]);
const lines = fs.readFileSync(csvPath, 'utf8').trim().split('\n');
const head = lines[0].split(','), rows = lines.slice(1).map(l => { const o = [], re = /("([^"]|"")*"|[^,]*)(,|$)/g; let m; while ((m = re.exec(l)) && o.length < head.length) o.push(m[1].replace(/^"|"$/g, '')); return o; });
const col = k => { const j = head.indexOf(k); return Float64Array.from(rows, r => r[j] === '' ? NaN : +r[j]); };
const lg = a => a.map(v => v > 0 ? Math.log10(v) : NaN);
const pop = col('pop'), st = rows.map(r => r[head.indexOf('st')]);
const out = {};
for (const [a, b] of pairs) {
  const x = col(a), y = col(b), ctr = controls.filter(c => c !== b).map(c => c === 'density' ? lg(col(c)) : col(c));
  out[a + '|' + b] = { simple: Stats.corr(x, y, {}).r, weighted: Stats.corr(x, y, { w: pop }).r, spearman: Stats.corr(x, y, { method: 'spearman' }).r,
    adjusted: Stats.corr(x, y, { w: pop, controls: ctr }).r, within_state: Stats.corr(x, y, { w: pop, controls: ctr, groups: st }).r };
}
console.log(JSON.stringify(out));
"""
with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
    f.write(js)
res = subprocess.run(["node", f.name, json.dumps([CSV, PAIRS, CONTROLS])], capture_output=True, text=True, check=True)
got = json.loads(res.stdout)

d = pd.read_csv(CSV, dtype={"fips": str})
d["density"] = np.log10(d["density"])


def wcorr(x, y, w):
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    return np.sum(w * (x - mx) * (y - my)) / np.sqrt(np.sum(w * (x - mx) ** 2) * np.sum(w * (y - my) ** 2))


def resid(y, X, w):
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    return y - X @ beta


worst = 0.0
for a, b in PAIRS:
    ctr = [c for c in CONTROLS if c != b]
    s = d[[a, b]].dropna()
    s2 = d[[a, b, "pop"]].dropna()
    s3 = d[[a, b, "pop", "st"] + ctr].dropna()
    w = s3["pop"].to_numpy(float)
    X = np.column_stack([np.ones(len(s3))] + [s3[c].to_numpy(float) for c in ctr])
    Xs = np.column_stack([pd.get_dummies(s3["st"]).to_numpy(float)] + [s3[c].to_numpy(float) for c in ctr])
    want = {
        "simple": np.corrcoef(s[a], s[b])[0, 1],
        "weighted": wcorr(s2[a].to_numpy(float), s2[b].to_numpy(float), s2["pop"].to_numpy(float)),
        "spearman": stats.spearmanr(s[a], s[b])[0],
        "adjusted": wcorr(resid(s3[a].to_numpy(float), X, w), resid(s3[b].to_numpy(float), X, w), w),
        "within_state": wcorr(resid(s3[a].to_numpy(float), Xs, w), resid(s3[b].to_numpy(float), Xs, w), w),
    }
    js_r = got[f"{a}|{b}"]
    diff = max(abs(want[k] - js_r[k]) for k in want)
    worst = max(worst, diff)
    print(f"{a} vs {b}: " + ", ".join(f"{k} {js_r[k]:+.4f}" for k in want) + f"  (max difference {diff:.1e})")

print(f"\nLargest difference between the page and Python: {worst:.1e}")
sys.exit(0 if worst < 1e-6 else 1)
