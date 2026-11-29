"""P5a: two blind LLM judges fill the rater CSVs (human raters were replaced at the user's decision, 2026-11-14).
Rater 1 / A = gemini-pro-latest, rater 2 / B = gemma-4-31b-it. Every label is `ai_draft`; provenance goes to
eval/judging/llm_judges_meta.json (model ids and resolved modelVersion, prompt SHA-256, timestamps, per-file counts).
Blindness: a judge sees only the CSV columns a human rater sees (no system names, no other judge's labels, no ranks, no ids),
rows stay in CSV order. Temperature 0, JSON output. A row whose reply fails parsing/validation is retried (up to 2 more
times); if it still fails its cell stays EMPTY (never a default) and the row id is listed in the log and in the meta file.
Only the empty label columns are filled; the CSV schema is unchanged.
`cd backend && .venv/bin/python ../eval/llm_judge.py [--dry-run] [--only <file.csv>] [--resume]`"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time

from evalcommon import JUDGING

from app import gemini

JUDGES = {1: "gemini-pro-latest", 2: "gemma-4-31b-it"}
META = JUDGING / "llm_judges_meta.json"
RETRIES = 2          # extra attempts per row after the first
MAX_OUT = 16384
YN = ("yes", "no", "unsure")

POOL_PROMPT = """You are an expert judge of relevance for an academic article search engine over Kazakh journals.
For each item you get a search query and one paper (English title and a short abstract). Judge the paper against the query.
Queries and texts may be in Kazakh, Russian or English; judge across languages.
Grade `relevance`:
0 = not about the query topic.
1 = partly or tangentially relevant.
2 = clearly about the query topic.
Judge only the topic match between query and paper."""

PAIR_PROMPT = """You are an expert in bibliographic author-name disambiguation for Kazakh and Russian academic journals.
Each item shows two author-name strings (name_a, name_b), each with up to two papers it appears on (title, year, journal, coauthors).
Decide `same_person`: are name_a and name_b the same real person?
Cyrillic and Latin spellings, transliteration variants (e.g. Sergey/Sergiy, Raissa/Raisa) and initials can denote one person.
Use names, titles, years, journals and coauthors as evidence. Answer "yes", "no" or "unsure" (use "unsure" only if the evidence is genuinely insufficient)."""

AUTHOR_POOL_PROMPT = """You are an expert in bibliographic author-name disambiguation for Kazakh and Russian academic journals.
Each item has a person's name (`name`, the person searched for) and one paper: the author string as printed on that paper, its title, year, journal and coauthors.
Decide `same_person`: is the author printed on this paper (author_string_on_paper) the person named in `name`?
Cyrillic and Latin spellings, transliteration variants and initials can denote one person; two different people can also share a family name.
Answer "yes", "no" or "unsure" (use "unsure" only if the evidence is genuinely insufficient)."""

RAG_PROMPT = """You are an expert evaluator of retrieval-augmented answers over a corpus of academic paper metadata (titles and abstracts).
Each item has a question, the system's answer and the cited papers (numbered [n], with year and the start of the abstract).
The answer cites papers with [n] markers. Questions and texts may be in Kazakh, Russian or English.
Give three judgements:
- `faithfulness` (integer 1-5): 1 = most claims are unsupported by or contradict the cited papers, 5 = every claim in the answer is supported by the cited papers (an answer that makes no unsupported claim is faithful).
- `usefulness` (integer 1-5): 1 = not helpful to the person asking, 5 = answers the question clearly and with specifics.
- `cited_relevant`: the list of citation numbers n (as printed in the cited papers list) that are relevant to the question; an empty list if none."""

CYR_PROMPT = """You help to write test queries for a search engine over Kazakh academic journals.
Each item has a person's name in Latin script (family name first, then given name). Write how a Kazakh user would type this name in Kazakh Cyrillic
(use the usual Kazakh Cyrillic spelling of the name, including Kazakh letters such as ә, ғ, қ, ң, ө, ұ, ү, і, һ where natural), keeping the same order: family name first, then given name.
Give only the name, no explanation."""

SCHEMA_NOTE = """Reply with ONLY a JSON array (no prose, no code fence), one object per item, in the same order, each with the key "item" (the item number) and the keys: {keys}."""


def _ok_choice(allowed):
    return lambda v: str(v).strip().lower() if str(v).strip().lower() in allowed else None


def _ok_int(lo, hi):
    return lambda v: str(int(v)) if not isinstance(v, bool) and str(v).strip().lstrip("-").isdigit() and lo <= int(v) <= hi else None


def _ok_cyr(v):
    s = " ".join(str(v).split())
    return s if re.search(r"[Ѐ-ӿ]", s) and not re.search(r"[A-Za-z]", s) else None


def cited_numbers(cited_papers: str) -> set:
    return {int(x) for x in re.findall(r"(?m)^\[(\d+)\]", cited_papers or "")}


def _cited_validator(row):
    nums = cited_numbers(row.get("cited_papers"))

    def check(v):
        items = v if isinstance(v, list) else re.findall(r"\d+", str(v))
        try:
            got = sorted({int(x) for x in items})
        except (TypeError, ValueError):
            return None
        got = [g for g in got if g != 0]
        if not set(got) <= nums:
            return None
        return ",".join(map(str, got)) if got else "0"
    return check


# task: file, rater slot, key columns (for logs only; never shown), shown columns, label columns -> (json key, validator factory)
TASKS = {}


def _add(file, slot, prompt, ids, shown, labels, needs=lambda row, col: True):
    TASKS[file] = {"file": file, "slot": slot, "prompt": prompt, "ids": ids, "shown": shown, "labels": labels, "needs": needs}


POOL_SHOWN = ["query", "title_en", "abstract_en_short"]
PAIR_SHOWN = ["name_a", "name_b", "a_title1", "a_year1", "a_journal1", "a_coauthors1", "a_title2", "a_year2", "a_journal2", "a_coauthors2",
              "b_title1", "b_year1", "b_journal1", "b_coauthors1", "b_title2", "b_year2", "b_journal2", "b_coauthors2"]
AP_SHOWN = ["name", "author_string_on_paper", "title", "year", "journal", "coauthors"]
RAG_SHOWN = ["question", "answer", "cited_papers"]
for _f, _s in (("pool_rater1.csv", 1), ("pool_rater2.csv", 2)):
    _add(_f, _s, POOL_PROMPT, ["query_id", "article_id"], POOL_SHOWN, {"relevance": ("relevance", lambda r: _ok_choice({"0", "1", "2"}))})
for _f, _s in (("authors_rater_A.csv", 1), ("authors_rater_B.csv", 2)):
    _add(_f, _s, PAIR_PROMPT, ["pair_id"], PAIR_SHOWN, {"same_person": ("same_person", lambda r: _ok_choice(YN))})
for _f, _s in (("author_pool_rater1.csv", 1), ("author_pool_rater2.csv", 2)):
    _add(_f, _s, AUTHOR_POOL_PROMPT, ["query_id", "article_id"], AP_SHOWN, {"same_person": ("same_person", lambda r: _ok_choice(YN))})
for _f, _s in (("rag_rater1.csv", 1), ("rag_rater2.csv", 2)):
    _add(_f, _s, RAG_PROMPT, ["question_id"], RAG_SHOWN,
         {"faithfulness_1to5": ("faithfulness", lambda r: _ok_int(1, 5)), "usefulness_1to5": ("usefulness", lambda r: _ok_int(1, 5)),
          "cited_relevant": ("cited_relevant", _cited_validator)},
         needs=lambda row, col: col != "cited_relevant" or bool(cited_numbers(row.get("cited_papers"))))
_add("author_queries_cyrillic_TODO.csv", 1, CYR_PROMPT, ["query_id"], ["latin_name"],
     {"cyrillic_as_typed_by_team": ("cyrillic", lambda r: _ok_cyr)})
BATCH = {"pool": 10, "pair": 8, "author_pool": 12, "rag": 3, "cyr": 10}


BATCH_OVERRIDE = {"n": None}  # --batch N (used when a judge model stalls on large batches)


def batch_size(file):
    if BATCH_OVERRIDE["n"]:
        return BATCH_OVERRIDE["n"]
    return BATCH["pool" if file.startswith("pool") else "pair" if file.startswith("authors_rater") else "author_pool" if file.startswith("author_pool")
                 else "rag" if file.startswith("rag") else "cyr"]


# ---------- prompts / parsing ----------

def build_prompt(task, rows) -> str:
    """Instruction + numbered items showing only the `shown` columns. No ids, no system names, no other judge's labels."""
    keys = ", ".join(f'"{k}"' for k, _ in task["labels"].values())
    parts = [task["prompt"], SCHEMA_NOTE.format(keys=keys)]
    for i, row in enumerate(rows):
        parts.append(f"### Item {i}\n" + "\n".join(f"{c}: {row.get(c, '')}" for c in task["shown"]))
    return "\n\n".join(parts)


