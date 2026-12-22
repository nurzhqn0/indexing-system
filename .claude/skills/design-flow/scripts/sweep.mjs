// Usage: node sweep.mjs [--only <regex>] [--base http://localhost:4173/] [--out /tmp/kzss-work/shots]
// Needs Node 22+, Google Chrome, the backend on :8000 and a served frontend build.
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { DEMO_ARTICLES, DEMO_INPUTS, HOME_EXAMPLES, STATUS_SAMPLES } from '../../../../frontend/src/utils/demoInputs.js';

const { values: args } = parseArgs({
  options: {
    only: { type: 'string', default: '' },
    base: { type: 'string', default: 'http://localhost:4173/' },
    out: { type: 'string', default: '/tmp/kzss-work/shots' },
  },
});
const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ASK_FIXTURE = readFileSync(new URL('../../../../frontend/src/pages/__fixtures__/ask_answer.json', import.meta.url));

const q = encodeURIComponent;
const advanced = `#/articles?mode=advanced&q=${q(DEMO_INPUTS.advanced)}`;
const journalHits = `#/journals?q=${q(HOME_EXAMPLES.ru.journals[1])}`;
const ROUTES = [
  { name: 'home', hash: '#/' },
  { name: 'home-ask', hash: '#/?scope=ask' },
  { name: 'articles-idle', hash: '#/articles' },
  { name: 'articles-simple', hash: `#/articles?q=${q(DEMO_INPUTS.crossLang)}` },
  { name: 'articles-advanced', hash: advanced },
  { name: 'articles-error', hash: `#/articles?mode=advanced&q=${q(DEMO_INPUTS.advancedBad)}`, expectedStatus: 400 },
  { name: 'articles-empty', hash: `#/articles?mode=advanced&q=${q('TITLE(zzqxv)')}` },
  { name: 'filter-sheet', hash: advanced, click: '.rl__filter-btn', narrowOnly: true },
  { name: 'article', hash: `#/article/${DEMO_ARTICLES.crossLangHit}` },
  { name: 'article-multilingual', hash: `#/article/${DEMO_ARTICLES.multilingualHit}` },
  { name: 'authors-idle', hash: '#/authors' },
  { name: 'authors', hash: `#/authors?q=${q(DEMO_INPUTS.author)}` },
  { name: 'author', hash: `#/authors?q=${q(DEMO_INPUTS.author)}`, click: 'main a[href^="#/author/"]' },
  { name: 'ask-idle', hash: '#/ask' },
  { name: 'ask-answer', hash: `#/ask?q=${q(HOME_EXAMPLES.en.ask[1])}`, click: 'main .ui-search__submit' },
  { name: 'journals', hash: '#/journals' },
  { name: 'journals-search', hash: journalHits },
  { name: 'status-idle', hash: '#/journals/status' },
  { name: 'status-found', hash: `#/journals/status?q=${q(STATUS_SAMPLES.at(-2))}` },
  { name: 'status-missing', hash: `#/journals/status?q=${q(STATUS_SAMPLES.at(-1))}` },
  { name: 'stats', hash: '#/journals/stats' },
  { name: 'drawer', hash: '#/', click: 'header button[aria-haspopup]', narrowOnly: true },
  { name: 'journal-dialog', hash: journalHits, click: 'main .jr__title' },
];
const HEIGHTS = { 1440: 900, 1280: 800, 1024: 768, 768: 1024, 375: 812 };
const VARIANTS = [
  [1280, 'light', 'en'], [768, 'light', 'en'], [375, 'light', 'en'],
  [1280, 'dark', 'en'], [375, 'dark', 'en'], [1280, 'light', 'kk'], [375, 'light', 'kk'],
  [1440, 'light', 'ru'], [1024, 'light', 'ru'], [375, 'light', 'ru'],
];
const only = new RegExp(args.only);
const jobs = VARIANTS.flatMap(([width, theme, lang]) =>
  ROUTES.filter((r) => width < 1000 || !r.narrowOnly).map((r) => ({ ...r, width, theme, lang, key: `${r.name}-${width}-${theme}-${lang}` })),
).filter((j) => only.test(j.key));

