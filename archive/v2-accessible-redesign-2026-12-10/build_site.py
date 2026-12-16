"""Assemble the static site from src/ and the data bundle.

Usage: python3 -I build_site.py <src_dir> <data_dir> <old_index_html> <out_dir>
"""
import html, json, os, re, shutil, sys

SRC, DATA, OLD, OUT = sys.argv[1:5]
cat = json.load(open(f"{DATA}/catalog.json"))
esc = html.escape

D3 = '<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>'
TOPO = '<script src="https://cdnjs.cloudflare.com/ajax/libs/topojson/3.0.2/topojson.min.js"></script>'

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>@@TITLE@@</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="@@BASE@@atlas.css">
</head>
"""

CHROME_TOP = """<body>
<a class="skip" href="#main">Skip to main content</a>
<header class="site">
  <p class="proto">Prototype for review. This is not an official University of Wisconsin–Madison website.</p>
  <div class="wrap hrow">
    <a class="brand" href="@@BASE@@"><span class="b1">WISDOM Map Explorer</span><span class="b2">A prototype built on the Wisconsin Diversity Opinion Maps</span></a>
    <nav aria-label="Main">
      <ul>
        <li><a href="@@BASE@@"@@CUR_MAP@@>Map</a></li>
        <li><a href="@@BASE@@correlations/"@@CUR_CORR@@>Compare with other data</a></li>
        <li><a href="@@BASE@@about/"@@CUR_ABOUT@@>About the data</a></li>
      </ul>
    </nav>
  </div>
</header>
"""

CHROME_BOTTOM = """<footer class="site">
  <div class="wrap fgrid">
    <div><h2>About this prototype</h2><p>A working draft that shows how the Wisconsin Diversity Opinion Maps could be explored. It is not published or endorsed by the university.</p></div>
    <div><h2>Data</h2><ul><li><a href="https://ids.wisc.edu/wisconsin-diversity-maps/">Wisconsin Diversity Opinion Maps</a>, Institute for Diversity Science</li><li><a href="@@BASE@@about/">Sources and methods</a></li></ul></div>
    <div><h2>Accessibility</h2><p>This site aims to meet WCAG 2.1 Level AA. <a href="@@BASE@@about/#accessibility">See what has been checked</a>. To report a barrier, contact the project team through the <a href="https://ids.wisc.edu/">Institute for Diversity Science</a>.</p></div>
  </div>
