import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { answerBlocks, formatAnswerForCopy, markerSources, pushRecent, sourcesByN } from './askAnswer.js';
import { splitAnswer } from './citations.js';

const cites = [1, 2, 3].map((n) => ({ n, article_id: 100 + n, title: `T${n}`, journal: 'J', year: 2020 + n, doi: n === 2 ? '10.1/x' : null }));

describe('answerBlocks', () => {
  it('paragraphs, lists, bold and cites', () => {
    const b = answerBlocks('Intro **key** text [1].\n\n- **A:** one [2][3].\n- B two.\nTail', cites);
    expect(b.map((x) => x.type)).toEqual(['p', 'ul', 'p']);
    expect(b[0].parts).toEqual([
      { type: 'text', text: 'Intro ' }, { type: 'bold', text: 'key' }, { type: 'text', text: ' text ' },
      { type: 'cite', nums: [1], raw: '[1]' }, { type: 'text', text: '.' },
    ]);
    expect(b[1].items).toHaveLength(2);
    expect(b[1].items[0].filter((p) => p.type === 'cite').map((p) => p.nums)).toEqual([[2], [3]]);
  });
  it('unknown number stays text, years stay', () => {
    const [p] = answerBlocks('See [9] and [2021] and [1, 2019]', cites);
    expect(p.parts.filter((x) => x.type === 'cite')).toHaveLength(1);
    expect(p.parts.map((x) => x.text || '').join('')).toContain('[9] and [2021]');
  });
  it('decodes entities and never produces markup', () => {
    const [p] = answerBlocks('a&nbsp;b &lt;i&gt; [1]', cites);
    expect(p.parts[0].text).toBe('a b <i> ');
  });
  it('empty answer', () => {
    expect(answerBlocks('', cites)).toEqual([]);
    expect(answerBlocks(null)).toEqual([]);
  });
});

describe('markerSources', () => {
  it('maps numbers to sources and drops unknown', () => {
    const by = sourcesByN(cites);
    expect(markerSources([1, 3, 7], by).map((c) => c.article_id)).toEqual([101, 103]);
    expect(markerSources(undefined, by)).toEqual([]);
  });
});

describe('formatAnswerForCopy', () => {
  it('answer plus numbered sources, no markdown', () => {
    const s = formatAnswerForCopy('**A** found [1][2].', cites, { sourcesLabel: 'Src' });
    expect(s).toBe('A found [1][2].\n\nSrc:\n[1] T1, J, 2021\n[2] T2, J, 2022, doi:10.1/x\n[3] T3, J, 2023');
  });
  it('no citations: just the answer', () => {
    expect(formatAnswerForCopy('Nothing.', [])).toBe('Nothing.');
  });
});

describe('pushRecent', () => {
  it('newest first, deduped, bounded', () => {
    let l = [];
    for (const q of ['a', 'b', 'c', 'd', 'e', 'f']) l = pushRecent(l, q);
    expect(l).toEqual(['f', 'e', 'd', 'c', 'b']);
    expect(pushRecent(l, 'd')).toEqual(['d', 'f', 'e', 'c', 'b']);
  });
  it('ignores blanks and does not mutate', () => {
    const l = ['a'];
    expect(pushRecent(l, '  ')).toEqual(['a']);
    pushRecent(l, 'b');
    expect(l).toEqual(['a']);
  });
});

describe('saved real answer (fixture)', () => {
  const fx = JSON.parse(readFileSync(resolve(__dirname, '../pages/__fixtures__/ask_answer.json'), 'utf8'));
  it('every cited number maps to a source', () => {
    const by = sourcesByN(fx.citations);
    const nums = splitAnswer(fx.answer, fx.citations).filter((s) => s.type === 'cite').flatMap((s) => s.nums);
    expect(nums.length).toBeGreaterThan(3);
    for (const n of nums) expect(by[n], `source ${n}`).toBeTruthy();
  });
  it('blocks: an intro paragraph and one list of five items, with markers inside', () => {
    const b = answerBlocks(fx.answer, fx.citations);
    expect(b.map((x) => x.type)).toEqual(['p', 'ul']);
    expect(b[1].items).toHaveLength(5);
    expect(b[1].items.every((it) => it.some((p) => p.type === 'cite'))).toBe(true);
  });
  it('the saved question is not an eval question', () => {
    const rag = readFileSync(resolve(__dirname, '../../../eval/rag_questions.jsonl'), 'utf8').toLowerCase();
    expect(rag.includes(fx.question.toLowerCase())).toBe(false);
  });
});