def prompt_sha(task) -> str:
    """SHA-256 of the fixed instruction text (template, without item data)."""
    keys = ", ".join(f'"{k}"' for k, _ in task["labels"].values())
    return hashlib.sha256((task["prompt"] + "\n\n" + SCHEMA_NOTE.format(keys=keys)).encode("utf-8")).hexdigest()


def parse_reply(text: str, n: int):
    """{item_index: dict} from a reply that should be a JSON array. Tolerates a code fence / surrounding prose; {} if unparsable."""
    a, b = text.find("["), text.rfind("]")
    if a < 0 or b <= a:
        return {}
    try:
        arr = json.loads(text[a:b + 1])
    except ValueError:
        return {}
    out = {}
    for o in arr if isinstance(arr, list) else []:
        if isinstance(o, dict) and isinstance(o.get("item"), int) and not isinstance(o["item"], bool) and 0 <= o["item"] < n:
            out.setdefault(o["item"], o)
    return out


def validate(task, row, obj):
    """{csv column: value} for the label columns this row needs, or None if any is missing/invalid (no partial fill)."""
    got = {}
    for col, (key, factory) in task["labels"].items():
        if not task["needs"](row, col):
            continue
        if key not in obj:
            return None
        v = factory(row)(obj[key])
        if v is None:
            return None
        got[col] = v
    return got


