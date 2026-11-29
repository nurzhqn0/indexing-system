"""AST -> (SQL fragment, params). User input only ever appears in params.

Every tsquery string is built here from `normalize()`d tokens (letters/digits only),
quoted and joined with `<->`; the string itself is passed as a bound parameter.
Field names and SQL operators come from fixed whitelists.
"""
import re
from dataclasses import dataclass

from app.query.ast import And, Field, Not, Or, Term, Year
from app.query.errors import QuerySyntaxError
from app.normalize import normalize
from app.query.parser import LANGUAGES, clean_doi

# field -> (article_texts fields, search article_keywords?)
FIELDS = {
    "TITLE": (("title",), False),
    "ABS": (("abstract",), False),
    "KEY": ((), True),
    "TITLE-ABS-KEY": (("title", "abstract"), True),
    "TITLE-ABS": (("title", "abstract"), False),
}
_YEAR_OPS = {"=": "=", ">": ">", "<": "<", ">=": ">=", "<=": "<="}
_TOKEN_RE = re.compile(r"^\w+$")


@dataclass
class Compiled:
    where: str
    params: list
    score: str          # SQL expression
    score_params: list


def _tsquery(t: Term) -> str:
    toks = t.norm.split()
    if not toks or not all(_TOKEN_RE.match(x) for x in toks):
        raise QuerySyntaxError("term has no letters or digits", t.pos)
    parts = [f"'{x}'" for x in toks]
    if t.kind == "prefix":
        parts[-1] += ":*"
    return " <-> ".join(parts)


def _text_in(fields) -> str:
    return "t.field IN (" + ", ".join(f"'{f}'" for f in fields) + ")"   # whitelist constants


def _load_authors():
    from app import authors   # S2; imported lazily so the parser works without it
    return authors


def author_keys(raw: str) -> list[str]:
    """Match keys for a typed name, covering both name orders."""
    authors = _load_authors()
    if hasattr(authors, "query_keys"):
        keys = authors.query_keys(raw)
    else:   # shim until S2's query_keys is available
        keys = [authors.match_key(raw), authors.match_key(" ".join(reversed(raw.replace(",", " ").split())))]
    return list(dict.fromkeys(k for k in keys if k))


# Per-source names in en/ru/kk, so that SRCTITLE(gumilyov) or SRCTITLE(евразийского) find the
# source even when the registry title is in another language. Matched after normalize().
SOURCE_ALIASES = {
    "aitu": "aitu Scientific Journal of Astana IT University Научный журнал Astana IT University "
            "Astana IT Университеті ғылыми журналы",
    "enu": "enu Bulletin of L.N. Gumilyov Eurasian National University Mathematics Computer Science "
           "Mechanics Series Вестник Евразийского национального университета имени Л.Н. Гумилева "
           "Серия математика информатика механика Л.Н.Гумилев атындағы Еуразия ұлттық университетінің "
           "хабаршысы Математика компьютерлік ғылымдар механика сериясы",
}
_ALIAS_TOKENS = {k: normalize(v).split() for k, v in SOURCE_ALIASES.items()}


def _alias_sources(t: Term) -> list[str]:
    q = t.norm.split()
    out = []
    for key, toks in _ALIAS_TOKENS.items():
        for i in range(len(toks) - len(q) + 1):
            win = toks[i:i + len(q)]
            if win[:-1] == q[:-1] and (win[-1].startswith(q[-1]) if t.kind == "prefix" else win[-1] == q[-1]):
                out.append(key)
                break
    return out


