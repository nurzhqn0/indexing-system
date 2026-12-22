import { describe, it, expect } from 'vitest';
import { searchClient, checkJournalStatus, journals, normalize } from './searchEngine.js';

const removed = journals.filter((j) => /алынып тасталды/i.test(j.title));
const listed = journals.filter((j) => !removed.includes(j));

describe('searchClient score', () => {
  it('browsing without a query has no score', () => {
    for (const j of searchClient('', { level: '2' }).items) expect(j.score).toBeUndefined();
  });
  it('a query is scored', () => {
    for (const j of searchClient('journal').items) expect(j.score).toBeGreaterThan(0);
  });
});

describe('checkJournalStatus: found means the title is the listed one', () => {
  it.each(['Nature', 'asdfgh qwerty', 'Quantum Gastronomy Letters', 'Mathematics', 'Вестник'])('%s is not in the list', (q) => {
    expect(checkJournalStatus(q).found).toBe(false);
  });
  it('a current title is found, without its former name', () => {
    expect(checkJournalStatus('  gumilyov journal of HISTORY ').found).toBe(true);
    expect(checkJournalStatus('Buketov Business Review')).toMatchObject({ found: true, title: expect.stringContaining('Buketov') });
  });
  it('a former name alone is not a current title', () => {
    expect(checkJournalStatus('Қарағанды университетінің хабаршысы. Серия экономика').found).toBe(false);
  });
  it('each language of a multilingual title is a title', () => {
    for (const q of ['Педагогические измерения', 'Eurasian agrotechnical journal', 'Наука и здравоохранение', 'Eurasian Journal of Economic and Business Studies']) {
      expect(checkJournalStatus(q).found, q).toBe(true);
    }
  });
  it('every listed title is found as written, so a suggestion chip never leads to "not in the list"', () => {
    for (const j of listed) {
      const best = listed.filter((x) => normalize(x.title) === normalize(j.title)).map((x) => x.level).sort()[0];
      expect(checkJournalStatus(j.title), j.title).toMatchObject({ found: true, level: best });
    }
  });
  it('a journal listed again after its removal is found at its new level', () => {
    expect(checkJournalStatus('Қазақстан фармациясы')).toMatchObject({ found: true, level: '3' });
  });
  it('a removed entry is neither found nor suggested', () => {
    expect(removed.length).toBe(2);
    for (const q of [...removed.map((j) => j.title), 'ҚР ҰҒА Хабаршысы']) {
      const r = checkJournalStatus(q);
      expect(r.found, q).toBe(false);
      for (const s of r.suggestions) expect(removed.map((j) => j.journal_id)).not.toContain(s.journal_id);
    }
  });
});

describe('ISSN and website', () => {
  it('belong to one journal each: list numbers restart at every level', () => {
    const withIssn = journals.filter((j) => j.issns.length);
    expect(withIssn.length).toBe(4);
    expect(withIssn.filter((j) => j.website === 'https://ejmca.enu.kz').map((j) => j.title))
      .toEqual(['Eurasian Journal of Mathematical and Computer Applications']);
  });
});

it('checkJournalStatus: punctuation alone suggests nothing', () => {
  expect(checkJournalStatus('---')).toMatchObject({ found: false, suggestions: [] });
});

describe('checkJournalStatus: ISSN', () => {
  it('a known ISSN finds its journal, also with text around it', () => {
    for (const q of ['2707-9031', 'ISSN 2707–9031', '1111-2222, eissn 2410-096x', '27079031', 'ISSN 2707 9031', '2019 2707-9031']) {
      expect(checkJournalStatus(q).found, q).toBe(true);
    }
  });
  it('an unknown ISSN is reported as one that cannot be checked', () => {
    for (const q of ['1234-5678', '26167182', 'ISSN 2616 7182', 'ISSN 2616-7700', 'Gumilyov Journal of History 2616-770X']) {
      expect(checkJournalStatus(q), q).toMatchObject({ found: false, issnUnknown: true, query: q });
    }
  });
  it('a title without an ISSN is not treated as one', () => {
    for (const q of ['Nature', 'Nature 12345678', 'Nature 2023 2024']) expect(checkJournalStatus(q).issnUnknown, q).toBe(false);
  });
});