</footer>
"""

SHARED_END = """<div id="live" class="sr-only" role="status" aria-live="polite"></div>
<div id="copybox" role="dialog" aria-modal="true" aria-labelledby="copy-h"><div class="card"><h2 id="copy-h">Copy this data</h2><p>Your browser blocked automatic copying. Select the text below and copy it.</p><label for="copytext" class="sr-only">Data to copy</label><textarea id="copytext" readonly></textarea><div><button type="button" class="btn primary" id="copyclose">Close</button></div></div></div>
"""

MAP_MAIN = """<main id="main">
<div class="wrap">
  @@MAP_INTRO@@
  <p id="loading" role="status">Loading the map…</p>
  <noscript><p>This map needs JavaScript. The underlying estimates are on the <a href="https://ids.wisc.edu/wisconsin-diversity-maps/">Wisconsin Diversity Opinion Maps</a> page.</p></noscript>
  <div id="app" class="stack" style="gap:20px" hidden>
    <form class="card controls" id="controls" aria-label="Map settings">
      <div class="field"><label for="mapvar">Choose a question</label><select id="mapvar"></select></div>
      <div class="field"><span class="flabel" id="geo-l">Show</span><div class="seg" id="geo" role="group" aria-labelledby="geo-l"><button type="button" data-v="county" aria-pressed="true">Counties</button><button type="button" data-v="state" aria-pressed="false">States</button></div></div>
      <div class="field"><label for="statefilter">Zoom to a state</label><select id="statefilter"></select></div>
      <div class="field"><label for="search">Find a place</label><input type="search" id="search" placeholder="Type a county or state" autocomplete="off" aria-describedby="search-help"><span id="search-help" class="sr-only">Type at least two letters. Matching places appear as buttons after this field.</span><div class="results" id="results" hidden></div></div>
    </form>

    <div class="mapgrid">
      <section class="card mapcard" aria-labelledby="map-h">
        <div><h2 id="map-h"></h2><p id="map-sub" class="hint"></p></div>
        <div class="mapwrap">
          <svg id="map" viewBox="0 0 975 610" role="img" aria-labelledby="map-h" aria-describedby="map-desc" tabindex="0"></svg>
          <div class="zoombtns"><button type="button" class="btn" id="zin" aria-label="Zoom in">+</button><button type="button" class="btn" id="zout" aria-label="Zoom out">−</button><button type="button" class="btn txt" id="zreset">Reset</button></div>
        </div>
        <p id="map-desc" class="sr-only"></p>
        <p class="readout" id="readout" aria-hidden="true">Point at the map to read a place. Click a place to select it.</p>
        <div class="legendbox"><div id="legend"></div><p id="legend-note" class="hint"></p></div>
      </section>
      <section class="card placecard" id="place" aria-labelledby="place-h"><h2 id="place-h">Loading</h2></section>
    </div>

    <details class="panel" id="customize">
      <summary>Customize your own map</summary>
      <div class="body">
        <p>The standard map uses the same colors for every question, so one map can be compared with another. Change any setting below to make your own version. Nothing here changes the numbers, only how they are colored.</p>
        <div class="cgrid">
          <div class="field"><label for="c-pal">Colors</label><select id="c-pal"><option value="std">Blue to red (standard)</option><option value="rdbu">Blue to red</option><option value="puor">Purple to orange (easier with color blindness)</option><option value="blues">Light to dark blue</option><option value="viridis">Yellow to dark purple (prints well in grey)</option></select></div>
          <div class="field"><label for="c-range">What the colors cover</label><select id="c-range"><option value="standard">The full scale, 0% to 100% (standard)</option><option value="fit">Only the values on this map (more contrast)</option><option value="custom">A range I choose</option></select></div>
          <div class="field" id="c-minmax" hidden><div class="two"><div class="field"><label for="c-min">Lowest value</label><input type="number" id="c-min" step="any" inputmode="decimal"></div><div class="field"><label for="c-max">Highest value</label><input type="number" id="c-max" step="any" inputmode="decimal"></div></div></div>
          <div class="field"><label for="c-center">Where the middle color sits</label><select id="c-center"><option value="mid">The middle of the range (standard)</option><option value="us">The U.S. value</option></select></div>
          <div class="field"><label for="c-steps">Color steps</label><select id="c-steps"><option value="0">Smooth blend (standard)</option><option value="5">5 separate colors</option><option value="7">7 separate colors</option></select></div>
          <label class="chk" for="c-rev"><input type="checkbox" id="c-rev"><span>Flip the colors</span></label>
        </div>
        <div class="row"><button type="button" class="btn primary" id="c-reset">Back to the standard map</button><span id="c-status" role="status"></span></div>
      </div>
    </details>
    <details class="panel" id="allq"><summary>All 25 questions for <span class="pn">the selected place</span></summary><div class="body" id="allq-body"></div></details>
    <details class="panel" id="other"><summary>Health, income and other data for <span class="pn">the selected place</span></summary><div class="body" id="other-body"></div></details>
    <details class="panel" id="ranks"><summary>Highest and lowest places</summary><div class="body" id="ranks-body"></div></details>
    <details class="panel" id="tablev"><summary>See this map as a table</summary><div class="body" id="table-body"></div></details>
    @@EMBED_NOTE@@
  </div>
