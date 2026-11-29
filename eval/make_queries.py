"""Build the pilot query set: generated exact/partial/typo/transliteration queries (fixed seed)
plus the hand-drafted cross-language and topic queries. Written before any evaluation run."""
import hashlib
import json
import random
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.normalize import detect_lang, normalize  # noqa: E402

SEED = 7
DSN = "postgresql://registry:registry@localhost:5433/registry"
HERE = Path(__file__).parent

TRANSLIT = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                    ["a","b","v","g","d","e","yo","zh","z","i","y","k","l","m","n","o","p","r","s","t","u","f","kh","ts","ch","sh","shch","","y","","e","yu","ya"]))
TRANSLIT.update({"ә": "a", "ғ": "g", "қ": "q", "ң": "n", "ө": "o", "ұ": "u", "ү": "u", "һ": "h", "і": "i"})


def translit(s):
    return "".join(TRANSLIT.get(c, c) for c in s.lower())


def typo(s, rng):
    s = list(s)
    for _ in range(rng.choice([1, 2])):
        i = rng.randrange(1, len(s) - 1)
        op = rng.choice(["del", "swap", "sub"])
        if op == "del":
            del s[i]
        elif op == "swap":
            s[i], s[i + 1] = s[i + 1], s[i]
        else:
            s[i] = rng.choice("abcdefghijklmnopqrstuvwxyz" if s[i].isascii() else "аеиорстн")
    return "".join(s)


def main():
    rng = random.Random(SEED)
    conn = psycopg.connect(DSN)
    rows = conn.execute("SELECT journal_id, title, title_normalized FROM journal_titles WHERE alias_type='official' ORDER BY journal_id").fetchall()
    by_norm = {}
    for jid, _, n in conn.execute("SELECT journal_id, title, title_normalized FROM journal_titles").fetchall():
        by_norm.setdefault(n, set()).add(jid)
    # skip very long titles (boilerplate bleed) and generic one-word titles
    pool = [(j, t) for j, t, n in rows if 12 <= len(t) <= 90 and len(n.split()) >= 2]
    rng.shuffle(pool)
    out, used = [], set()

    def take(n):
        picked = [p for p in pool if p[0] not in used][:n]
        used.update(j for j, _ in picked)
        return picked

    for j, t in take(20):
        out.append({"type": "exact", "q": t, "targets": sorted(by_norm[normalize(t)])})
    for j, t in take(20):
        w = t.split()
        q = " ".join(w[:max(2, len(w) // 2)] if rng.random() < .5 else w[len(w) // 2:])
        out.append({"type": "partial", "q": q, "targets": [j]})
    for j, t in take(25):
        out.append({"type": "typo", "q": typo(t, rng), "targets": [j]})
    cyr = [(j, t) for j, t in pool if j not in used and detect_lang(t) in ("ru", "kk")]
    for j, t in cyr[:10]:
        used.add(j)
        out.append({"type": "transliteration", "q": translit(t), "targets": [j]})
    hw = json.loads((HERE / "queries_handwritten.json").read_text())
    for it in hw["cross_language"]:
        out.append({"type": "cross_language", **it})
    for it in hw["topic"]:
        out.append({"type": "topic", **it})
    for i, o in enumerate(out):
        o["id"], o["lang"] = i, detect_lang(o["q"])
    path = HERE / "queries_pilot.jsonl"
    path.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n")
    print(len(out), "queries", {t: sum(o["type"] == t for o in out) for t in {o["type"] for o in out}})
    print("sha256", hashlib.sha256(path.read_bytes()).hexdigest()[:16])


if __name__ == "__main__":
    main()
