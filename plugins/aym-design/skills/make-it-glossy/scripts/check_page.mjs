#!/usr/bin/env node
// Check a page the way make-it-glossy needs it checked, in a real browser.
//
// For each browser engine it can start (Chromium, WebKit), at each width, with motion
// on and with reduced motion, it checks:
//   - no sideways scroll (page width is not wider than the window)
//   - no script errors and no failed requests
//   - reduced motion: nothing is animating, and no script keeps changing the page
//     (attributes or classes changing in two or more separate seconds fail the run;
//     text that keeps changing, such as a clock, is a warning)
//   - motion on: no more than --max-loops endless animations running (default 1),
//     counted by animation name; scroll-driven animations are not counted
//   - every element marked data-pin stays inside its data-stage graphic
// and saves a screenshot of each run.
//
// Usage:
//   node check_page.mjs <url-or-file> [--out dir] [--widths 360,390,768,1024,1440]
//                       [--wait 2500] [--watch 4000] [--max-loops 1] [--engines chromium,webkit]
//
// It needs the "playwright" package. It looks in the current folder's node_modules, or
// in the project named by PLAYWRIGHT_FROM: the path to its package.json, or its folder.
// Exit codes: 0 all passed, 1 a check failed, 2 bad arguments, 3 nothing could run.

import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';

function parseArgs(argv) {
  const opts = { out: 'glossy-check', widths: [360, 390, 768, 1024, 1440], wait: 2500, watch: 4000, maxLoops: 1,
                 engines: ['chromium', 'webkit'], target: null };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => { if (i + 1 >= argv.length) throw new Error(`${a} needs a value`); return argv[++i]; };
    if (a === '--out') opts.out = next();
    else if (a === '--widths') opts.widths = next().split(',').map(Number);
    else if (a === '--wait') opts.wait = Number(next());
    else if (a === '--watch') opts.watch = Number(next());
    else if (a === '--max-loops') opts.maxLoops = Number(next());
    else if (a === '--engines') opts.engines = next().split(',');
    else if (a.startsWith('--')) throw new Error(`unknown option ${a}`);
    else if (!opts.target) opts.target = a;
    else throw new Error(`unexpected argument ${a}`);
  }
  if (!opts.target) throw new Error('give a URL or an HTML file to check');
  if (opts.widths.some((w) => !Number.isFinite(w) || w < 200)) throw new Error('widths must be numbers of 200 or more');
  if (!Number.isFinite(opts.wait) || opts.wait < 0) throw new Error('--wait must be a number of milliseconds');
  if (!Number.isFinite(opts.watch) || opts.watch < 0) throw new Error('--watch must be a number of milliseconds (0 turns it off)');
  if (!Number.isInteger(opts.maxLoops) || opts.maxLoops < 0) throw new Error('--max-loops must be a whole number of 0 or more');
  return opts;
}

function loadPlaywright() {
  const bases = [process.env.PLAYWRIGHT_FROM, path.join(process.cwd(), 'package.json')].filter(Boolean);
  for (const base of bases) {
    let from = path.resolve(base);
    // createRequire needs a file path; a folder path would resolve from its parent.
    try { if (fs.statSync(from).isDirectory()) from = path.join(from, 'package.json'); } catch { /* use as given */ }
    try { return createRequire(from)('playwright'); } catch { /* try the next place */ }
  }
  return null;
}

