import pytest
from fastapi.testclient import TestClient

from app.authors import (analyze, clean_name, cluster, cluster_with_candidates, family_key, family_tokens,
                         fold, jaro, jaro_winkler, match_key, parse_name, query_keys, translit)


def test_homoglyph_and_cyrillic_same_key():
    assert match_key("Jurakhonov , О.А.") == match_key("Джурахонов О.А.") == "zhurahonov|o"
    assert clean_name("Jurakhonov , О.А.") == "Jurakhonov, O.A."


def test_cross_script_keys():
    assert match_key("Omarov, Batyrkhan") == match_key("Омаров Б.")
    assert match_key("Темиргазиева Ш.") == match_key("Temirgaziyeva, Sharipa")
    assert match_key("Kuzenbayev, Batyrkhan") == match_key("Кузенбаев Б.")


def test_gender_suffix_kept():
    assert match_key("Omarov, B.") != match_key("Omarova, B.")


def test_kazakh_letters():
    assert translit("Әбдіқұлов") == "abdikulov"
    assert translit("Жұмабеков Ғ.") == "zhumabekov g."


def test_family_key_without_initials():
    assert family_key("Омаров") == family_key("Omarov") == "omarov"
    assert match_key("Omarov") == "omarov|"


@pytest.mark.parametrize("name,expected", [
    ("Omarov, Batyrkhan", ("Omarov", "Batyrkhan", "B")),
    ("Omarov, Batyrkhan Seitovich", ("Omarov", "Batyrkhan Seitovich", "BS")),
    ("Omarov, B.", ("Omarov", "B.", "B")),
    ("Omarov, B.S.", ("Omarov", "B.S.", "BS")),
    ("Omarov, B. S.", ("Omarov", "B. S.", "BS")),
    ("B.S. Omarov", ("Omarov", "B.S.", "BS")),
    ("B. Omarov", ("Omarov", "B.", "B")),
    ("Omarov B.S.", ("Omarov", "B.S.", "BS")),
    ("Batyrkhan Omarov", ("Omarov", "Batyrkhan", "B")),
    ("Omarov Batyrkhan", ("Omarov", "Batyrkhan", "B")),
    ("Ayazbay, Abu-Alim", ("Ayazbay", "Abu-Alim", "AA")),
    ("Abu-Bakir Smith-Jones", ("Smith-Jones", "Abu-Bakir", "AB")),
    ("Омаров", ("Омаров", "", "")),
    ("Yu. A. Farkov", ("Farkov", "Yu. A.", "YA")),
])
def test_parse_forms(name, expected):
    assert parse_name(name) == expected


def test_jaro_winkler_known_values():
    assert jaro("MARTHA", "MARHTA") == pytest.approx(0.9444, abs=1e-4)
    assert jaro_winkler("MARTHA", "MARHTA") == pytest.approx(0.9611, abs=1e-4)
    assert jaro_winkler("DWAYNE", "DUANE") == pytest.approx(0.84, abs=1e-3)
    assert jaro_winkler("abc", "abc") == 1.0
    assert jaro_winkler("abc", "xyz") == 0.0


def V(i, raw):
    return {"variant_id": i, "raw_name": raw}


def test_cluster_does_not_chain_through_initials():
    variants = [V(1, "Omarov, B."), V(2, "Omarov, Batyrkhan"), V(3, "Omarov, Bolat"), V(4, "Омаров Б.")]
    aa = [(10, 1, 1), (11, 2, 1), (12, 3, 1), (13, 4, 1)]
    articles = {10: "aitu", 11: "aitu", 12: "enu", 13: "enu"}
    clusters, cands, stats = cluster_with_candidates(variants, aa, articles)
    groups = [sorted(c["members"]) for c in clusters]
    assert not any(2 in g and 3 in g for g in groups)      # Batyrkhan and Bolat stay apart
    assert [1, 4] in groups or any({1, 4} <= set(g) for g in groups)   # B. = Б. (Jaro-Winkler 1.0)


def test_source_alone_is_not_evidence():
    variants = [V(1, "Omarov, B."), V(2, "Omarov, Batyrkhan")]
    clusters, cands, _ = cluster_with_candidates(variants, [(10, 1, 1), (11, 2, 1)], {10: "aitu", 11: "aitu"})
    assert len(clusters) == 2 and cands == [(1, 2, "no_evidence")]


def test_full_given_names_veto_even_with_coauthor():
    variants = [V(1, "Biloshchytskyi, Andrii"), V(2, "Biloshchytskyi, Artem"), V(3, "Ivanov, I.")]
    aa = [(10, 1, 1), (10, 3, 2), (11, 2, 1), (11, 3, 2)]
    clusters = cluster(variants, aa, {10: "aitu", 11: "aitu"})
    assert len(clusters) == 3


