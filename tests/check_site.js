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
    check(await p.evaluate(() => getComputedStyle(document.querySelector('.top')).backgroundColor) === 'rgb(197, 5, 12)', 'header banner is red');
    check(await p.evaluate(() => [...document.querySelectorAll('.view')].map(v => v.id).join()) === 'v-map', 'map is the only view');

    const ticks = () => p.evaluate(() => [...document.querySelectorAll('#legend text')].map(t => t.textContent).join(' | '));
    check((await ticks()).startsWith('0.0% | 50.0% | 100.0%'), 'scale switch starts on 1 Full scale (legend 0% to 100%)');
    await p.click('#maprange button[data-v="fit"]'); await p.waitForTimeout(300);
    check(!(await ticks()).startsWith('0.0%'), 'scale switch 2 Only values narrows the legend');
    await p.click('#maprange button[data-v="full"]');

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

    await p.click('#geo button[data-v="state"]'); await p.waitForTimeout(300);
    check(await p.locator('#map path.s').count() > 50, 'state view draws states');
    await p.click('#geo button[data-v="county"]');

    const box = await p.locator('#map').boundingBox();
    await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await p.mouse.wheel(0, -400); await p.waitForTimeout(400);
    check(/scale\(/.test(await p.evaluate(() => document.querySelector('#map > g').getAttribute('transform') || '')), 'mouse wheel zooms the map');

    const axe = await new AxeBuilder({ page: p }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
    for (const v of axe.violations) console.log(`  axe: ${v.id} (${v.impact}) on ${v.nodes.length} elements, e.g. ${v.nodes[0].target.join(' ')}`);
    check(axe.violations.length === 0, `automated WCAG 2.1 AA scan (${axe.violations.length} rule${axe.violations.length === 1 ? '' : 's'} failing)`);

    await p.setViewportSize({ width: 320, height: 640 }); await p.waitForTimeout(500);
    check(await p.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth), 'no sideways scrolling at 320 px wide');
    await p.setViewportSize({ width: 390, height: 844 }); await p.waitForTimeout(400);
    await p.screenshot({ path: path.join(out, 'phone.png'), fullPage: true });

    check(errors.length === 0, `no JavaScript errors${errors.length ? ': ' + errors.join(' / ') : ''}`);
  } catch (e) { check(false, 'test run crashed: ' + e.message); }
  await browser.close(); server.close();
  console.log(fails.length ? `\n${fails.length} check(s) failed.` : '\nAll checks passed.');
  process.exit(fails.length ? 1 : 0);
});
