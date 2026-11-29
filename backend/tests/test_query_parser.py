import pytest

from app.query import QuerySyntaxError, parse
from app.query.ast import And, Field, Not, Or, Term, Year


def term(f):  # inner Term of a Field
    return f.expr


def test_precedence_or_looser_than_and():
    t = parse("TITLE(a) OR TITLE(b) AND TITLE(c)")
    assert isinstance(t, Or) and isinstance(t.items[1], And)


def test_and_not():
    t = parse("TITLE(a) AND NOT TITLE(b)")
    assert isinstance(t, And) and isinstance(t.items[1], Not)


def test_case_insensitive_keywords_and_fields():
    t = parse("title(a) and not key(b) or abs(c)")
    assert isinstance(t, Or)


def test_nested_parentheses():
    t = parse("TITLE((a OR b) AND (c OR (d AND e)))")
    assert isinstance(t, Field) and isinstance(t.expr, And)


def test_phrase_and_prefix():
    t = parse('TITLE("neural network" AND Fourier*)')
    a, b = t.expr.items
    assert (a.kind, a.norm) == ("phrase", "neural network")
    assert (b.kind, b.norm) == ("prefix", "fourier")


@pytest.mark.parametrize("name,canon", [
    ("TITLE", "TITLE"), ("ABS", "ABS"), ("KEY", "KEY"), ("TITLE-ABS-KEY", "TITLE-ABS-KEY"),
    ("TITLE-ABS", "TITLE-ABS"), ("AUTH", "AUTH"), ("AUTHOR-NAME", "AUTH"), ("SRCTITLE", "SRCTITLE"),
    ("DOI", "DOI"), ("LANGUAGE", "LANGUAGE")])
def test_field_names(name, canon):
    arg = {"DOI": "10.1/x", "LANGUAGE": "english"}.get(name, "word")
    assert parse(f"{name}({arg})").name == canon


def test_bare_terms_are_title_abs_key():
    t = parse("neural network")
    assert isinstance(t, And) and all(f.name == "TITLE-ABS-KEY" for f in t.items)


@pytest.mark.parametrize("q,op,y", [("PUBYEAR > 2022", ">", 2022), ("PUBYEAR=2020", "=", 2020),
                                    ("PUBYEAR <= 2019", "<=", 2019), ("pubyear>=2000", ">=", 2000)])
def test_pubyear(q, op, y):
    t = parse(q)
    assert isinstance(t, Year) and (t.op, t.year) == (op, y)


def test_normalisation_in_term():
    assert parse("TITLE(Қазақстан)").expr.norm == "казакстан"


@pytest.mark.parametrize("q,pos", [
    ("TITLE((broken", 13),
    ("TITLE(a))", 8),
    ("TITLE(a) AND", 12),
    ("TITLE(", 6),
    ("TITLE a", 6),
    ('TITLE("open', 6),
    ("TITLE(ab*)", 6),
    ("TITLE(aaa* OR bbb* OR ccc* OR ddd* OR eee* OR fff*)", 46),
    ("TITLE(a*)", 6),
    ("TITLE(a*b)", 6),
    ("TITLE(a**)", 6),
    ("PUBYEAR > x", 10),
    ("PUBYEAR 2020", 8),
    ("TITLE(TITLE(a))", 6),
    ("AUTH(Omarov*)", 5),
    ("LANGUAGE(french)", 9),
    ("DOI(a b!)", 6),
    ("", 0),
    ("NOT TITLE(a)", 0),
    ("TITLE(a) OR", 11),
])
def test_errors_have_positions(q, pos):
    with pytest.raises(QuerySyntaxError) as e:
        parse(q)
    assert e.value.position == pos, (q, e.value.message)


def test_limits():
    with pytest.raises(QuerySyntaxError):
        parse("TITLE(" + "a " * 600 + ")")           # > 1000 chars
    with pytest.raises(QuerySyntaxError):
        parse("TITLE(" + " OR ".join(["w"] * 51) + ")")   # 51 terms
    parse("TITLE(" + " OR ".join(["w"] * 50) + ")")
    with pytest.raises(QuerySyntaxError):
        parse("TITLE(" + "(" * 10 + "a" + ")" * 10 + ")")   # depth 11
    parse("TITLE(" + "(" * 9 + "a" + ")" * 9 + ")")


def test_unknown_word_before_group_is_implicit_and():
    t = parse("neural (network OR nets)")
    assert isinstance(t, And) and isinstance(t.items[1], Or)
    assert [f.name for f in t.items[0:1]] == ["TITLE-ABS-KEY"]


def test_wildcard_limits_ok():
    parse("TITLE(aaa* OR bbb* OR ccc* OR ddd* OR eee*)")


@pytest.mark.parametrize("q,raws", [
    ("AUTH(Satybaldina D)", ["Satybaldina D"]),
    ("AUTH(Satybaldina, D.)", ["Satybaldina, D."]),
    ("AUTH(D. Satybaldina)", ["D. Satybaldina"]),
    ('AUTH("Satybaldina Dina")', ["Satybaldina Dina"]),
    ("AUTH(Satybaldina D AND Omarov B)", ["Satybaldina D", "Omarov B"]),
])
def test_auth_joins_implicit_and_runs(q, raws):
    t = parse(q).expr
    items = t.items if hasattr(t, "items") else (t,)
    assert [x.raw for x in items] == raws


def test_doi_prefix_and_parens():
    from app.query.parser import clean_doi
    assert clean_doi("https://doi.org/10.1/x") == "10.1/x"
    assert clean_doi("DOI: 10.1/x") == "10.1/x"
    parse('DOI("10.1002/(SICI)1097")')
    parse("DOI(https://doi.org/10.37943/ABC)")