</div>
</main>
"""

MAP_INTRO = """<h1>How Americans see diversity and discrimination, place by place</h1>
  <p class="lede">Choose a survey question to see the estimated share of adults who agree in every county and state. Click a place, or search for it, to see its numbers.</p>"""

CORR_MAIN = """<main id="main">
<div class="wrap">
  <h1>Compare the survey with other county data</h1>
  <p class="lede">See whether places where more adults agree with a survey question also differ on health, income, segregation or policing. These are patterns between places. They do not show that one thing causes another.</p>
  <p id="loading" role="status">Loading the data…</p>
  <noscript><p>This page needs JavaScript.</p></noscript>
  <div id="app" class="stack" style="gap:20px" hidden>
    <div class="card row" style="gap:16px 28px">
      <div class="field"><span class="flabel" id="view-l">View</span><div class="seg" id="view" role="group" aria-labelledby="view-l"><button type="button" data-v="pair" aria-pressed="true">Compare two measures</button><button type="button" data-v="grid" aria-pressed="false">Every comparison at once</button></div></div>
      <div class="field"><span class="flabel" id="geo-l">Use</span><div class="seg" id="geo" role="group" aria-labelledby="geo-l"><button type="button" data-v="county" aria-pressed="true">Counties</button><button type="button" data-v="state" aria-pressed="false">States</button></div></div>
    </div>
    <div class="cgrid2">
      <div class="side">
        <div class="card stack" id="pick">
          <h2>Pick two measures</h2>
          <div class="field"><label for="xvar">Across the bottom</label><select id="xvar"></select></div>
          <div class="field"><label for="yvar">Up the side</label><select id="yvar"></select></div>
          <div class="row"><button type="button" class="btn" id="swap">Swap them</button><button type="button" class="btn" id="copy-pair">Copy the data</button></div>
        </div>
        <div class="card stack">
          <h2>How to measure the link</h2>
          <label class="chk" for="opt-weight"><input type="checkbox" id="opt-weight"><span>Count large places more than small ones</span></label>
          <fieldset><legend>Hold constant</legend><div id="controls"></div></fieldset>
          <p class="hint">The survey estimates are built from each place's vote, education, race, income and density. Holding those constant shows what is left over.</p>
          <details><summary style="cursor:pointer;font-weight:700;min-height:44px;padding:8px 0">More settings</summary>
            <div class="stack" style="padding-top:8px">
              <div class="field"><span class="flabel" id="method-l">Method</span><div class="seg" id="method" role="group" aria-labelledby="method-l"><button type="button" data-v="pearson" aria-pressed="true">Standard</button><button type="button" data-v="spearman" aria-pressed="false">By rank</button></div></div>
              <label class="chk" for="opt-fe"><input type="checkbox" id="opt-fe"><span>Compare only within the same state</span></label>
              <div class="field"><span class="flabel" id="plot-l">Dots show</span><div class="seg" id="plotmode" role="group" aria-labelledby="plot-l"><button type="button" data-v="raw" aria-pressed="true">Actual values</button><button type="button" data-v="adj" aria-pressed="false">Adjusted values</button></div></div>
            </div>
          </details>
        </div>
        <div class="card stack">
          <h2>Add your own data</h2>
          <p class="hint">Choose a CSV file with a county FIPS column named fips, geoid or county_fips, and one or more number columns. The file stays in your browser.</p>
          <div class="field"><label for="userfile">County CSV file</label><input type="file" id="userfile" accept=".csv,text/csv"></div>
          <p id="userfile-msg" role="status"></p>
        </div>
      </div>
      <div class="stack" style="gap:20px;min-width:0">
        <section id="pair" class="stack" style="gap:20px" aria-labelledby="sc-h">
          <div class="card stack">
            <h2 id="sc-h"></h2>
            <div class="scwrap"><svg id="scatter" role="img"></svg></div>
            <p class="hint">Each dot is one place. Bigger dots have more residents. The line shows the overall pattern. Click a dot to highlight it.</p>
          </div>
          <div class="statgrid">
            <div class="card stack"><h3>Strength of the link</h3><p class="rbig" id="r-big"></p><p class="hint">Correlation runs from −1 to +1. Zero means no link.</p><p id="r-ci"></p><p id="r-words" role="status"></p></div>
            <div class="card stack"><h3>What survives each step</h3><div class="ladder" id="ladder"></div><p class="hint">Bars run from −1 on the left to +1 on the right. The thin black line on the last row is the likely range.</p></div>
            <div class="card stack"><h3>Places off the pattern</h3><div class="cols2" id="outliers" style="grid-template-columns:1fr 1fr"></div></div>
            <div class="card stack" id="sel-card"></div>
          </div>
        </section>
        <section id="grid" class="stack" style="gap:20px" aria-labelledby="grid-h" hidden>
          <div class="card stack">
            <h2 id="grid-h">Every comparison at once</h2>
            <p class="finding" id="finding" role="status"></p>
            <div class="row" style="gap:16px 28px">
              <div class="field"><span class="flabel" id="mmode-l">Numbers show</span><div class="seg" id="mmode" role="group" aria-labelledby="mmode-l"><button type="button" data-v="simple" aria-pressed="true">Simple link</button><button type="button" data-v="adj" aria-pressed="false">Adjusted link</button></div></div>
              <div class="field"><span class="flabel" id="mcols-l">Columns</span><div class="seg" id="mcols" role="group" aria-labelledby="mcols-l"><button type="button" data-v="outside" aria-pressed="true">Outside measures</button><button type="button" data-v="wisdom" aria-pressed="false">Survey questions</button></div></div>
            </div>
            <p class="hint">Each number is a correlation from −1 to +1. Blue cells are positive, red cells are negative, and stronger links are darker. A dot means too few places have both measures. Click a cell to open that pair.</p>
            <div class="scroll" id="matrix-wrap" tabindex="0" role="region" aria-label="Table of correlations" style="max-height:none"></div>
          </div>
        </section>
      </div>
    </div>
  </div>
