// Pure helpers of the Ask page: answer text to display blocks, marker to source mapping, copy text, recent list.
// Everything here yields plain text; the page renders it with text interpolation only (never as HTML).
import { splitAnswer } from './citations.js';
import { decodeEntities } from './articleText.js';

const BULLET = /^\s*[-*•]\s+(.*)$/;

// Citation list indexed by its number n.
export function sourcesByN(citations) {
  return Object.fromEntries((citations || []).map((c) => [c.n, c]));
}

// Marker -> its sources. Numbers without a source are dropped (splitAnswer only emits known numbers).
export function markerSources(nums, byN) {
  return (nums || []).map((n) => byN[n]).filter(Boolean);
}

// One line -> inline parts: { type: 'text'|'bold'|'cite', text | nums }. `**x**` becomes bold (the model writes
// light markdown); a cite inside bold keeps being a cite.
function inline(line, citations) {
  const parts = [];
  let bold = false;
  for (const seg of splitAnswer(line, citations)) {
    if (seg.type === 'cite') {
      parts.push({ type: 'cite', nums: seg.nums, raw: seg.raw });
      continue;
    }
    seg.text.split('**').forEach((piece, i) => {
      if (i > 0) bold = !bold;
      if (piece) parts.push({ type: bold ? 'bold' : 'text', text: piece });
    });
  }
  return parts;
}

// Answer -> blocks: { type: 'p', parts } or { type: 'ul', items: [parts, ...] }. Blank lines separate paragraphs,
// lines starting with "- " / "* " are list items (consecutive ones form one list).
export function answerBlocks(answer, citations = []) {
  const blocks = [];
  let para = [];
  const flush = () => {
    if (para.length) blocks.push({ type: 'p', parts: inline(para.join(' '), citations) });
    para = [];
  };
  for (const raw of decodeEntities(String(answer ?? '')).split('\n')) {
    const line = raw.trim();
    const m = BULLET.exec(raw);
    if (!line) flush();
    else if (m) {
      flush();
      const last = blocks[blocks.length - 1];
      const parts = inline(m[1].trim(), citations);
      if (last && last.type === 'ul') last.items.push(parts);
      else blocks.push({ type: 'ul', items: [parts] });
    } else para.push(line);
  }
  flush();
  return blocks;
}

// Plain text for the clipboard: the answer without markdown bold, then a numbered source list.
export function formatAnswerForCopy(answer, citations = [], { sourcesLabel = 'Sources' } = {}) {
  const text = decodeEntities(String(answer ?? '')).replace(/\*\*/g, '').trim();
  const lines = (citations || []).map((c) => {
    const bits = [decodeEntities(c.title) || '', c.journal, c.year, c.doi ? `doi:${c.doi}` : ''].filter(Boolean);
    return `[${c.n}] ${bits.join(', ')}`;
  });
  return lines.length ? `${text}\n\n${sourcesLabel}:\n${lines.join('\n')}` : text;
}

// Recent questions, newest first, no duplicates (a repeat moves to the front), at most `max`.
export function pushRecent(list, question, max = 5) {
  const q = String(question ?? '').trim();
  if (!q) return list.slice(0, max);
  return [q, ...list.filter((x) => x !== q)].slice(0, max);
}
