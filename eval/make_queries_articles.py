"""S6: build eval/queries_articles.jsonl (deterministic, seed 12345).
Step 1 (always): sample target articles, stratified by source and language -> eval/queries_articles_targets.json
Step 2 (when eval/queries_articles_drafts.json exists): assemble the final query set.
  - paraphrase / cross-lingual / topic wording is drafted by the language model (source: ai_draft) in the drafts file;
  - author queries: 20 sampled NAMES (seeded; no cluster, no author_id, no qrels here - the qrels come from human pooled
    judging, see author_pool.py); the 10 Cyrillic ones are typed by the team in judging/author_queries_cyrillic_TODO.csv;
  - typo queries: typos (seeded) applied to known-item queries drafted for 15 FRESH targets (disjoint from all others);
  - a paraphrase may not copy any 4-word sequence of the target's title or abstract (checked here).
Drafting never looks at system rankings. `cd backend && .venv/bin/python ../eval/make_queries_articles.py`"""
import csv
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

HERE = ROOT / "eval"
SEED = 12345
TARGETS = HERE / "queries_articles_targets.json"
DRAFTS = HERE / "queries_articles_drafts.json"
OUT = HERE / "queries_articles.jsonl"
CYR_TODO = HERE / "judging" / "author_queries_cyrillic_TODO.csv"
DEV_GOLD = HERE / "authors_gold.json"

# (kind, source, query language, required article text languages (exact set) or None, n)
PARAPHRASE_STRATA = [("aitu", "en", None, 10), ("aitu", "ru", None, 3), ("enu", "ru", None, 9),
                     ("enu", "en", None, 4), ("enu", "kk", None, 4)]
XLING_STRATA = [("aitu", "ru", ("en",), 9), ("aitu", "kk", ("en",), 8), ("aitu", "en", ("ru",), 5),
                ("enu", "kk", ("en", "ru"), 2), ("enu", "en", ("kk", "ru"), 1)]
TYPO_STRATA = [("aitu", "en", None, 6), ("enu", "ru", None, 5), ("enu", "en", None, 2), ("enu", "kk", None, 2)]
N_TOPIC, N_AUTHOR, N_TYPO = 30, 20, 15
ABSTRACT_SHOW = 700


# ---------------------------------------------------------------- pure helpers (unit-tested)

def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def ngrams(ws: list[str], n: int = 4) -> set:
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def copied_4grams(query: str, source_texts: list[str]) -> list[tuple]:
    """4-word sequences of the query that also occur in any of the source texts."""
    q = ngrams(words(query))
    src = set()
    for t in source_texts:
        src |= ngrams(words(t))
    return sorted(q & src)


def make_typos(q: str, rng: random.Random) -> str:
    """1-2 typos (adjacent swap, deletion, doubling) inside words of at least 5 letters."""
    toks = q.split(" ")
    cand = [i for i, t in enumerate(toks) if len(t) >= 5 and t.isalpha()]
    if not cand:
        return q
    for i in rng.sample(cand, min(len(cand), rng.choice([1, 2]))):
        t = toks[i]
        p = rng.randrange(1, len(t) - 1)
        op = rng.choice(["swap", "del", "dup"])
        if op == "swap" and t[p] != t[p + 1]:
            t = t[:p] + t[p + 1] + t[p] + t[p + 2:]
        elif op == "del":
            t = t[:p] + t[p + 1:]
        else:
            t = t[:p] + t[p] + t[p:]
        toks[i] = t
    return " ".join(toks)


_REV = [("shch", "щ"), ("sch", "щ"), ("zh", "ж"), ("kh", "х"), ("sh", "ш"), ("ch", "ч"), ("ts", "ц"),
        ("yu", "ю"), ("ya", "я"), ("ye", "е"), ("yo", "ё"), ("ay", "ай"), ("ey", "ей"), ("oy", "ой"),
        ("uy", "уй"), ("iy", "ий")]
_REV1 = dict(zip("abvgdezijklmnoprstufhcyqwx", "абвгдезийклмнопрстуфхкыкву"))
_REV1["x"] = "кс"
_REV1["c"] = "к"
_REV1["j"] = "дж"


def latin_to_cyrillic(text: str) -> str:
    """Reverse transliteration (acceptable for generating the cross-script author queries)."""
    low, out, i = text.lower(), [], 0
    while i < len(low):
        for lat, cyr in _REV:
            if low.startswith(lat, i) and not (lat in ("ay", "ey", "oy", "uy", "iy") and low[i + 2:i + 3] in tuple("aeiou")):
                out.append(cyr)
                i += len(lat)
                break
        else:
            ch = low[i]
            if ch in "aeou" and i + 1 < len(low) and low[i + 1] == "i" and (i + 2 == len(low) or low[i + 2] not in "aeiouy"):
                out.append(_REV1[ch] + "й")  # ai/ei/oi/ui before a consonant or at the end
                i += 2
                continue
            out.append(_REV1.get(ch, ch))
            i += 1
    res = "".join(out)
    return " ".join(w[:1].upper() + w[1:] for w in res.split(" "))


