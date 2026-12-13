import { describe, it, expect } from 'vitest';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { translations } from './translations.js';
import { DEMO_INPUTS, DEMO_CLICKS, DEMO_ARTICLES, DEMO_ARTICLE_IDS, DEMO_YEAR, HOME_EXAMPLES, ADVANCED_EXAMPLES, STATUS_SAMPLES } from '../utils/demoInputs.js';
import { addFacet } from '../utils/queryHelp.js';

// UI examples and the demo script must not reuse names, queries or topics from the evaluation data.
const root = resolve(__dirname, '../../..');
const evalDir = resolve(root, 'eval');

const REQUIRED = ['authors_test_pairs.csv', 'authors_gold.json', 'queries_articles.jsonl', 'rag_questions.jsonl'];
const listing = (dir, ext) => readdirSync(dir).filter((f) => f.endsWith(ext)).map((f) => resolve(dir, f));
const files = [
  ...listing(evalDir, '.csv'),
  ...listing(resolve(evalDir, 'judging'), '.csv'),
  ...listing(resolve(evalDir, 'judging'), '.json'), // pool_index.json is the authoritative pool list
  ...listing(evalDir, '.json'),
  ...listing(evalDir, '.jsonl'),
];
const resultFiles = listing(resolve(evalDir, 'results'), '.json');
const read = (fs) => fs.map((f) => readFileSync(f, 'utf8').toLowerCase()).join('\n');
const inputs = read(files); // pools, qrels, targets, labels, queries
const corpus = inputs + '\n' + read(resultFiles);

const words = (s, min) => s.toLowerCase().split(/[^\p{L}]+/u).filter((w) => w.length >= min);
const evalWords = new Set(words(corpus, 3));
const SYNTAX = new Set(['and', 'not', 'title', 'abs', 'key', 'pubyear', 'language', 'srctitle', 'auth', 'doi']);

function jaccard(a, b) {
  const x = new Set(a);
  const y = new Set(b);
  const inter = [...x].filter((w) => y.has(w)).length;
  return inter / (x.size + y.size - inter || 1);
}
const ragQuestions = readFileSync(resolve(evalDir, 'rag_questions.jsonl'), 'utf8')
  .split('\n')
  .filter(Boolean)
  .map((l) => JSON.parse(l).q);
const maxJaccard = (q) => Math.max(...ragQuestions.map((r) => jaccard(words(q, 3), words(r, 3))));

describe('eval files are present', () => {
  it('all expected files exist and the glob found data', () => {
    for (const f of REQUIRED) expect(existsSync(resolve(evalDir, f)), f).toBe(true);
    expect(files.length).toBeGreaterThanOrEqual(REQUIRED.length);
    expect(corpus.length).toBeGreaterThan(1000);
    expect(ragQuestions.length).toBeGreaterThan(0);
  });
});

describe('example strings do not reuse eval data', () => {
  for (const [lang, tr] of Object.entries(translations)) {
    for (const key of ['askEx1', 'askEx2', 'askEx3']) {
      it(`${lang}.${key} is not close to a RAG question`, () => {
        expect(typeof tr[key]).toBe('string');
        expect(maxJaccard(tr[key])).toBeLessThan(0.35);
      });
    }
  }
});

// Run outputs (results/) list every retrieved id for every query, so ids are checked against the inputs only.
const IDS = new Set(inputs.match(/(?<!\d)\d{3,5}(?!\d)/g));