function measure(viewportWidth) {
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && getComputedStyle(el).visibility !== 'hidden' && !el.closest('.visually-hidden, .skip-link');
  };
  const label = (el) => (el.getAttribute('aria-label') || el.textContent || el.placeholder || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 40);
  const textRight = (el) => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    let right = 0;
    while (walker.nextNode()) {
      const box = walker.currentNode.parentElement.getBoundingClientRect();
      if (!walker.currentNode.data.trim() || box.width <= 1 || box.height <= 1) continue;
      range.selectNodeContents(walker.currentNode);
      right = Math.max(right, range.getBoundingClientRect().right);
    }
    return right;
  };
  const all = (selector) => [...document.querySelectorAll(selector)].filter(visible);
  const minTarget = matchMedia('(pointer: coarse)').matches ? 44 : 24;
  const inlineLink = (el) => el.matches('a') && getComputedStyle(el).display === 'inline';
  const stretched = (el) => getComputedStyle(el, '::after').position === 'absolute';
  return {
    height: document.documentElement.scrollHeight,
    overflow: [
      ...(document.documentElement.scrollWidth > viewportWidth ? [`page by ${document.documentElement.scrollWidth - viewportWidth}px`] : []),
      ...all('.ui-modal__body').filter((el) => el.scrollWidth > el.clientWidth).map((el) => `dialog by ${el.scrollWidth - el.clientWidth}px`),
    ],
    headings: document.querySelectorAll('h1').length === 1 ? [] : [`${document.querySelectorAll('h1').length} h1`],
    spill: all('.ui-badge, .ui-chip, button, th, td').filter((el) => textRight(el) > el.getBoundingClientRect().right + 1).map(label),
    small: all('button, summary, a[href], select, textarea, input:not([type=checkbox])')
      .filter((el) => !inlineLink(el) && !stretched(el) && Math.min(el.getBoundingClientRect().width, el.getBoundingClientRect().height) < minTarget - 0.5)
      .map((el) => `${label(el)} (${Math.round(el.getBoundingClientRect().width)}x${Math.round(el.getBoundingClientRect().height)})`),
  };
}

const profile = mkdtempSync(join(tmpdir(), 'design-flow-'));
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => process.exit(1));
process.on('exit', () => {
  chrome.kill('SIGKILL');
  rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
});
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--hide-scrollbars', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const endpoint = await new Promise((resolve, reject) => {
  let log = '';
  setTimeout(() => reject(new Error(`Chrome did not start in 30 s: ${log}`)), 30_000).unref();
  chrome.on('error', reject);
  chrome.on('exit', () => reject(new Error(`Chrome exited early: ${log}`)));
  chrome.stderr.on('data', (d) => {
    log += d;
    const m = log.match(/ws:\/\/\S+/);
    if (m) resolve(m[0]);
  });
});
const ws = new WebSocket(endpoint);
await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
const waiting = new Map();
let nextId = 0;
let onEvent = () => {};
function settleCall(id, error, result) {
  const call = waiting.get(id);
  if (!call) return;
  waiting.delete(id);
  clearTimeout(call.timer);
  if (error) call.reject(error);
  else call.resolve(result);
}
ws.onmessage = ({ data }) => {
  const m = JSON.parse(data);
  if (m.id) settleCall(m.id, m.error && new Error(m.error.message), m.result);
  else onEvent(m);
};
const send = (method, params = {}, sessionId) =>
  new Promise((resolve, reject) => {
    const id = ++nextId;
    const timer = setTimeout(() => settleCall(id, new Error(`Chrome did not answer ${method} in 30 s`)), 30_000);
    waiting.set(id, { resolve, reject, timer });
    ws.send(JSON.stringify({ id, method, params, sessionId }));
  });