function toUrl(target) {
  if (/^https?:\/\//.test(target) || target.startsWith('file:')) return target;
  const file = path.resolve(target);
  if (!fs.existsSync(file)) throw new Error(`no such file: ${file}`);
  return pathToFileURL(file).href;
}

// Installed before the page's own scripts in reduced-motion runs. From shortly after the
// load event it records every change scripts make to the page, so a script that keeps
// moving things (autoplay, a carousel, a counter) is caught even though no CSS animation runs.
// Every change is counted, with the second it happened in; only the examples are capped, so a
// script that moves many elements every frame can't fill a cap in the first second and pass.
function watchForChanges() {
  const tally = () => ({ count: 0, seconds: {}, names: Object.create(null), named: 0 });
  window.__glossyChanges = { attr: tally(), text: tally() };
  const start = () => {
    const t0 = performance.now();
    window.__glossyWatchStarted = true;
    const describe = (node, attr) => {
      const el = node.nodeType === 1 ? node : node.parentElement;
      if (!el) return 'page';
      const cls = typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/)[0] : '';
      return el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + cls + (attr ? ` [${attr}]` : '');
    };
    new MutationObserver((records) => {
      const second = Math.floor((performance.now() - t0) / 1000);
      for (const r of records) {
        const k = window.__glossyChanges[r.type === 'attributes' ? 'attr' : 'text'];
        k.count++;
        k.seconds[second] = (k.seconds[second] || 0) + 1;
        // Names come from the first 20 changes of each kind in each second, so a one-time burst
        // can't crowd out the element that keeps changing, and describing stays cheap.
        if (k.seconds[second] <= 20) {
          const what = describe(r.target, r.attributeName);
          let seen = k.names[what];
          if (!seen && k.named < 100) seen = k.names[what] = { seconds: 0, last: -1, order: k.named++ };
          if (seen && seen.last !== second) { seen.seconds++; seen.last = second; }
        }
      }
    }).observe(document.documentElement, { subtree: true, attributes: true, characterData: true, childList: true });
  };
  window.addEventListener('load', () => setTimeout(start, 300));
}

async function readChanges(page) {
  return page.evaluate(() => {
    const all = window.__glossyChanges;
    const summary = (kind) => {
      const k = all && all[kind];
      if (!k) return { count: 0, seconds: 0, examples: [] };
      // Up to 3 examples, the names seen in the most separate seconds first (the element that
      // keeps changing), then in the order they first changed.
      const examples = Object.entries(k.names)
        .sort((a, b) => b[1].seconds - a[1].seconds || a[1].order - b[1].order)
        .slice(0, 3)
        .map(([name]) => name);
      return { count: k.count, seconds: Object.keys(k.seconds).length, examples };
    };
    return { started: !!window.__glossyWatchStarted, attr: summary('attr'), text: summary('text') };
  });
}

async function inspect(page) {
  return page.evaluate(() => {
    const overflow = document.documentElement.scrollWidth - window.innerWidth;
    const anims = document.getAnimations().map((a) => ({
      name: a.animationName || a.transitionProperty || a.id || 'animation',
      state: a.playState,
      endless: a.effect && a.effect.getTiming().iterations === Infinity,
      // Scroll-driven animations follow the scroll position, so they never "finish" on their own.
      scroll: !!(a.timeline && typeof DocumentTimeline !== 'undefined' && !(a.timeline instanceof DocumentTimeline)),
    }));
    const pins = [...document.querySelectorAll('[data-pin]')].map((el) => {
      const stage = el.closest('[data-stage]');
      const r = el.getBoundingClientRect();
      if (!stage) return { pin: el.dataset.pin || el.textContent.trim().slice(0, 40), inside: false, reason: 'no data-stage around it' };
      const s = stage.getBoundingClientRect();
      const tol = 2;
      const inside = r.left >= s.left - tol && r.right <= s.right + tol && r.top >= s.top - tol && r.bottom <= s.bottom + tol;
      return { pin: el.dataset.pin || el.textContent.trim().slice(0, 40), inside, reason: inside ? '' : 'outside its graphic' };
    });
    return { overflow, anims, pins };
  });
}