describe('demo script inputs and clicks do not reuse eval data', () => {
  for (const [name, input] of Object.entries(DEMO_INPUTS)) {
    it(`typed: ${name}`, () => {
      for (const tok of words(input, 3)) if (!SYNTAX.has(tok)) expect(evalWords.has(tok), tok).toBe(false);
    });
  }
  for (const [name, text] of Object.entries(DEMO_CLICKS)) {
    // Author names: every >=4-letter token is absent. Article titles: shown for the ids checked below.
    if (Object.hasOwn(DEMO_ARTICLES, name)) {
      it(`article title: ${name}`, () => {
        expect(inputs.includes(text.toLowerCase())).toBe(false);
      });
      continue;
    }
    it(`clicked: ${name}`, () => {
      for (const tok of words(text, 4)) expect(corpus.includes(tok), tok).toBe(false);
    });
  }
  it('demo articles are not in any eval pool, qrels, target or label file', () => {
    for (const key of Object.keys(DEMO_ARTICLES)) expect(DEMO_CLICKS[key]).toBeTruthy();
    for (const id of DEMO_ARTICLE_IDS) expect(IDS.has(String(id)), String(id)).toBe(false);
  });
  const filtered = addFacet(DEMO_INPUTS.advanced, 'year', DEMO_YEAR);
  it('the full query after the year facet is absent from evaluation inputs', () => {
    expect(inputs.includes(filtered.toLowerCase())).toBe(false);
  });
  // docs/demo_script.md is defence material kept out of the public repo (.git/info/exclude), so CI has no copy.
  const demoScript = resolve(root, 'docs/demo_script.md');
  it.skipIf(!existsSync(demoScript))('docs/demo_script.md contains every typed input, click and article id', () => {
    const md = readFileSync(demoScript, 'utf8');
    for (const v of [...Object.values(DEMO_INPUTS), ...Object.values(DEMO_CLICKS)]) expect(md.includes(v), v).toBe(true);
    for (const id of DEMO_ARTICLE_IDS) expect(md.includes(String(id)), String(id)).toBe(true);
    expect(md.includes(filtered), filtered).toBe(true);
    expect(md.includes(translations.en.askEx1)).toBe(true);
    expect(md.includes(translations.en.askEx3)).toBe(true);
  });
  it('demo ask questions are not close to a RAG question', () => {
    expect(maxJaccard(translations.en.askEx1)).toBeLessThan(0.35);
    expect(maxJaccard(translations.en.askEx3)).toBeLessThan(0.35);
  });
});

// Home page example chips: three per scope in every UI language.
describe('home page examples do not reuse eval data', () => {
  it('every language has three examples for each of the four scopes', () => {
    expect(Object.keys(HOME_EXAMPLES).sort()).toEqual(Object.keys(translations).sort());
    for (const [lang, byScope] of Object.entries(HOME_EXAMPLES)) {
      expect(Object.keys(byScope).sort(), lang).toEqual(['articles', 'ask', 'authors', 'journals']);
      for (const [scope, list] of Object.entries(byScope)) {
        expect(list.length, `${lang}.${scope}`).toBe(3);
        expect(new Set(list).size, `${lang}.${scope} distinct`).toBe(3);
      }
    }
  });
  for (const [lang, byScope] of Object.entries(HOME_EXAMPLES)) {
    for (const scope of ['articles', 'journals', 'authors']) {
      it(`${lang}.${scope}: typed words are absent from eval`, () => {
        for (const ex of byScope[scope]) for (const tok of words(ex, 3)) expect(evalWords.has(tok), `${ex}: ${tok}`).toBe(false);
      });
    }
    it(`${lang}.ask: not close to a RAG question`, () => {
      for (const ex of byScope.ask) expect(maxJaccard(ex), ex).toBeLessThan(0.35);
    });
  }
  it('home examples are not in the demo script inputs', () => {
    const typed = new Set(Object.values(DEMO_INPUTS));
    for (const byScope of Object.values(HOME_EXAMPLES)) for (const list of Object.values(byScope)) for (const ex of list) expect(typed.has(ex)).toBe(false);
  });
});

// Results pages: advanced-query examples (help and empty state) and the status-check samples.
describe('results page examples do not reuse eval data', () => {
  it('advanced examples: typed words are absent from eval', () => {
    expect(ADVANCED_EXAMPLES.length).toBeGreaterThanOrEqual(3);
    for (const ex of ADVANCED_EXAMPLES) {
      for (const tok of words(ex, 3)) if (!SYNTAX.has(tok)) expect(evalWords.has(tok), `${ex}: ${tok}`).toBe(false);
    }
  });
  it('status samples: the whole text is absent from the eval inputs', () => {
    for (const s of STATUS_SAMPLES) expect(inputs.includes(s.toLowerCase()), s).toBe(false);
  });
});
