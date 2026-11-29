"""Recursive-descent parser for the Scopus-style query language.

Grammar (keywords case-insensitive):
    or_expr  := and_expr ( OR and_expr )*
    and_expr := term ( (AND | AND NOT | <implicit AND>) term )*
    term     := FIELD "(" or_expr ")" | "(" or_expr ")" | PUBYEAR op YEAR | word | "phrase"

Decisions (documented deviations from Scopus):
- OR binds looser than AND (Scopus evaluates AND/OR with different rules).
  `a OR b AND c` is `a OR (b AND c)`; `AND NOT` binds like AND.
- Adjacent terms without an operator are joined by an implicit AND.
- Words outside a field are searched as TITLE-ABS-KEY.
- A wildcard `*` is allowed only at the end of a word, after at least 3 characters, max 5 per query.
- Inside AUTH(), an implicit-AND run of words is one name: AUTH(Satybaldina D) is the name
  "Satybaldina D", not two terms. Explicit AND / OR separate names.
- A word followed by "(" is a field only if it is in the whitelist; otherwise it is an ordinary
  term followed by an implicit AND and a group.
- Limits: 1000 characters, 50 terms, nesting depth 10.
"""
import re

from app.normalize import normalize
from app.query.ast import And, Field, Not, Or, Term, Year, leaves
from app.query.errors import QuerySyntaxError
from app.query.lexer import Token, tokenize

MAX_TERMS = 50
MAX_DEPTH = 10

