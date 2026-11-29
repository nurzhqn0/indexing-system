// Split an LLM answer into text and citation segments (contract: docs/stages/F_api.md, POST /api/ask).
// [n], [a-b] and [a, b] / [a; b] are citations; 1900..2100 are years (same rules as backend check_citations).
const BRACKET = /\[([^\[\]]+)\]/g;
const LIST = /^\s*\d+(?:\s*[-–—]\s*\d+)?(?:\s*[,;]\s*\d+(?:\s*[-–—]\s*\d+)?)*\s*$/;
const MAX_RANGE = 50;

const isYear = (n) => n >= 1900 && n <= 2100;

// Numbers of every part, plus the text (as written) of the parts that are years or year ranges.
function expand(inner) {
  const nums = [];
  const yearTexts = [];
  for (const part of inner.split(/[,;]/)) {
    const m = part.match(/^\s*(\d+)(?:\s*[-–—]\s*(\d+))?\s*$/);
    const a = Number(m[1]);
    const b = m[2] === undefined ? a : Number(m[2]);
    // Like backend _expand: a reversed or huge range falls back to its two endpoints.
    const partNums = [];
    if (b < a || b - a >= MAX_RANGE) partNums.push(a, b);
    else for (let n = a; n <= b; n++) partNums.push(n);
    if (partNums.every(isYear)) yearTexts.push(part.trim());
    else if (partNums.some(isYear)) yearTexts.push(...partNums.filter(isYear).map(String));
    nums.push(...partNums);
  }
  return { nums, yearTexts };
}

export function splitAnswer(answer, citations = []) {
  const text = String(answer ?? '');
  const known = new Set((citations || []).map((c) => c.n));
  const out = [];
  const pushText = (s) => {
    if (!s) return;
    const last = out[out.length - 1];
    if (last && last.type === 'text') last.text += s;
    else out.push({ type: 'text', text: s });
  };
  let pos = 0;
  for (const m of text.matchAll(BRACKET)) {
    pushText(text.slice(pos, m.index));
    pos = m.index + m[0].length;
    const ex = LIST.test(m[1]) ? expand(m[1]) : null;
    const refs = ex && ex.nums.filter((n) => !isYear(n)); // years are not citations
    if (!refs || !refs.length || !refs.every((n) => known.has(n))) pushText(m[0]);
    else {
      out.push({ type: 'cite', nums: [...new Set(refs)], raw: m[0] });
      // Keep a dropped year readable, as written: "[1, 2019-2021]" renders as "[1]" + ", 2019-2021".
      if (ex.yearTexts.length) pushText(`, ${ex.yearTexts.join(', ')}`);
    }
  }
  pushText(text.slice(pos));
  return out;
}