class _Compiler:
    def __init__(self):
        self.score_parts: list[tuple[tuple, str]] = []

    def node(self, n, field: str | None, neg: bool):
        if isinstance(n, Or):
            return self.join(" OR ", n.items, field, neg, merge=field in FIELDS)
        if isinstance(n, And):
            return self.join(" AND ", n.items, field, neg)
        if isinstance(n, Not):
            sql, p = self.node(n.item, field, not neg)
            return f"NOT ({sql})", p
        if isinstance(n, Field):
            return self.node(n.expr, n.name, neg)
        if isinstance(n, Year):
            return f"a.year {_YEAR_OPS[n.op]} %s", [n.year]
        if isinstance(n, Term):
            return self.leaf(n, field, neg)
        raise QuerySyntaxError("unsupported expression", 0)

    def join(self, op, items, field, neg, merge=False):
        sqls, params = [], []
        if merge:   # OR of plain terms in one text field: one tsquery, one scan
            terms = [i for i in items if isinstance(i, Term)]
            items = [i for i in items if not isinstance(i, Term)]
            if terms:
                s, p = self.text_group(terms, field, neg)
                sqls.append(s)
                params += p
        for it in items:
            s, p = self.node(it, field, neg)
            sqls.append(s)
            params += p
        return ("(" + op.join(sqls) + ")") if len(sqls) > 1 else sqls[0], params

    def leaf(self, t: Term, field: str, neg: bool):
        if field in FIELDS:
            return self.text_group([t], field, neg)
        if field == "AUTH":
            return self.auth(t)
        if field == "SRCTITLE":
            return self.srctitle(t)
        if field == "DOI":
            return "lower(a.doi) = lower(%s)", [clean_doi(t.raw)]
        if field == "LANGUAGE":
            return ("EXISTS (SELECT 1 FROM article_texts t WHERE t.article_id = a.article_id AND t.lang = %s)",
                    [LANGUAGES[t.norm]])
        raise QuerySyntaxError(f"unsupported field {field}", t.pos)

    def text_group(self, terms, field, neg):
        terms = list({(t.kind, t.norm): t for t in terms}.values())   # dedupe
        tsq = " | ".join(_tsquery(t) for t in terms)
        exact = [t.norm for t in terms if t.kind != "prefix"]
        fields, kw = FIELDS[field]
        sqls, params = [], []
        if fields:
            sqls.append("EXISTS (SELECT 1 FROM article_texts t WHERE t.article_id = a.article_id AND "
                        + _text_in(fields) + " AND t.tsv @@ to_tsquery('simple', %s))")
            params.append(tsq)
            if not neg:
                self.score_parts.append((fields, tsq))
        if kw:
            sqls.append("EXISTS (SELECT 1 FROM article_keywords k WHERE k.article_id = a.article_id AND "
                        "(k.tsv @@ to_tsquery('simple', %s) OR k.keyword_norm = ANY(%s)))")
            params += [tsq, exact]
        return ("(" + " OR ".join(sqls) + ")" if len(sqls) > 1 else sqls[0]), params

    def srctitle(self, t):
        sql = ("(EXISTS (SELECT 1 FROM journal_titles jt WHERE jt.journal_id = a.journal_id AND "
               "to_tsvector('simple', jt.title_normalized) @@ to_tsquery('simple', %s)) "
               "OR a.source_key = ANY(%s))")
        return sql, [_tsquery(t), _alias_sources(t)]

    def auth(self, t):
        keys = author_keys(t.raw)
        if not keys:
            raise QuerySyntaxError("cannot read author name", t.pos)
        exact, fam = [], []
        for k in keys:
            family, _, initial = k.partition("|")
            if initial:
                exact.append(k)
            else:
                fam.append(family)
        sql = ("EXISTS (SELECT 1 FROM article_authors aa JOIN author_variants av ON av.variant_id = aa.variant_id "
               "WHERE aa.article_id = a.article_id AND (av.match_key = ANY(%s) OR av.match_key = ANY(%s) "
               "OR split_part(av.match_key, '|', 1) = ANY(%s)))")
        return sql, [exact, fam, fam]


def compile_query(tree) -> Compiled:
    c = _Compiler()
    where, params = c.node(tree, "TITLE-ABS-KEY", False)
    parts, sparams = [], []
    for fields, tsq in c.score_parts:
        parts.append("COALESCE((SELECT sum(ts_rank(t.tsv, to_tsquery('simple', %s))) FROM article_texts t "
                     "WHERE t.article_id = a.article_id AND " + _text_in(fields) + "), 0)")
        sparams.append(tsq)
    return Compiled(where, params, " + ".join(parts) or "0", sparams)


def build_sql(c: Compiled, sort: str) -> tuple[str, list]:
    """All matching active articles, ordered; paging and facets are done by the caller."""
    if sort == "date":   # no ts_rank needed
        order, score, sparams = "a.year DESC NULLS LAST, a.pub_date DESC NULLS LAST, a.article_id", "0", []
    else:
        order, score, sparams = "score DESC, a.year DESC NULLS LAST, a.article_id", c.score, c.score_params
    sql = (f"SELECT a.article_id, a.year, a.source_key, a.journal_id, a.primary_lang, ({score}) AS score "
           f"FROM articles a WHERE a.status = 'active' AND ({c.where}) ORDER BY {order}")
    return sql, sparams + c.params
