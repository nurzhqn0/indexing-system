from pathlib import Path

import pytest

from app.harvest.parse import parse_page, parse_source, resumption_info, split_keywords

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def aitu():
    return {r.oai_identifier.rsplit("/", 1)[1]: r for r in
            parse_page((FIX / "oai_aitu_page1.xml").read_bytes(), "aitu")}


@pytest.fixture(scope="module")
def enu():
    return {r.oai_identifier.rsplit("/", 1)[1]: r for r in
            parse_page((FIX / "oai_enu_page1.xml").read_bytes(), "enu")}


def title(rec, lang):
    return next(t for t in rec.texts if t.field == "title" and t.lang == lang)


def test_resumption_and_list_size():
    tok, size = resumption_info((FIX / "oai_aitu_page1.xml").read_bytes())
    assert tok and size == 322
    assert resumption_info((FIX / "oai_enu_page1.xml").read_bytes())[1] == 131


def test_deleted_records_flagged(aitu, enu):
    assert aitu["1"].deleted and aitu["2"].deleted and enu["15"].deleted
    assert not aitu["11"].deleted


def test_jurakhonov_prefix_stripped_in_all_languages(enu):
    r = enu["19"]
    for lang in ("en", "kk", "ru"):
        assert title(r, lang)
    en = title(r, "en")
    assert en.text_raw.startswith("О.А. Jurakhonov")
    assert en.text.startswith("The exact values")
    assert en.text.split()[0] != "О.А."
    assert "bivariate" in en.text and "by triangular" in en.text
    assert title(r, "kk").text.startswith("Кейбір екі айнымалылы")
    assert title(r, "ru").text.startswith("Точные значения")


def test_full_given_name_prefix_stripped(enu):
    assert title(enu["18"], "en").text.startswith("Galerkin approximation")


def test_title_without_author_prefix_unchanged(aitu):
    t = title(aitu["11"], "en")
    assert t.text == t.text_raw


def test_creator_homoglyphs_fixed(enu):
    a = enu["19"].authors[0]
    assert a.raw_name == "Jurakhonov , О.А."
    assert a.clean_name == "Jurakhonov, O.A."
    assert a.script == "latin" and a.family == "Jurakhonov" and a.initials == "OA"


def test_space_before_comma(aitu):
    a = aitu["26"].authors[0]
    assert a.raw_name == "Bokan , Madina" and a.clean_name == "Bokan, Madina"
    assert (a.family, a.given, a.initials) == ("Bokan", "Madina", "M")


def test_mixed_script_initials(aitu):
    assert aitu["27"].authors[3].clean_name == "Apayev, K.S."


def test_removed_article_detected(aitu):
    removed = [r for r in aitu.values() if r.status == "removed"]
    assert len(removed) == 2
    assert all("removed" not in " ".join(k for _, k in r.keywords).lower() for r in removed)
    assert aitu["11"].status == "active"


def test_doi_url_year_volume(aitu, enu):
    a = aitu["11"]
    assert a.url == "https://journal.astanait.edu.kz/index.php/ojs/article/view/11"
    assert a.doi == "10.37943/QRKJ7456"
    assert a.year == 2022 and a.volume == "10" and a.issue is None
    assert a.source_raw == "Scientific Journal of Astana IT University; 2022: Volume 10"
    assert str(a.pub_date) == "2022-06-30"
    e = enu["17"]
    assert (e.year, e.volume, e.issue) == (2018, "122", "1")
    assert e.doi is None and e.url.endswith("/article/view/17")


def test_parse_source_variants():
    assert parse_source("Journal; 2023: Volume 13; 93-102") == (2023, "13", None)
    assert parse_source("Bulletin; Vol. 124 No. 3 (2018); 8-88") == (2018, "124", "3")


def test_keyword_splitting():
    assert split_keywords("оператор Эрмита,") == ["оператор Эрмита"]
    assert split_keywords("a, b; c .") == ["a", "b", "c"]


def test_keywords_parsed_per_language(enu):
    kws = enu["19"].keywords
    assert ("ru", "оператор Эрмита") in kws
    assert ("en", "Hermite operator") in kws


def test_language_from_xml_lang(enu):
    assert {t.lang for t in enu["19"].texts} == {"en", "kk", "ru"}


def test_kazakh_ocr_applied_in_titles(enu):
    kk = title(enu["20"], "kk").text
    assert "к;" not in kk and "Тригонометриялық" in kk
    assert "proЫem" in title(enu["20"], "en").text_raw
    assert "problem" in title(enu["20"], "en").text


def _page(*descs, extra=""):
    body = "".join(f'<dc:description xml:lang="{lang}">{text}</dc:description>' for lang, text in descs)
    return (f'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords><record><header>'
            f'<identifier>oai:x:article/1</identifier><datestamp>2024-01-01T00:00:00Z</datestamp></header>'
            f'<metadata><oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/" '
            f'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title xml:lang="en-US">T</dc:title>{body}{extra}'
            f'</oai_dc:dc></metadata></record></ListRecords></OAI-PMH>').encode()


def test_stray_cyrillic_letter_does_not_relabel_english():
    page = _page(("en-US", "Іn this article we study graphs and trees in mathematics."),
                 ("kk-KZ", "Бұл мақалада графтар мен ағаштар зерттеледі."))
    abstracts = {t.lang: t.text for t in parse_page(page, "aitu")[0].texts if t.field == "abstract"}
    assert set(abstracts) == {"en", "kk"}
    assert abstracts["en"].startswith("In this article")


def test_kazakh_letter_in_english_keeps_en_and_real_kk_slot():
    page = _page(("en-US", "We study the Ұ-shaped operator in a Hilbert space and its spectrum."),
                 ("kk-KZ", "Гильберт кеңістігіндегі оператордың спектрі зерттеледі."))
    abstracts = {t.lang: t.text for t in parse_page(page, "aitu")[0].texts if t.field == "abstract"}
    assert abstracts["en"].startswith("We study") and abstracts["kk"].startswith("Гильберт")


def test_cyrillic_text_tagged_en_is_relabelled_only_into_free_slot():
    ru = "Это русский текст, ошибочно помеченный как английский."
    page = _page(("en-US", ru))
    assert [t.lang for t in parse_page(page, "aitu")[0].texts if t.field == "abstract"] == ["ru"]
    page = _page(("en-US", ru), ("ru-RU", "Настоящее русское описание."))
    ab = [t for t in parse_page(page, "aitu")[0].texts if t.field == "abstract"]
    assert [(t.lang, t.text) for t in ab] == [("ru", "Настоящее русское описание.")]


def test_family_initial_without_comma_and_glued_initials():
    from app.harvest.parse import parse_name, strip_author_prefix
    a = parse_name("Темірғалиев Н.")
    assert (a.family, a.initials) == ("Темірғалиев", "Н")
    b = parse_name("A.Boranbayev")
    assert (b.family, b.initials) == ("Boranbayev", "A")
    assert strip_author_prefix("Темірғалиев Н. Кіріспе сөз", [a]) == "Кіріспе сөз"
    assert strip_author_prefix("A. Boranbayev Neural nets", [b]) == "Neural nets"


def test_year_prefers_issue_year():
    page = _page(("en-US", "x"), extra="<dc:date>2023-01-05</dc:date>"
                 "<dc:source>Journal; 2022: Volume 12; 14-23</dc:source>")
    r = parse_page(page, "aitu")[0]
    assert (r.year, r.source_year, r.date_year) == (2022, 2022, 2023)