# ---------------------------------------------------------------- database part

def load_articles(conn):
    arts = {}
    for aid, src, plang in conn.execute(
            "SELECT article_id, source_key, primary_lang FROM articles WHERE status = 'active' ORDER BY article_id"):
        arts[aid] = {"article_id": aid, "source": src, "primary_lang": plang, "texts": {}}
    for aid, lang, field, text in conn.execute("SELECT article_id, lang, field, text FROM article_texts ORDER BY 1, 2, 3"):
        if aid in arts:
            arts[aid]["texts"].setdefault(lang, {})[field] = text
    for a in arts.values():
        a["langs"] = sorted(a["texts"])
    return arts


def sample_targets(arts):
    rng = random.Random(SEED)
    used, out = set(), []
    for kind, strata in (("known_item_xling", XLING_STRATA), ("known_item_paraphrase", PARAPHRASE_STRATA),
                         ("known_item_typo_base", TYPO_STRATA)):
        for src, qlang, exact, n in strata:
            if exact is None:  # paraphrase: article has a title and abstract in the query language
                pool = [a for a in arts.values() if a["source"] == src and qlang in a["texts"]
                        and "abstract" in a["texts"][qlang] and a["article_id"] not in used]
            else:
                pool = [a for a in arts.values() if a["source"] == src and tuple(a["langs"]) == tuple(sorted(exact))
                        and a["article_id"] not in used]
            pool.sort(key=lambda a: a["article_id"])
            for a in rng.sample(pool, n):
                used.add(a["article_id"])
                out.append({"article_id": a["article_id"], "kind": kind, "query_lang": qlang, "source": src,
                            "text_langs": a["langs"], "primary_lang": a["primary_lang"],
                            "texts": {l: {"title": t.get("title", ""), "abstract": t.get("abstract", "")[:ABSTRACT_SHOW]}
                                      for l, t in a["texts"].items()}})
    return out


def dev_gold_names():
    """Every raw author name that appears in the clusterer development set (authors_gold.json). Independent of system output."""
    names = set()
    for e in json.loads(DEV_GOLD.read_text(encoding="utf-8")):
        names |= {e["a_raw"], e["b_raw"]}
    return names


def author_queries(conn, rng):
    """20 author NAMES (no qrels here). Names are sampled from Latin-script author_variants that share family_key and the
    same full given name (>= 3 letters) and have >= 2 active papers (so a name has something to find); no clusterer output
    and no authors.author_id is used. The first 10 are the Cyrillic queries (typed by the team), the other 10 are Latin.
    Groups containing any name of the clusterer development set (authors_gold.json) are skipped; this does not depend on
    any system output."""
    bad = dev_gold_names()
    groups = {}
    for vid, raw, fam, given, fk, script in conn.execute(
            "SELECT variant_id, raw_name, family, given, family_key, script FROM author_variants ORDER BY variant_id"):
        g = re.sub(r"[^\w]", "", (given or "").lower())
        if script == "latin" and len(g) >= 3 and fk:
            groups.setdefault((fk, g), []).append((vid, raw, fam, given))
    arts = {}
    for vid, aid in conn.execute("SELECT aa.variant_id, aa.article_id FROM article_authors aa JOIN articles a USING (article_id) WHERE a.status = 'active'"):
        arts.setdefault(vid, set()).add(aid)
    cands = []
    for key in sorted(groups):
        vs = groups[key]
        targets = sorted(set().union(*(arts.get(v[0], set()) for v in vs)))
        if len(targets) >= 2 and not ({v[1] for v in vs} & bad):
            cands.append((vs[0][2].strip(), vs[0][3].strip(), targets, [v[1] for v in vs]))
    big = [c for c in cands if len(c[2]) >= 5]
    small = [c for c in cands if len(c[2]) < 5]
    pick = rng.sample(big, min(8, len(big)))
    pick += rng.sample(small, N_AUTHOR - len(pick))
    rng.shuffle(pick)
    out = []
    for i, (fam, given, _targets, _raws) in enumerate(pick):
        cross = i < N_AUTHOR // 2
        name = f"{fam} {given}"
        out.append({"name": name, "cross_script": cross, "latin_q": f"{given} {fam}" if i % 2 else name})
    return out


def cyrillic_source() -> str:
    """"ai_draft" when the Cyrillic queries were filled by the LLM judge (judging/llm_judges_meta.json), else "team"."""
    meta = CYR_TODO.parent / "llm_judges_meta.json"
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")).get("cyrillic_queries_source") == "ai_draft":
        return "ai_draft"
    return "team"


