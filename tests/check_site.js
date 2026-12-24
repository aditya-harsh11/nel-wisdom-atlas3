// End-to-end check of the live map page: loads it in headless Chromium, exercises each control,
// and runs an automated WCAG 2.1 AA scan. Usage: node tests/check_site.js [site_dir]
// Screenshots go to tests/out/. Exits 1 if any check fails.
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;

const dir = path.resolve(process.argv[2] || 'site'), out = path.resolve(__dirname, 'out');
fs.mkdirSync(out, { recursive: true });
const TYPES = { '.html': 'text/html', '.json': 'application/json', '.csv': 'text/csv', '.js': 'text/javascript', '.css': 'text/css' };
const server = http.createServer((req, res) => {
  const f = path.join(dir, decodeURIComponent(req.url.split('?')[0]).replace(/\/$/, '/index.html'));
  if (!f.startsWith(dir) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
});

const fails = [];
// boxes inside the page that scroll up and down on their own (the page itself should be the only one)
const innerScrollers = p => p.evaluate(() => [...document.querySelectorAll('body *')].filter(el => el.offsetParent && /auto|scroll/.test(getComputedStyle(el).overflowY) && el.scrollHeight > el.clientHeight + 1).map(el => el.id || el.className));
const check = (ok, msg) => { console.log(`${ok ? 'PASS' : 'FAIL'}  ${msg}`); if (!ok) fails.push(msg); };

server.listen(0, async () => {
  const base = `http://localhost:${server.address().port}`;
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  try {
    await p.goto(base + '/#map');
    await p.waitForSelector('#map path.c', { timeout: 40000 });
    await p.waitForTimeout(600);
    await p.screenshot({ path: path.join(out, 'desktop.png') });

    check(await p.locator('#map path.c').count() === 3144, 'map draws 3,144 counties');
    check(await p.evaluate(() => getComputedStyle(document.querySelector('.tabbar')).backgroundColor) === 'rgb(197, 5, 12)', 'section bar is UW red');
    check(await p.locator('.masthead img[src="assets/ids-logo.png"]').count() === 1, 'masthead shows the institute logo');
    const tabs = await p.evaluate(() => [...document.querySelectorAll('.tabs a')].map(a => ({ t: a.childNodes[0].textContent.trim(), h: a.getAttribute('href'), blank: a.target === '_blank', cur: a.getAttribute('aria-current') })));
    check(tabs.map(t => t.t).join() === 'Maps,About,Methodology,Survey Questions,FAQ,Summary,Data Download,Feedback', 'all eight WISDOM tabs are shown in order');
    check(tabs[0].cur === 'page' && tabs.slice(1).every(t => t.blank && /^https:\/\/ids\.wisc\.edu\/wisdom\/\?tab=[a-z-]+#[a-z-]+$/.test(t.h)), 'Maps is current; the other seven open the matching IDS tab in a new tab');
    check(await p.getAttribute('.support .give', 'href') === 'https://secure.supportuw.org/give/?id=105195a6-a57c-488c-af39-29520fec9bf0', 'donate button links to the same UW Foundation page as IDS');
    check(await p.getAttribute('.rail.r a.cta', 'href') === 'explore.html' && await p.evaluate(() => getComputedStyle(document.querySelector('.cta')).backgroundColor) === 'rgb(197, 5, 12)', 'red Explore associations button sits in the right panel');
    check(await p.locator('#rank-hi, #rank-lo').count() === 0, 'no highest and lowest lists');
    check((await innerScrollers(p)).length === 0, 'map page has one scrollbar: the side panels do not scroll on their own');
    check(await p.evaluate(() => [...document.querySelectorAll('.view')].map(v => v.id).join()) === 'v-map', 'map is the only view');

    const ticks = () => p.evaluate(() => [...document.querySelectorAll('#legend-bar text')].map(t => t.textContent).join(' | '));
    check((await ticks()).startsWith('0.0% | 50.0% | 100.0%'), 'color scheme starts on Absolute (legend 0% to 100%)');
    await p.click('#maprange button[data-v="fit"]'); await p.waitForTimeout(300);
    check(!(await ticks()).startsWith('0.0%'), 'color scheme Relative narrows the legend');
    await p.click('#maprange button[data-v="full"]');
    await p.click('#cs-help'); await p.waitForTimeout(200);
    check(await p.evaluate(() => document.querySelector('#cs-dialog').open), '"What is this?" opens the color scheme pop-up');
    await p.keyboard.press('Escape'); await p.waitForTimeout(200);
    check(!(await p.evaluate(() => document.querySelector('#cs-dialog').open)), 'the pop-up closes with Escape');

    const panel = await p.evaluate(() => ({
      labels: [...document.querySelectorAll('#profile dt')].map(d => d.textContent),
      rows: [...document.querySelectorAll('#profile tbody th')].map(t => t.textContent),
    }));
    check(panel.labels.join() === 'County,Percent,Residents', 'right panel shows county, percent, residents');
    check(panel.rows.join() === 'County,State,U.S.', 'right panel compares county, state and U.S.');

    const size = () => p.evaluate(() => parseFloat(getComputedStyle(document.body).fontSize));
    const s0 = await size();
    await p.click('#fsize button[data-v="1.3"]'); await p.waitForTimeout(200);
    check(await size() > s0 * 1.25, 'text size control enlarges page text');
    await p.reload(); await p.waitForSelector('#map path.c');
    check(await size() > s0 * 1.25, 'text size choice is remembered after reload');
    await p.click('#fsize button[data-v="1"]');

    await p.fill('#search', 'milwaukee'); await p.waitForTimeout(300);
    await p.click('#results button >> nth=0'); await p.waitForTimeout(300);
    check((await p.textContent('#profile .pname')).startsWith('Milwaukee County'), 'search selects a county');
    await p.fill('#search', 'berkeley, ca'); await p.waitForTimeout(800);
    check((await p.textContent('#results button >> nth=0')).includes('City'), 'search finds cities');
    await p.press('#search', 'Enter'); await p.waitForTimeout(300);
    check((await p.textContent('#profile .pname')).startsWith('Alameda County') && (await p.textContent('#profile .cityline')).includes('Berkeley'), 'a city opens its county, with a note naming the city');
    for (const [q, want] of [['Berkeley, California', 'Berkeley, CA'], ['indianapolis', 'Indianapolis, IN'], ['washington, dc', 'Washington, DC'], ['st louis', 'St. Louis'], ['AK-AL', "Alaska's at-large"], ['boise', 'Boise City, ID'], ['lexington', 'Lexington-Fayette, KY'], ['port washington', 'Port Washington, WI'], ['prince georges', "Prince George's County, MD"], ['brooklyn', 'Brooklyn, NY']]) {
      await p.fill('#search', q); await p.waitForTimeout(400);
      check((await p.textContent('#results button >> nth=0')).startsWith(want), `search "${q}" finds ${want}`);
    }
    await p.fill('#search', 'new york, ny'); await p.press('#search', 'Enter'); await p.waitForTimeout(400);
    check((await p.textContent('#profile .cityline')).includes('partly in Kings County'), 'New York City is "partly", not "mostly", in Kings County');
    await p.fill('#search', 'WI-2'); await p.waitForTimeout(400);
    await p.press('#search', 'Enter'); await p.waitForTimeout(1200);
    const dist = await p.evaluate(() => ({ h: document.querySelector('#dist-h')?.textContent, rows: document.querySelectorAll('#district tbody tr').length,
      out: document.querySelectorAll('#map path.c.out').length, outline: !!document.querySelector('#map .cdo')?.getAttribute('d') }));
    check(dist.h === "Wisconsin's 2nd district" && dist.rows === 6, 'district search lists the district and its 6 counties');
    check(dist.out === 3144 - 6 && dist.outline, 'district fades the other counties and draws its outline');
    await p.click('#district button[data-c="55105"]'); await p.waitForTimeout(300);
    check((await p.textContent('#profile .pname')).startsWith('Rock County'), 'clicking a county in the district list selects it');
    await p.click('#dist-clear'); await p.waitForTimeout(300);
    await p.fill('#search', 'WI-2'); await p.press('#search', 'Enter'); await p.waitForTimeout(1200);
    await p.fill('#search', 'cook county, il'); await p.press('#search', 'Enter'); await p.waitForTimeout(500);
    check(await p.locator('#district').isHidden() && await p.locator('#map path.c.out').count() === 0 && (await p.inputValue('#statefilter')) === 'IL', 'picking a county outside the district clears it and zooms to that state');
    check(await p.evaluate(() => document.activeElement.id === 'search'), 'focus returns to the search box after a pick');
    await p.fill('#search', 'ohio'); await p.press('#search', 'Enter'); await p.waitForTimeout(400);
    check((await p.textContent('#profile .pname')).endsWith(', OH'), 'picking a state shows one of its counties');
    await p.selectOption('#statefilter', ''); await p.waitForTimeout(200);
    check(await p.locator('#map path.c.out').count() === 0 && await p.locator('#district').isHidden(), 'Clear district restores the map');

    await p.click('#geo button[data-v="state"]'); await p.waitForTimeout(300);
    check(await p.locator('#map path.s').count() > 50, 'state view draws states');
    await p.click('#geo button[data-v="county"]');

    const box = await p.locator('#map').boundingBox();
    await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await p.mouse.wheel(0, -400); await p.waitForTimeout(400);
    check(/scale\(/.test(await p.evaluate(() => document.querySelector('#map > g').getAttribute('transform') || '')), 'mouse wheel zooms the map');

    await p.fill('#search', 'zzzz'); await p.waitForTimeout(400);
    const axeNone = await new AxeBuilder({ page: p }).include('.rail.l').withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
    check(axeNone.violations.length === 0 && (await p.textContent('#results-msg')) === 'No place by that name.', `no-results message passes the accessibility scan (${axeNone.violations.map(v => v.id).join(', ') || 'none failing'})`);
    await p.fill('#search', '');
    const axe = await new AxeBuilder({ page: p }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
    for (const v of axe.violations) console.log(`  axe: ${v.id} (${v.impact}) on ${v.nodes.length} elements, e.g. ${v.nodes[0].target.join(' ')}`);
    check(axe.violations.length === 0, `automated WCAG 2.1 AA scan (${axe.violations.length} rule${axe.violations.length === 1 ? '' : 's'} failing)`);

    await p.setViewportSize({ width: 320, height: 640 }); await p.waitForTimeout(500);
    check(await p.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth), 'no sideways scrolling at 320 px wide');
    await p.setViewportSize({ width: 390, height: 844 }); await p.waitForTimeout(400);
    await p.screenshot({ path: path.join(out, 'phone.png'), fullPage: true });

    // ---- explore page
    await p.setViewportSize({ width: 1440, height: 900 });
    await p.goto(base + '/explore.html');
    await p.waitForSelector('#scatter circle', { timeout: 40000 }); await p.waitForTimeout(600);
    await p.screenshot({ path: path.join(out, 'explore.png') });
    check(await p.evaluate(() => location.hash === '' && document.querySelector('#v-correlate').classList.contains('on')), 'explore page opens on the scatterplot');
    check(await p.locator('#scatter circle').count() > 3000, 'scatterplot shows more than 3,000 counties by default');
    check(await p.locator('#scatter .fit').count() === 1, 'scatterplot draws a best-fit line');
    check(await p.locator('.tabs a').count() === 8 && await p.locator('.support .give').count() === 1, 'explore page has the same tabs and donate box');
    check((await innerScrollers(p)).length === 0, 'explore page has one scrollbar: the side panels do not scroll on their own');
    check(await p.locator('.caveat').count() === 0, 'explore page has no "read before quoting" banner');
    check(await p.evaluate(() => ['svi', 'nri_risk', 'heat_risk', 'jail_rate', 'overdose'].every(k => document.querySelector(`#xvar option[value="${k}"]`))), 'new measures (vulnerability, climate, jail, overdose) can be picked');
    await p.click('.nav a[data-view="matrix"]'); await p.waitForTimeout(800);
    check(await p.locator('#matrix rect.cell').count() > 500, 'matrix view draws its cells');
    await p.click('#matrix rect.cell >> nth=0'); await p.waitForTimeout(800);
    check(await p.evaluate(() => location.hash === '#correlate'), 'clicking a matrix cell opens that pair in Correlate');
    const axe2 = await new AxeBuilder({ page: p }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
    for (const v of axe2.violations) console.log(`  axe (explore): ${v.id} (${v.impact}) on ${v.nodes.length} elements, e.g. ${v.nodes[0].target.join(' ')}`);
    check(axe2.violations.length === 0, `explore page WCAG 2.1 AA scan (${axe2.violations.length} rule${axe2.violations.length === 1 ? '' : 's'} failing)`);
    await p.goto(base + '/index.html?place=55079');
    await p.waitForSelector('#map path.c'); await p.waitForTimeout(400);
    check((await p.textContent('#profile .pname')).startsWith('Milwaukee County'), 'a map link with ?place= opens that county');
    await p.goto(base + '/index.html?place=0612'); await p.waitForSelector('#dist-h', { timeout: 10000 });
    check((await p.textContent('#dist-h')) === "California's 12th district", 'a map link with a district code opens that district');
    check((await innerScrollers(p)).length === 0, 'with a district open, its county list does not scroll on its own');

    check(errors.length === 0, `no JavaScript errors${errors.length ? ': ' + errors.join(' / ') : ''}`);
  } catch (e) { check(false, 'test run crashed: ' + e.message); }
  await browser.close(); server.close();
  console.log(fails.length ? `\n${fails.length} check(s) failed.` : '\nAll checks passed.');
  process.exit(fails.length ? 1 : 0);
});