</div>
</main>
<div id="tip" role="tooltip"></div>
"""


def sources_table():
    cnt = {}
    for v in cat["vars"]:
        cnt[v["src"]] = cnt.get(v["src"], 0) + 1
    rows = "".join(
        f'<tr><th scope="row" style="font-weight:400"><a href="{esc(s["url"])}">{esc(s["name"])}</a></th><td>{esc(s["org"])}</td><td>{esc(s["vintage"])}</td><td class="num">{cnt.get(k, 0)}</td><td>{esc(s["note"])}</td></tr>'
        for k, s in cat["sources"].items())
    return ('<div class="scroll" tabindex="0" role="region" aria-label="Data sources" style="max-height:none"><table class="data"><caption class="sr-only">Data sources used on this site</caption>'
            '<thead><tr><th scope="col">Source</th><th scope="col">Published by</th><th scope="col">Period</th><th scope="col" class="num">Measures</th><th scope="col">Note</th></tr></thead><tbody>'
            + rows + "</tbody></table></div>")


n_out = sum(1 for v in cat["vars"] if v["src"] != "wisdom")
r2 = cat["r2"]
ABOUT_MAIN = f"""<main id="main">
<div class="wrap">
 <div class="doc stack" style="gap:28px">
  <section>
    <h1>About the data</h1>
    <p class="lede">This prototype joins the 25 county estimates from the Wisconsin Diversity Opinion Maps with {n_out} public measures of health, income, segregation, social ties and policing.</p>
    <p>It is a working draft built for the project team to review. It is not a product of the Institute for Diversity Science or the University of Wisconsin–Madison.</p>
  </section>

  <section class="card warnbox">
    <h2>Read this before quoting a number</h2>
    <ol>
      <li><b>The survey numbers are estimates, not counts.</b> One national survey of 4,775 adults was turned into estimates for 3,144 counties. That is about 1.5 people surveyed per county. A statistical model fills the gap using each county's age, sex, race, education, income and 2024 vote.</li>
      <li><b>A county's number mostly reflects who lives there.</b> Five county measures (2024 vote, education, race, density and income) reproduce about {round(r2["median"] * 100)}% of the differences between counties for a typical question.</li>
      <li><b>So a link with other data can be built in.</b> Anything that tracks vote, education or race will line up with the survey for that reason alone. On the comparison page, use “Hold constant” to see what is left.</li>
      <li><b>Places are not people.</b> A pattern between counties does not show that the people who hold an opinion are the people who experience an outcome.</li>
      <li><b>There are no margins of error.</b> Small differences between two counties should not be read as real differences in opinion.</li>
      <li><b>Small counties are noisy.</b> Health figures by race and police shooting counts are missing or unstable where few people live.</li>
    </ol>
  </section>

  <section>
    <h2>How the map colors work</h2>
    <p><b>The standard map</b> uses one fixed scale for every survey question: 0% is dark blue, 50% is white and 100% is dark red. The same color always means the same number, so one map can be compared with another.</p>
    <p><b>Customize your own map</b> lets you change the colors, stretch them over a narrower range to bring out small differences, move the middle color to the U.S. value, or switch to a few separate color steps. A label under the map always says whether you are looking at the standard colors or your own.</p>
    <p>Other measures, such as income or life expectancy, have no natural 0 to 100 scale. Their standard map runs from light to dark blue across the values on that map.</p>
  </section>

  <section>
    <h2>Sources</h2>
    {sources_table()}
    <p class="hint">State figures come from each source where it publishes them. For county-only sources they are averages of the counties, weighted by population.</p>
  </section>

  <section>
    <h2>Research this follows</h2>
    <ul>
      <li><b>Leitner and colleagues (2016)</b> compared county racial attitudes with Black and White health outcomes. Here: the White–Black life expectancy gap and the Black-to-White premature death ratio.</li>
      <li><b>Hehman and colleagues (2018)</b> compared regional bias with police use of lethal force. Here: Black over-representation in fatal police shootings, 2015 to 2024.</li>
      <li><b>Zhang and colleagues (2023)</b> compared racial and economic segregation with county death rates. Here: the same segregation index, computed from the 2020–2024 Census survey.</li>
      <li><b>Chetty and colleagues (2022)</b> measured social ties from friendships. Here: economic connectedness and six related measures.</li>
      <li><b>Henderson and colleagues (2021)</b> compared Confederate memorials with the history of lynching. Not loaded yet.</li>
    </ul>
  </section>

  <section>
    <h2>Not included yet</h2>
    <ul>
      <li>County averages from Project Implicit (the race, sexuality and disability tests).</li>
      <li>Hate crime counts, Confederate memorial counts and historical lynching records.</li>
      <li>Margins of error for the survey estimates.</li>
    </ul>
  </section>

  <section id="accessibility">
    <h2>Accessibility</h2>
    <p>This site aims to meet the Web Content Accessibility Guidelines (WCAG) 2.1 at Level AA. It has been checked with an automated testing tool, by keyboard, at phone width and at 200% zoom. It has not yet been tested by people who use screen readers every day, and that review is needed before launch.</p>
    <ul>
      <li>Everything on the map is also available without the map: use “Find a place”, “Zoom to a state”, and “See this map as a table”.</li>
      <li>Colors are never the only way a number is shown. The selected place always has its number written out, and areas with no data are striped.</li>
      <li>“Customize your own map” includes a purple-to-orange option that is easier to read with color blindness, and a single-color option that prints well.</li>
      <li>With the map focused: <kbd>arrow keys</kbd> move it, <kbd>+</kbd> and <kbd>−</kbd> zoom, and <kbd>0</kbd> resets. The zoom buttons do the same.</li>
      <li>On the comparison page, individual dots in the chart cannot be reached by keyboard. The same data can be copied as a table, and the places furthest from the pattern are listed as buttons.</li>
    </ul>
  </section>

  <section>
    <h2>For the web team</h2>
    <p>A version of the map without this site's header and footer is at <a href="@@BASE@@embed/">embed/</a>. It is made to be placed inside a page on the institute's own website, where the university's header, footer and logo come from the official web theme.</p>
  </section>
 </div>