async function main() {
  let opts;
  try { opts = parseArgs(process.argv.slice(2)); } catch (e) { console.error(e.message); return 2; }
  let url;
  try { url = toUrl(opts.target); } catch (e) { console.error(e.message); return 2; }

  const pw = loadPlaywright();
  if (!pw) {
    console.error('unavailable: the "playwright" package was not found here or at PLAYWRIGHT_FROM; no checks ran.');
    return 3;
  }
  fs.mkdirSync(opts.out, { recursive: true });
  const result = { target: opts.target, checked_at: new Date().toISOString(), widths: opts.widths,
                   runs: [], failures: [], warnings: [], unavailable: [] };

  for (const engine of opts.engines) {
    if (!pw[engine]) { result.unavailable.push(`${engine}: not a Playwright engine`); continue; }
    let browser;
    try { browser = await pw[engine].launch(); } catch (e) {
      result.unavailable.push(`${engine}: could not start (${String(e.message).split('\n')[0]})`);
      continue;
    }
    for (const width of opts.widths) {
      for (const motion of ['no-preference', 'reduce']) {
        const id = `${engine}-${width}-${motion === 'reduce' ? 'still' : 'motion'}`;
        const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: motion, deviceScaleFactor: 1 });
        const watching = motion === 'reduce' && opts.watch > 0;
        if (watching) await ctx.addInitScript(watchForChanges);
        const page = await ctx.newPage();
        const errors = [];
        page.on('pageerror', (e) => errors.push(`script error: ${e.message}`));
        page.on('requestfailed', (r) => errors.push(`request failed: ${r.url()}`));
        page.on('response', (r) => { if (r.status() >= 400) errors.push(`HTTP ${r.status()}: ${r.url()}`); });
        try {
          await page.goto(url, { waitUntil: 'load' });
          await page.waitForTimeout(opts.wait);
          if (watching) await page.waitForTimeout(opts.watch);
          const info = await inspect(page);
          // Read the script changes before the screenshot: in WebKit, taking one changes the page
          // (two changes in head), which would be counted as the page's own.
          const changes = watching ? await readChanges(page) : null;
          const shot = path.join(opts.out, `${id}.png`);
          await page.screenshot({ path: shot });
          const fails = [];
          if (info.overflow > 1) fails.push(`sideways scroll: page is ${info.overflow}px wider than the window`);
          fails.push(...errors);
          const running = info.anims.filter((a) => a.state === 'running');
          if (motion === 'reduce' && running.length) {
            fails.push(`reduced motion still animates: ${[...new Set(running.map((a) => a.name))].join(', ')}`);
          }
          if (watching) {
            if (!changes.started) {
              result.warnings.push(`${id}: could not watch for script changes (the load event never fired)`);
            } else if (changes.attr.seconds >= 2) {
              fails.push(`reduced motion: a script keeps changing the page (${changes.attr.count} attribute changes in ${changes.attr.seconds} separate seconds, e.g. ${changes.attr.examples.join(', ')}); check its reduced-motion guard`);
            } else if (changes.text.seconds >= 2) {
              result.warnings.push(`${id}: text keeps changing with reduced motion on (e.g. ${changes.text.examples.join(', ')}); fine for a live value such as a clock, but a counter that ticks up needs the reduced-motion guard`);
            }
          }
          if (motion === 'no-preference') {
            // Loops are counted by animation name: many elements sharing one loop count once.
            const loops = [...new Set(running.filter((a) => a.endless && !a.scroll).map((a) => a.name))];
            if (loops.length > opts.maxLoops) fails.push(`${loops.length} endless loops running (${loops.join(', ')}); limit ${opts.maxLoops}`);
            const unfinished = running.filter((a) => !a.endless && !a.scroll);
            if (unfinished.length) result.warnings.push(`${id}: ${unfinished.length} entrance animation(s) still running after ${opts.wait}ms`);
          }
          for (const p of info.pins) if (!p.inside) fails.push(`label "${p.pin}" ${p.reason}`);
          result.runs.push({ id, engine, width, motion, passed: fails.length === 0, failures: fails,
                             overflow: info.overflow, running_animations: running.length, pins: info.pins.length,
                             script_changes: changes && { attribute_changes: changes.attr.count, text_changes: changes.text.count },
                             screenshot: shot });
          for (const f of fails) result.failures.push(`${id}: ${f}`);
        } catch (e) {
          result.failures.push(`${id}: could not load the page (${String(e.message).split('\n')[0]})`);
        } finally {
          await ctx.close();
        }
      }
    }
    await browser.close();
  }

  fs.writeFileSync(path.join(opts.out, 'results.json'), JSON.stringify(result, null, 2) + '\n');
  const passed = result.runs.filter((r) => r.passed).length;
  console.log(`${passed} of ${result.runs.length} runs passed; ${result.failures.length} failure(s); ${result.warnings.length} warning(s)`);
  for (const u of result.unavailable) console.log(`unavailable: ${u}`);
  for (const f of result.failures) console.log(`FAIL ${f}`);
  for (const w of result.warnings) console.log(`warn ${w}`);
  console.log(`details: ${path.join(opts.out, 'results.json')}`);
  if (!result.runs.length) return 3;
  return result.failures.length ? 1 : 0;
}

main().then((code) => process.exit(code), (e) => { console.error(e); process.exit(1); });