# ---------- transport ----------

class Judge:
    def __init__(self, model, transport=None, sleep=time.sleep, pause=0.5):
        self.model, self.transport, self.sleep, self.pause = model, transport, sleep, pause
        self.calls, self.versions = 0, set()

    def ask(self, prompt: str) -> str:
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": MAX_OUT}}
        if self.model.startswith("gemini"):
            body["generationConfig"]["responseMimeType"] = "application/json"
        key = os.environ.get("GEMINI_API_KEY", "")
        client = gemini._client(timeout=150.0, transport=self.transport)
        self.sleep(self.pause)
        r = gemini._post(client, f"{gemini.BASE}/models/{self.model}:generateContent", body, sleep=self.sleep, timeout=150.0)
        self.calls += 1
        if r.status_code != 200:
            raise gemini.GeminiError(gemini._redact(f"HTTP {r.status_code}: {r.text[:200]}", key))
        d = r.json()
        if d.get("modelVersion"):
            self.versions.add(d["modelVersion"])
        cand = (d.get("candidates") or [{}])[0]
        return "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts") or [] if not p.get("thought")).strip()


# ---------- filling ----------

def row_done(task, row) -> bool:
    return all((row.get(c) or "").strip() for c in task["labels"] if task["needs"](row, c))


def judge_rows(task, rows, idxs, judge, log=print, save=lambda: None):
    """Fill rows[i] for i in idxs in batches; failed rows keep empty cells. Returns the list of failed indexes."""
    failed = []
    size = batch_size(task["file"])
    for s in range(0, len(idxs), size):
        pending = idxs[s:s + size]
        for attempt in range(RETRIES + 1):
            if not pending:
                break
            try:
                parsed = parse_reply(judge.ask(build_prompt(task, [rows[i] for i in pending])), len(pending))
            except gemini.GeminiError as e:
                log(f"  {task['file']}: call failed ({e}); attempt {attempt + 1}")
                parsed = {}
            still = []
            for k, i in enumerate(pending):
                got = validate(task, rows[i], parsed[k]) if k in parsed else None
                if got is None:
                    still.append(i)
                else:
                    rows[i].update(got)
            pending = still
        failed += pending
        save()  # progress survives a dropped connection
    return failed


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write_csv(path, fields, rows):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def run_task(task, judge, resume, log=print, path=None):
    path = path or JUDGING / task["file"]
    fields, rows = read_csv(path)
    idxs = [i for i, r in enumerate(rows) if not (resume and row_done(task, r))]
    failed = judge_rows(task, rows, idxs, judge, log, lambda: write_csv(path, fields, rows))
    write_csv(path, fields, rows)
    ids = [":".join(rows[i][c] for c in task["ids"]) for i in failed]
    filled = sum(row_done(task, r) for r in rows)
    log(f"{task['file']}: rows={len(rows)} filled={filled} failed={len(ids)}" + (f" failed_rows={ids}" if ids else ""))
    return {"rows": len(rows), "filled": filled, "failed": len(ids), "failed_rows": ids}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def main(argv=None, transport=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--batch", type=int, help="override the rows-per-call batch size")
    ap.add_argument("--pause", type=float, default=0.5)
    a = ap.parse_args(argv)
    BATCH_OVERRIDE["n"] = a.batch
    names = [a.only] if a.only else list(TASKS)
    if any(n not in TASKS for n in names):
        sys.exit(f"unknown file; choose from {sorted(TASKS)}")
    if a.dry_run:
        for n in names:
            t = TASKS[n]
            _, rows = read_csv(JUDGING / n)
            print(f"===== {n} (rater {t['slot']}: {JUDGES[t['slot']]}, batch {batch_size(n)}, prompt sha256 {prompt_sha(t)[:12]})")
            print(build_prompt(t, rows[:min(2, len(rows))]), "\n")
        return
    gemini.load_env()
    started = now()
    judges = {s: Judge(m, transport, pause=a.pause) for s, m in JUDGES.items()}
    done = {}
    t0 = time.time()
    for n in names:
        t = TASKS[n]
        done[n] = run_task(t, judges[t["slot"]], a.resume)
    ended = now()
    meta = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}  # re-read: parallel runs on other files merge here
    files = {**meta.get("files", {}), **done}
    prev = meta.get("judges", {})
    meta = {"source": "ai_draft", "label_source": "ai_draft_llm",
            "note": "human raters replaced by two LLM judges at the user's decision (2026-11-14); every label is ai_draft",
            "judges": {f"rater{s}": {"model": JUDGES[s], "resolved_versions": sorted(set(prev.get(f"rater{s}", {}).get("resolved_versions", [])) | judges[s].versions)}
                       for s in JUDGES},
            "rag_answers_generated_by": "gemini-3.8-flash (neither judge rated its own output)",
            "prompt_sha256": {**meta.get("prompt_sha256", {}), **{n: prompt_sha(TASKS[n]) for n in names}},
            "cyrillic_queries_source": "ai_draft",
            "cyrillic_queries_note": "AI substitute (gemini-pro-latest) for the queries the team was to type",
            "started_at": meta.get("started_at", started), "ended_at": ended,
            "runs": meta.get("runs", []) + [{"started_at": started, "ended_at": ended, "args": argv if argv is not None else sys.argv[1:],
                                             "api_calls": {JUDGES[s]: judges[s].calls for s in JUDGES}}],
            "files": files}
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"api_calls={ {JUDGES[s]: judges[s].calls for s in JUDGES} } elapsed={time.time() - t0:.0f}s -> {META}")


if __name__ == "__main__":
    main()