</div>
</main>
"""


def page(title, base, body, cur=None, scripts="", embed=False):
    h = HEAD.replace("@@TITLE@@", title)
    if embed:
        out = h + '<body class="embed">\n' + body + SHARED_END + scripts + "</body>\n</html>\n"
    else:
        top = CHROME_TOP
        for k in ("MAP", "CORR", "ABOUT"):
            top = top.replace(f"@@CUR_{k}@@", ' aria-current="page"' if cur == k else "")
        out = h + top + body + CHROME_BOTTOM + SHARED_END + scripts + "</body>\n</html>\n"
    return out.replace("@@BASE@@", base)


def js(base, *files, topo=False):
    s = f'<script>window.ATLAS_BASE = "{base}";</script>\n' + D3 + "\n" + (TOPO + "\n" if topo else "")
    return s + "".join(f'<script src="{base}{f}"></script>\n' for f in files)


os.makedirs(OUT, exist_ok=True)
for sub in ("correlations", "about", "embed"):
    os.makedirs(f"{OUT}/{sub}", exist_ok=True)

old = open(OLD).read()
stats = re.search(r"/\*STATS-START\*/(.*?)/\*STATS-END\*/", old, re.S).group(1).strip()
core = open(f"{SRC}/core.js").read().replace("/*@STATS@*/", stats)
open(f"{OUT}/core.js", "w").write(core)
for f in ("atlas.css", "map.js", "corr.js"):
    shutil.copy(f"{SRC}/{f}", f"{OUT}/{f}")
for f in ("catalog.json", "counties.csv", "states.csv", "geo.json"):
    shutil.copy(f"{DATA}/{f}", f"{OUT}/{f}")

SITE = "WISDOM Map Explorer (prototype)"
open(f"{OUT}/index.html", "w").write(page(f"Map | {SITE}", "", MAP_MAIN.replace("@@MAP_INTRO@@", MAP_INTRO).replace("@@EMBED_NOTE@@", ""), "MAP", js("", "core.js", "map.js", topo=True)))
open(f"{OUT}/correlations/index.html", "w").write(page(f"Compare with other data | {SITE}", "../", CORR_MAIN, "CORR", js("../", "core.js", "corr.js")))
open(f"{OUT}/about/index.html", "w").write(page(f"About the data | {SITE}", "../", ABOUT_MAIN, "ABOUT"))
embed_note = '<p class="embednote">Prototype map built on the Wisconsin Diversity Opinion Maps. <a href="../correlations/" target="_top">Compare with other data</a> · <a href="../about/" target="_top">About the data</a></p>'
embed_intro = '<h1 class="sr-only">Wisconsin Diversity Opinion Maps explorer</h1>'
open(f"{OUT}/embed/index.html", "w").write(page(f"Map (embed) | {SITE}", "../", MAP_MAIN.replace("@@MAP_INTRO@@", embed_intro).replace("@@EMBED_NOTE@@", embed_note), None, js("../", "core.js", "map.js", topo=True), embed=True))
print("built", sorted(os.listdir(OUT)))
