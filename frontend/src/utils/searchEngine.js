import rawJournals from '../data/fallback_registry.json';

// Known enrichment data (ISSN, websites) from integration/enrichment, by level/no: numbers restart at every level
const ENRICHMENT = {
  '2/85': {
    issns: ['2707-9031', '2707-904X'],
    website: 'https://journal.astanait.edu.kz/index.php/ojs/',
    languages: ['en', 'ru']
  },
  '1/13': {
    issns: ['2307-308X', '2410-096X'],
    website: 'https://ejmca.enu.kz',
    languages: ['en']
  },
  '2/135': {
    issns: ['2617-7404'],
    website: 'https://jpcsit.kaznu.kz',
    languages: ['en', 'kk', 'ru']
  },
  '2/139': {
    issns: ['2411-6459'],
    website: 'https://ijict.iitu.edu.kz',
    languages: ['en']
  }
};

// Normalization function matching backend/app/normalize.py
export function normalize(text) {
  if (!text) return '';
  return text
    .toString()
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[«»""''„“”]/g, '')
    .replace(/[-–—]/g, ' ')
    .replace(/[.,:;!?()[\]{}]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

// Generate trigrams from a string
function getTrigrams(str) {
  const norm = `  ${str} `;
  const trigrams = new Set();
  for (let i = 0; i < norm.length - 2; i++) {
    trigrams.add(norm.slice(i, i + 3));
  }
  return trigrams;
}

// Trigram similarity (Dice coefficient over character trigrams)
export function trigramSimilarity(s1, s2) {
  if (!s1 || !s2) return 0;
  const n1 = normalize(s1);
  const n2 = normalize(s2);
  if (n1 === n2) return 1.0;
  if (n1.includes(n2) || n2.includes(n1)) return 0.85;

  const tri1 = getTrigrams(n1);
  const tri2 = getTrigrams(n2);
  let intersection = 0;
  for (const t of tri1) {
    if (tri2.has(t)) intersection++;
  }
  return (2.0 * intersection) / (tri1.size + tri2.size || 1);
}

const REMOVED = /алынып тасталды/i; // the list keeps removed entries, marked in the title
export const isRemoved = (journal) => REMOVED.test(journal.title);
const isPhrase = (s) => normalize(s).includes(' ');

// The names a journal is listed under: the title as written, the title without its former name, and each
// language of a multilingual title. A one-word side ("... - Mathematics") is a series, not a title.
function listedNames(title) {
  if (REMOVED.test(title)) return [];
  const current = title.replace(/\s*\(\s*бұрыңғы атауы.*$/i, '');
  const paren = current.match(/^(.+?)\s*\(([^()]+)\)$/);
  const sides = current.split(/\/|\s+[-–—]\s*|\s*[-–—]\s+/);
  const aliases = paren ? paren.slice(1) : sides.every(isPhrase) ? sides : [];
  return [title, current, ...aliases.filter(isPhrase)].map(normalize);
}

// Pre-process and index journals
export const journals = rawJournals.map((j, index) => {
  const jid = j.journal_id || index + 1;
  const enrichment = ENRICHMENT[`${j.level}/${j.no}`] || {};
  const normTitle = normalize(j.title);
  const normPub = normalize(j.publisher);
  const normSub = normalize(j.subject);
  
  // Extract alternate language titles if separated by '-' or parenthesis
  let altTitle = '';
  if (j.title.includes(' - ')) {
    const parts = j.title.split(' - ');
    altTitle = parts.slice(1).join(' - ');
  } else if (j.title.includes('(') && j.title.includes(')')) {
    const match = j.title.match(/\((.*?)\)/);
    if (match) altTitle = match[1];
  }

  return {
    ...j,
    journal_id: jid,
    alt_title: altTitle,
    issns: enrichment.issns || (j.issn ? [j.issn] : []),
    website: enrichment.website || null,
    languages: enrichment.languages || ['kk', 'ru', 'en'],
    normTitle,
    normPub,
    normSub,
    names: listedNames(j.title)
  };
});

/**
 * Perform search across indexed journals
 */
export function searchClient(query, options = {}) {
  const {
    method = 'hybrid',
    level = 'all',
    itCsOnly = false,
    subject = 'all',
    status = 'all',
    limit = 50,
    page = 1,
    pageSize = 10
  } = options;

  const qNorm = normalize(query);
  const qTokens = qNorm.split(' ').filter(Boolean);

  let filtered = journals;

  // Filter: List Level
  if (level && level !== 'all') {
    filtered = filtered.filter(j => String(j.level) === String(level));
  }

  // Filter: IT/CS only
  if (itCsOnly) {
    filtered = filtered.filter(j => j.is_itcs === true);
  }

  // Filter: Subject
  if (subject && subject !== 'all') {
    filtered = filtered.filter(j => j.subject && j.subject.toLowerCase().includes(subject.toLowerCase()));
  }

  // Filter: Status
  if (status && status !== 'all') {
    filtered = filtered.filter(j => !j.status || j.status.toLowerCase() === status.toLowerCase());
  }

  // If no query string, return all matching filters sorted by no/level
  if (!qNorm) {
    const total = filtered.length;
    const start = (page - 1) * pageSize;
    const items = filtered.slice(start, start + pageSize).map(j => ({
      ...j,
      matched_by: ['registry']
    }));
    return {
      total,
      page,
      pageSize,
      totalPages: Math.ceil(total / pageSize),
      items
    };
  }

  // Check ISSN direct lookup
  const cleanQ = query.replace(/[^\dXx-]/g, '');
  if (cleanQ.length >= 7) {
    const issnMatch = filtered.filter(j => j.issns && j.issns.some(issn => issn.replace('-', '') === cleanQ.replace('-', '')));
    if (issnMatch.length > 0) {
      return {
        total: issnMatch.length,
        page: 1,
        pageSize,
        totalPages: 1,
        items: issnMatch.map(j => ({ ...j, score: 1.0, matched_by: ['exact-issn'] }))
      };
    }
  }

  // Score journals based on method
  const scored = [];

  for (const j of filtered) {
    let score = 0;
    const matchedBy = new Set();

    // 1. Full-Text Search (token containment)
    let tokenMatches = 0;
    for (const token of qTokens) {
      if (j.normTitle.includes(token)) {
        tokenMatches += 2;
      } else if (j.normPub.includes(token) || j.normSub.includes(token)) {
        tokenMatches += 1;
      }
    }
    const ftsScore = qTokens.length > 0 ? tokenMatches / (qTokens.length * 2) : 0;
    if (ftsScore > 0.4) {
      matchedBy.add('fts');
    }

    // 2. Fuzzy / Trigram Matching
    const trgmTitle = trigramSimilarity(query, j.title);
    const trgmAlt = j.alt_title ? trigramSimilarity(query, j.alt_title) : 0;
    const maxTrgm = Math.max(trgmTitle, trgmAlt);
    if (maxTrgm > 0.25) {
      matchedBy.add('fuzzy');
    }

    // 3. Exact Substring Match
    const isSubstring = j.normTitle.includes(qNorm);
    if (isSubstring) {
      matchedBy.add('exact');
    }

    // 4. Semantic / Domain Match
    const itTopicKeywords = ['компьютер', 'информат', 'computer', 'it', 'artificial', 'software', 'technology', 'программ', 'ақпараттық'];
    const isQueryIT = itTopicKeywords.some(kw => qNorm.includes(kw));
    let semanticBoost = 0;
    if (isQueryIT && j.is_itcs) {
      semanticBoost = 0.35;
      matchedBy.add('semantic');
    }

    // Scoring combination according to method
    if (method === 'fts') {
      score = ftsScore;
    } else if (method === 'trgm') {
      score = maxTrgm;
    } else if (method === 'ilike') {
      score = isSubstring ? 1.0 : 0.0;
    } else if (method === 'vector') {
      score = (maxTrgm * 0.4) + (semanticBoost * 0.6);
      if (score > 0.2) matchedBy.add('semantic');
    } else {
      // Hybrid (RRF simulation)
      if (isSubstring) score += 0.5;
      score += ftsScore * 0.4;
      score += maxTrgm * 0.35;
      score += semanticBoost;
      if (score > 0.15) {
        matchedBy.add('hybrid');
      }
    }

    if (score > 0.08 || (isSubstring && score > 0)) {
      scored.push({
        ...j,
        score: Math.min(1.0, Number(score.toFixed(4))),
        matched_by: Array.from(matchedBy)
      });
    }
  }

  // Sort descending by score, then ascending by level
  scored.sort((a, b) => {
    if (b.score !== a.score) return b.score - a.score;
    return String(a.level).localeCompare(String(b.level));
  });

  const total = scored.length;
  const start = (page - 1) * pageSize;
  const items = scored.slice(start, start + pageSize);

  return {
    total,
    page,
    pageSize,
    totalPages: Math.ceil(total / pageSize),
    items
  };
}

const ISSN = /(?<!\d)(?=(\d{4}\s?([-\u2010-\u2015\u2212]?)\s?\d{3}[\dX])(?!\w))/gi;
const issnKey = (s) => s.replace(/[^\dX]/gi, '').toUpperCase();
const checkDigitOk = (key) => [...key].reduce((sum, c, i) => sum + (c === 'X' ? 10 : Number(c)) * (8 - i), 0) % 11 === 0;
// Without a dash, eight digits count as an ISSN only if the check digit is right.
const issnsIn = (query) => [...query.matchAll(ISSN)]
  .filter(([, text, dash]) => dash || checkDigitOk(issnKey(text)))
  .map(([, text]) => issnKey(text));

/**
 * Check recommended status for S3: found means an ISSN or a listed title matches, never a similarity score
 */
export function checkJournalStatus(query) {
  if (!query || !query.trim()) {
    return { found: false, recommended: false, error: 'Empty query' };
  }

  const issns = issnsIn(query);
  const asked = normalize(query);
  const top = issns.length
    ? journals.find(j => j.issns.some(issn => issns.includes(issnKey(issn))))
    // the same title can be listed under two subjects: the better level wins
    : journals.filter(j => j.names.includes(asked)).sort((a, b) => String(a.level).localeCompare(String(b.level)))[0];

  if (top) {
    return {
      found: true,
      recommended: true,
      journal_id: top.journal_id,
      title: top.title,
      level: top.level,
      publisher: top.publisher,
      subject: top.subject,
      issns: top.issns,
      order: top.order,
      inclusion: top.inclusion,
      is_itcs: top.is_itcs,
      as_of: '2026-09-15',
      source: {
        order_ref: top.order || 'Order No. 289',
        document: 'Перечень КОКСНВО МНВО РК (15.09.2026)'
      },
      disclaimer: 'Reflects the imported list, not an official certificate.'
    };
  }

  const similar = issns.length || !asked ? [] : searchClient(query).items.filter(j => j.names.length);
  return {
    found: false,
    recommended: false,
    issnUnknown: issns.length > 0,
    query,
    as_of: '2026-09-15',
    suggestions: similar.slice(0, 3).map(j => ({
      journal_id: j.journal_id,
      title: j.title,
      level: j.level,
      score: j.score
    })),
    disclaimer: 'Reflects the imported list, not an official certificate.'
  };
}