def cyrillic_todo(authors):
    """Create/refresh the team's TODO sheet (never overwrites what the team typed for the same name).
    Returns ({(query_id, latin_name): typed text}, [query_ids whose typed text was dropped because the sampled name changed])."""
    typed, dropped = {}, []
    if CYR_TODO.exists():
        with CYR_TODO.open(encoding="utf-8", newline="") as f:
            typed = {(r["query_id"], r["latin_name"]): r["cyrillic_as_typed_by_team"].strip() for r in csv.DictReader(f)}
    current = {(f"aut-{i:02d}", a["name"]) for i, a in enumerate(authors, 1) if a["cross_script"]}
    dropped = sorted({q for (q, _n), t in typed.items() if t and (q, _n) not in current})
    CYR_TODO.parent.mkdir(parents=True, exist_ok=True)
    with CYR_TODO.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["query_id", "latin_name", "cyrillic_as_typed_by_team"])
        for i, a in enumerate(authors, 1):
            if a["cross_script"]:
                qid = f"aut-{i:02d}"
                w.writerow([qid, a["name"], typed.get((qid, a["name"]), "")])
    return typed, dropped


# ---------------------------------------------------------------- assembly

def assemble(targets, drafts, arts, authors, topics):
    rows, problems = [], []

    def article_langs(aid):
        return set(arts[aid]["langs"])

    def check_draft(key, t, q):
        bad = copied_4grams(q, [x for l in arts[t["article_id"]]["texts"].values() for x in l.values()])
        if bad:
            problems.append(f"{key} {t['article_id']}: copied 4-grams {bad[:2]}")

    for kind, key, prefix in (("known_item_paraphrase", "paraphrase", "kip"), ("known_item_xling", "xling", "kix")):
        i = 0
        for t in targets:
            if t["kind"] != kind:
                continue
            i += 1
            q = drafts.get(key, {}).get(str(t["article_id"]))
            if not q:
                problems.append(f"missing draft {key} {t['article_id']}")
                continue
            check_draft(key, t, q)
            rows.append({"id": f"{prefix}-{i:02d}", "type": kind, "lang": t["query_lang"], "q": q, "targets": [t["article_id"]],
                         "cross_lingual": t["query_lang"] not in article_langs(t["article_id"]), "source": "ai_draft"})
    for i, t in enumerate(topics, 1):
        rows.append({"id": f"top-{i:02d}", "type": "topic", "lang": t["lang"], "q": t["q"], "targets": [],
                     "cross_lingual": False, "source": "ai_draft"})
    typed, dropped = cyrillic_todo(authors)
    if dropped:
        print(f"WARNING: sampled name changed, team-typed Cyrillic query dropped (retype) for {dropped}")
    for i, a in enumerate(authors, 1):
        qid = f"aut-{i:02d}"
        row = {"id": qid, "type": "author", "lang": "ru" if a["cross_script"] else "en", "name": a["name"], "targets": [],
               "cross_lingual": False, "source": cyrillic_source() if a["cross_script"] else "ai_draft", "qrels": "judging/author_pool"}
        if a["cross_script"]:
            row["q"] = typed.get((qid, a["name"]), "")
            if not row["q"]:
                row["pending"] = "cyrillic_query_by_team"
        else:
            row["q"] = a["latin_q"]
        rows.append(row)
    ti = 0
    for t in targets:
        if t["kind"] != "known_item_typo_base":
            continue
        ti += 1
        base = drafts.get("typo", {}).get(str(t["article_id"]))
        if not base:
            problems.append(f"missing draft typo {t['article_id']}")
            continue
        check_draft("typo", t, base)
        rows.append({"id": f"typ-{ti:02d}", "type": "typo", "lang": t["query_lang"],
                     "q": make_typos(base, random.Random(SEED + 100 + ti)), "targets": [t["article_id"]],
                     "cross_lingual": t["query_lang"] not in article_langs(t["article_id"]), "source": "ai_draft"})
    return rows, problems


def main():
    import psycopg
    from app.build_authors import DSN
    with psycopg.connect(DSN) as conn:
        arts = load_articles(conn)
        targets = sample_targets(arts)
        TARGETS.write_text(json.dumps(targets, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"targets: {len(targets)} -> {TARGETS}")
        if not DRAFTS.exists():
            print("no drafts file yet; stopping after step 1")
            return
        drafts = json.loads(DRAFTS.read_text(encoding="utf-8"))
        authors = author_queries(conn, random.Random(SEED + 2))
    rows, problems = assemble(targets, drafts, arts, authors, drafts.get("topic", []))
    if len(drafts.get("topic", [])) != N_TOPIC:
        problems.append(f"expected {N_TOPIC} topic drafts, got {len(drafts.get('topic', []))}")
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems))
        sys.exit(1)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    from collections import Counter
    print(f"{len(rows)} queries -> {OUT}", dict(Counter(r["type"] for r in rows)))
    print("cross_lingual true:", sum(r["cross_lingual"] for r in rows), "| pending:", [r["id"] for r in rows if r.get("pending")])


if __name__ == "__main__":
    main()