def test_cluster_level_conflict():
    # B. merges with Batyrkhan via a coauthor; it must then not join Bolat through another coauthor
    variants = [V(1, "Omarov, Batyrkhan"), V(2, "Omarov, B."), V(3, "Omarov, Bolat"),
                V(4, "Ivanov, I."), V(5, "Petrov, P.")]
    aa = [(10, 1, 1), (10, 4, 2), (11, 2, 1), (11, 4, 2), (12, 2, 1), (12, 5, 2), (13, 3, 1), (13, 5, 2)]
    clusters = cluster(variants, aa, {10: "a", 11: "a", 12: "a", 13: "a"})
    groups = [sorted(c["members"]) for c in clusters]
    assert not any(1 in g and 3 in g for g in groups)


def test_digraph_initials_compatible():
    variants = [V(1, "Kassenov, K."), V(2, "Kassenov, Kh."), V(3, "Yuldashev, U."), V(4, "Yuldashev, Yu.")]
    aa = [(10, 1, 1), (10, 5, 2), (11, 2, 1), (11, 5, 2), (12, 3, 1), (12, 5, 2), (13, 4, 1), (13, 5, 2)]
    variants.append(V(5, "Ivanov, I."))
    groups = [sorted(c["members"]) for c in cluster(variants, aa, {i: "a" for i in range(10, 14)})]
    assert [1, 2] in groups and [3, 4] in groups


def test_same_article_never_merges():
    variants = [V(1, "Omarov, B."), V(2, "Omarov, B.")]
    clusters, cands, _ = cluster_with_candidates(variants, [(10, 1, 1), (10, 2, 2)], {10: "aitu"})
    assert len(clusters) == 2
    assert cands == [(1, 2, "same_article")]


def test_no_evidence_goes_to_candidates():
    variants = [V(1, "Omarov, B."), V(2, "Omarov, Bolat")]
    clusters, cands, _ = cluster_with_candidates(variants, [(10, 1, 1), (11, 2, 1)], {10: "aitu", 11: "enu"})
    assert len(clusters) == 2 and cands == [(1, 2, "no_evidence")]


def test_initials_conflict_not_merged():
    variants = [V(1, "Omarov, B.S."), V(2, "Omarov, B.K.")]
    clusters = cluster(variants, [(10, 1, 1), (11, 2, 1)], {10: "aitu", 11: "aitu"})
    assert len(clusters) == 2


def test_override_merge_and_split():
    variants = [V(1, "Omarov, B."), V(2, "Omarov, Batyr"), V(3, "Omarov, B.")]
    aa = [(10, 1, 1), (11, 2, 1)]
    arts = {10: "aitu", 11: "enu"}
    assert len(cluster(variants[:2], aa, arts)) == 2
    merged = cluster(variants[:2], aa, arts, {"merge": [["Omarov, B.", "Omarov, Batyr"]], "split": []})
    assert len(merged) == 1
    # identical initials merge on Jaro-Winkler 1.0 unless a split override forbids it
    v2 = [V(1, "Omarov , B."), V(2, "Omarov, B.")]
    assert len(cluster(v2, aa, arts)) == 1
    split = cluster(v2, aa, arts, {"merge": [], "split": [["Omarov , B.", "Omarov, B."]]})
    assert len(split) == 2


def test_parse_edge_cases():
    assert parse_name("") == ("", "", "")
    assert parse_name("A.Boranbayev") == ("Boranbayev", "A.", "A")
    assert parse_name("F.M.Ahmadov") == ("Ahmadov", "F.M.", "FM")
    fams = family_tokens(["Satybaldina, Dina"])
    assert parse_name("Satybaldina Dina", fams)[0] == "Satybaldina"
    assert parse_name("Dina Satybaldina", fams)[0] == "Satybaldina"


def test_query_keys_both_orders():
    assert set(query_keys("Satybaldina Dina")) == {"satibaldina|d", "dina|s"}
    assert query_keys("Omarov, B.") == ["omarov|b"]
    assert query_keys(" ,") == []


def test_fold_diacritics():
    assert fold("Özdemir") == fold("Ozdemir") == "ozdemir"
    assert clean_name("Dinh D˜ung") == "Dinh Dung"
    assert fold("Şәріпа") == fold("Sharipa")


def test_analyze_script():
    assert analyze("Утесов, Адилжан")["script"] == "cyrillic"
    assert analyze("Utessov, А.В.")["script"] == "latin"


# ---- API (needs build_authors to have been run)
@pytest.mark.db
def test_api_cyrillic_and_latin_find_same_author():
    from app.main import app
    client = TestClient(app)
    a = client.get("/api/authors", params={"q": "Jurakhonov"}).json()["results"]
    b = client.get("/api/authors", params={"q": "Джурахонов"}).json()["results"]
    assert a and a[0]["author_id"] == b[0]["author_id"]
    detail = client.get(f"/api/authors/{a[0]['author_id']}").json()
    assert detail["papers"] and detail["papers"][0]["title"]


@pytest.mark.db
def test_api_validation_and_404():
    from app.main import app
    client = TestClient(app)
    assert client.get("/api/authors", params={"q": ""}).status_code == 422
    assert client.get("/api/authors", params={"q": "x" * 101}).status_code == 422
    assert client.get("/api/authors", params={"q": " "}).status_code == 400
    assert client.get("/api/authors", params={"q": ","}).status_code == 400
    assert client.get("/api/authors/999999999").status_code == 404