FIELD_ALIASES = {
    "TITLE": "TITLE", "ABS": "ABS", "KEY": "KEY",
    "TITLE-ABS-KEY": "TITLE-ABS-KEY", "TITLE-ABS": "TITLE-ABS",
    "AUTH": "AUTH", "AUTHOR-NAME": "AUTH",
    "SRCTITLE": "SRCTITLE", "DOI": "DOI", "LANGUAGE": "LANGUAGE",
}
LANGUAGES = {"english": "en", "russian": "ru", "kazakh": "kk", "en": "en", "ru": "ru", "kk": "kk"}
_DOI_RE = re.compile(r"^[A-Za-z0-9._;()/:\-]+$")
_DOI_PREFIX = re.compile(r"^\s*(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.I)
MAX_WILDCARDS = 5


def clean_doi(raw: str) -> str:
    return _DOI_PREFIX.sub("", raw).strip()
_KEYWORDS = {"AND", "OR", "NOT"}


class _Parser:
    def __init__(self, tokens: list[Token]):
        self.toks, self.i, self.depth, self.nterms, self.nwild, self.auth = tokens, 0, 0, 0, 0, False

    @property
    def tok(self) -> Token:
        return self.toks[self.i]

    def peek(self, k=1) -> Token:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def advance(self) -> Token:
        t = self.tok
        self.i += 1
        return t

    def is_kw(self, t: Token, kw: str) -> bool:
        return t.kind == "WORD" and t.value.upper() == kw

    def or_expr(self, in_field: bool):
        items = [self.and_expr(in_field)]
        while self.is_kw(self.tok, "OR"):
            self.advance()
            items.append(self.and_expr(in_field))
        return items[0] if len(items) == 1 else Or(tuple(items))

    def starts_term(self, in_field: bool) -> bool:
        t = self.tok
        if t.kind in ("STRING", "LPAREN"):
            return True
        return t.kind == "WORD" and t.value.upper() not in _KEYWORDS

    def and_expr(self, in_field: bool):
        items = [self.term(in_field)]
        while True:
            if self.is_kw(self.tok, "AND"):
                self.advance()
                if self.is_kw(self.tok, "NOT"):
                    self.advance()
                    items.append(Not(self.term(in_field)))
                else:
                    items.append(self.term(in_field))
            elif self.starts_term(in_field):
                nxt = self.term(in_field)
                last = items[-1]
                if (self.auth and isinstance(last, Term) and isinstance(nxt, Term)
                        and "prefix" not in (last.kind, nxt.kind)):
                    items[-1] = Term(last.raw + " " + nxt.raw, last.norm + " " + nxt.norm, "phrase", last.pos)
                else:
                    items.append(nxt)
            else:
                break
        return items[0] if len(items) == 1 else And(tuple(items))

    def group(self, in_field: bool):
        open_tok = self.advance()
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise QuerySyntaxError(f"nesting deeper than {MAX_DEPTH}", open_tok.pos)
        node = self.or_expr(in_field)
        if self.tok.kind != "RPAREN":
            raise QuerySyntaxError("expected ')'", self.tok.pos)
        self.advance()
        self.depth -= 1
        return node

    def term(self, in_field: bool):
        t = self.tok
        if t.kind == "LPAREN":
            return self.group(in_field)
        if t.kind == "STRING":
            self.advance()
            return self.bare(self.leaf(t.value, "phrase", t.pos), in_field)
        if t.kind != "WORD":
            raise QuerySyntaxError(
                "unexpected end of query" if t.kind == "EOF" else f"unexpected '{t.value}'", t.pos)
        up = t.value.upper()
        if up in _KEYWORDS:
            raise QuerySyntaxError(f"unexpected {up}", t.pos)
        if up in FIELD_ALIASES or up == "PUBYEAR":
            if in_field:
                raise QuerySyntaxError("fields cannot be nested", t.pos)
            if up == "PUBYEAR":
                return self.year()
            return self.field(FIELD_ALIASES[up])
        self.advance()
        return self.bare(self.word(t), in_field)

    @staticmethod
    def bare(term, in_field: bool):
        return term if in_field else Field("TITLE-ABS-KEY", term, term.pos)

    def field(self, name: str):
        t = self.advance()
        if self.tok.kind != "LPAREN":
            raise QuerySyntaxError(f"expected '(' after {t.value.upper()}", self.tok.pos)
        self.auth = name == "AUTH"
        expr = self.group(True)
        self.auth = False
        validate_field(name, expr, t.pos)
        return Field(name, expr, t.pos)

    def year(self):
        t = self.advance()
        if self.tok.kind != "OP":
            raise QuerySyntaxError("expected comparison after PUBYEAR", self.tok.pos)
        op = self.advance().value
        y = self.tok
        if y.kind != "WORD" or not re.fullmatch(r"\d{4}", y.value):
            raise QuerySyntaxError("expected a 4-digit year", y.pos)
        self.advance()
        return Year(op, int(y.value), t.pos)

    def word(self, t: Token):
        v = t.value
        if v.endswith("*"):
            base = v[:-1]
            if "*" in base:
                raise QuerySyntaxError("'*' allowed only at the end of a word", t.pos)
            last = normalize(base).split()[-1:] or [""]
            if len(last[0]) < 3:
                raise QuerySyntaxError("wildcard needs at least 3 characters before '*'", t.pos)
            self.nwild += 1
            if self.nwild > MAX_WILDCARDS:
                raise QuerySyntaxError(f"more than {MAX_WILDCARDS} wildcards", t.pos)
            return self.leaf(base, "prefix", t.pos)
        if "*" in v:
            raise QuerySyntaxError("'*' allowed only at the end of a word", t.pos)
        return self.leaf(v, "word", t.pos)

    def leaf(self, raw: str, kind: str, pos: int):
        norm = normalize(raw)
        if not norm:
            raise QuerySyntaxError("term has no letters or digits", pos)
        self.nterms += 1
        if self.nterms > MAX_TERMS:
            raise QuerySyntaxError(f"more than {MAX_TERMS} terms", pos)
        return Term(raw, norm, kind, pos)


def validate_field(name: str, expr, pos: int) -> None:
    for t in leaves(expr):
        if name == "DOI":
            if t.kind == "prefix" or not _DOI_RE.match(clean_doi(t.raw)):
                raise QuerySyntaxError("invalid DOI", t.pos)
        elif name == "LANGUAGE":
            if t.kind != "word" or t.norm not in LANGUAGES:
                raise QuerySyntaxError("LANGUAGE expects english, russian, kazakh, en, ru or kk", t.pos)
        elif name == "AUTH":
            if t.kind == "prefix":
                raise QuerySyntaxError("wildcards are not supported in AUTH", t.pos)


def parse(query: str):
    toks = tokenize(query)
    if toks[0].kind == "EOF":
        raise QuerySyntaxError("empty query", 0)
    p = _Parser(toks)
    node = p.or_expr(False)
    if p.tok.kind != "EOF":
        raise QuerySyntaxError(
            "unbalanced ')'" if p.tok.kind == "RPAREN" else f"unexpected '{p.tok.value}'", p.tok.pos)
    return node