const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const page = (method, params) => send(method, params, sessionId);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function evaluate(expression) {
  const { result, exceptionDetails } = await page('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description || exceptionDetails.text);
  return result.value;
}

const cached = new Map();
async function fromBackend(url) {
  if (!cached.has(url)) {
    const r = await fetch(url, { signal: AbortSignal.timeout(15_000) });
    cached.set(url, { status: r.status, body: Buffer.from(await r.arrayBuffer()) });
  }
  return cached.get(url);
}
let pending = 0;
let errors = [];
let expectedStatus;
async function answer({ requestId, request }) {
  pending++;
  try {
    const isAsk = new URL(request.url).pathname === '/api/ask';
    if (!isAsk && request.method !== 'GET') return await page('Fetch.failRequest', { requestId, errorReason: 'Aborted' });
    const { status, body } = isAsk ? { status: 200, body: ASK_FIXTURE } : await fromBackend(request.url);
    if (status >= 400 && status !== expectedStatus) errors.push(`HTTP ${status} ${new URL(request.url).pathname}`);
    await page('Fetch.fulfillRequest', { requestId, responseCode: status, responseHeaders: [{ name: 'content-type', value: 'application/json' }], body: body.toString('base64') });
  } catch (e) {
    errors.push(`request failed: ${request.url} ${e.message}`);
    await page('Fetch.failRequest', { requestId, errorReason: 'Failed' }).catch(() => {});
  } finally {
    pending--;
  }
}
onEvent = ({ method, params }) => {
  if (method === 'Fetch.requestPaused') answer(params);
  if (method === 'Log.entryAdded' && params.entry.level === 'error' && !/\/(api\/|health)/.test(params.entry.url)) errors.push(`${params.entry.text} ${params.entry.url ?? ''}`);
  if (method === 'Runtime.exceptionThrown') errors.push(params.exceptionDetails.exception?.description || params.exceptionDetails.text);
  if (method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(params.type)) errors.push(params.args.map((a) => a.value ?? a.description).join(' '));
};
await page('Page.enable');
await page('Runtime.enable');
await page('Log.enable');
await page('Fetch.enable', { patterns: [{ urlPattern: '*/api/*' }, { urlPattern: '*/health' }] });

const READY = `document.readyState === 'complete' && !!document.querySelector('main h1') && document.fonts.status === 'loaded' && !document.querySelector('[aria-busy=true]')`;
async function settle(condition = READY) {
  const deadline = Date.now() + 20_000;
  for (let quiet = 0; quiet < 3; ) {
    if (Date.now() > deadline) throw new Error(`timed out waiting for ${condition}`);
    await sleep(60);
    quiet = pending === 0 && (await evaluate(condition)) ? quiet + 1 : 0;
  }
}

mkdirSync(args.out, { recursive: true });
const started = Date.now();
const findings = [];
let variant = '';
let bootScript;
for (const job of jobs) {
  errors = [];
  ({ expectedStatus } = job);
  try {
    const next = `${job.width}-${job.theme}-${job.lang}`;
    if (next !== variant) {
      if (bootScript) await page('Page.removeScriptToEvaluateOnNewDocument', { identifier: bootScript });
      ({ identifier: bootScript } = await page('Page.addScriptToEvaluateOnNewDocument', { source: `localStorage.setItem('kzss.theme', '${job.theme}'); localStorage.setItem('kzss.lang', '${job.lang}')` }));
      await page('Emulation.setDeviceMetricsOverride', { width: job.width, height: HEIGHTS[job.width], deviceScaleFactor: 1, mobile: job.width < 1000 });
      await page('Emulation.setTouchEmulationEnabled', { enabled: job.width < 1000 });
      const { errorText } = await page('Page.navigate', { url: `${args.base}?variant=${next}${job.hash}` });
      if (errorText) throw new Error(`Cannot open ${args.base}: ${errorText}`);
      variant = next;
    } else {
      await evaluate(`document.querySelector('[role=dialog]')?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); location.hash = ${JSON.stringify(job.hash)}; scrollTo(0, 0)`);
    }
    await settle();
    if (job.click) {
      const target = `document.querySelector(${JSON.stringify(job.click)})`;
      await settle(`!!${target}`);
      await evaluate(`${target}.click()`);
      await sleep(300);
      await settle();
    }
    const { height, ...measured } = await evaluate(`(${measure})(${job.width})`);
    const dialog = await evaluate(`!!document.querySelector('[role=dialog]')`);
    const { data } = await page('Page.captureScreenshot', {
      format: 'png',
      captureBeyondViewport: !dialog,
      clip: { x: 0, y: 0, width: job.width, height: dialog ? HEIGHTS[job.width] : Math.min(height, 16_000), scale: 1 },
    });
    writeFileSync(join(args.out, `${job.key}.png`), Buffer.from(data, 'base64'));
    findings.push({ key: job.key, ...measured, errors });
  } catch (e) {
    if (/^(Chrome did not answer|Cannot open)/.test(e.message)) throw e;
    findings.push({ key: job.key, failed: [e.message], errors });
  }
}

const failed = findings.filter((f) => f.failed);
console.log(`${findings.length - failed.length} of ${jobs.length} screenshots in ${args.out} (${Math.round((Date.now() - started) / 1000)} s)`);
for (const kind of ['failed', 'errors', 'overflow', 'headings', 'spill', 'small']) {
  const where = new Map();
  for (const f of findings) for (const item of new Set(f[kind])) where.set(item, [...(where.get(item) || []), f.key]);
  console.log(`${kind}: ${where.size || 'none'}`);
  for (const [item, keys] of [...where].sort((a, b) => b[1].length - a[1].length).slice(0, 20)) console.log(`  ${item} | ${keys.length}x, ${keys[0]}`);
}
process.exit(!jobs.length || findings.some((f) => f.failed || f.errors.length) ? 1 : 0);
