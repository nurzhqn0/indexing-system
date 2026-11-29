import sys
import types

import pytest

from app.query import QuerySyntaxError, build_sql, compile_query, parse


@pytest.fixture(autouse=True)
def fake_authors(monkeypatch):
    """Pure tests do not depend on app.authors."""
    fake = types.SimpleNamespace(match_key=lambda n: "".join(c for c in n.lower() if c.isalnum()) + "|")
    monkeypatch.setitem(sys.modules, "app.authors", fake)
    import app
    monkeypatch.setattr(app, "authors", fake, raising=False)


CASES = [
    ("TITLE('); DROP TABLE articles;--)", "DROP TABLE"),
    ("TITLE(a) OR 1=1", "1=1"),
    ('TITLE(" OR "")', None),
    ("KEY(x:*|y)", "x:*|y"),
    ("TITLE(a & b)", None),
    ("TITLE(!a)", None),
    ("TITLE(“smart quotes” ‘x’)", "smart"),
    ("TITLE(‘’)", None),
    ("TITLE(" + "a" * 10000 + ")", None),
    ("DOI(10.1/x'; DROP TABLE a;--)", "DROP"),
    ("AUTH(\"x'); DELETE FROM articles;--\")", "DELETE"),
    ("SRCTITLE(a%_\\)", "a%_"),
    ("TITLE(a) AND NOT ((", None),
]


@pytest.mark.parametrize("q,needle", CASES)
def test_input_only_in_params(q, needle):
    try:
        c = compile_query(parse(q))
    except QuerySyntaxError:
        return
    for sort in ("relevance", "date"):
        sql, params = build_sql(c, sort)
        assert q not in sql
        if needle:
            assert needle not in sql
        assert sql.count("%s") == len(params)
        for p in params:
            assert isinstance(p, (str, int, list))


def test_distinctive_word_not_in_sql_but_in_params():
    c = compile_query(parse("TITLE(zzqxword) AND KEY(yyqxkey) AND SRCTITLE(wwqxsrc) AND DOI(10.9/qq)"))
    sql, params = build_sql(c, "relevance")
    for w in ("zzqxword", "yyqxkey", "wwqxsrc", "10.9/qq"):
        assert w not in sql
        assert any(w in str(p) for p in params)


def test_tsquery_shapes():
    c = compile_query(parse('TITLE("neural network" AND Fourier*)'))
    assert "'neural' <-> 'network'" in c.params
    assert "'fourier':*" in c.params


def _shape(q):
    c = compile_query(parse(q))
    return build_sql(c, "relevance")


def test_sql_structure_independent_of_terms():
    tpl = ('(TITLE-ABS-KEY(%s AND "%s" OR %s*) OR ABS(%s)) AND NOT KEY(%s) AND AUTH(%s) '
           'AND SRCTITLE(%s) AND DOI(%s) AND LANGUAGE(english) AND PUBYEAR > 2020')
    a = tpl % ("alpha", "beta gamma", "delta", "eps", "zeta", "eta theta", "iota", "10.1/aa")
    b = tpl % ("t1", "t2 t3", "tok4", "t5", "t6", "t7 t8", "t9", "10.1/bb")
    sa, pa = _shape(a)
    sb, pb = _shape(b)
    assert sa == sb and pa != pb
    assert "alpha" not in sa and "t1" not in sa


def test_or_terms_merge_into_one_tsquery():
    c = compile_query(parse("TITLE(aaa OR bbb OR aaa OR ccc*)"))
    assert c.params == ["'aaa' | 'bbb' | 'ccc':*"]
