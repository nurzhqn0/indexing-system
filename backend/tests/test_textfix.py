import pytest
from app.textfix import (clean_spaces, fix_homoglyphs, fix_kazakh_ocr, fix_name, fix_text)


def test_single_script_token_untouched():
    assert fix_homoglyphs("Темиргалиев") == ("Темиргалиев", [])
    assert fix_homoglyphs("bivariate") == ("bivariate", [])


def test_mixed_token_follows_majority():
    assert fix_homoglyphs("Ьivariate")[0] == "bivariate"
    assert fix_homoglyphs("proЫem")[0] == "problem"
    assert fix_homoglyphs("douЫe")[0] == "double"
    assert fix_homoglyphs("Мathematics")[0] == "Mathematics"
    assert fix_homoglyphs("Мocква")[0] == "Москва"


def test_short_tie_uses_context():
    assert fix_text("Approximation bу triangular sums")[0] == "Approximation by triangular sums"
    assert fix_text("Iрi қара")[0] == "Iрі қара".replace("I", "І")


def test_names():
    assert fix_name("Jurakhonov , О.А. ")[0] == "Jurakhonov , O.A. "
    assert fix_name("Apayev, К.S.")[0] == "Apayev, K.S."
    assert fix_name("Иванов, A.")[0] == "Иванов, А."
    assert fix_name("Nazarbayev, N.")[1] == []


def test_kazakh_ocr():
    assert fix_kazakh_ocr("к;осындылары арк;ылы")[0] == "қосындылары арқылы"
    assert fix_kazakh_ocr("бiр; н;ақты")[0] == "бір; ңақты"
    assert fix_kazakh_ocr(":жогарыдан Д:журахонов")[0] == "жогарыдан Джурахонов"
    assert fix_kazakh_ocr("Кейбiр")[0] == "Кейбір"
    assert fix_kazakh_ocr("алынFан")[0] == "алынған"
    assert fix_kazakh_ocr("Hello F world")[0] == "Hello F world"


def test_end_of_word_semicolon_only_for_kk():
    assert fix_kazakh_ocr("Тригонометриялык; Фурье", "kk")[0] == "Тригонометриялық Фурье"
    assert fix_kazakh_ocr("Тригонометриялык; Фурье", "ru")[0] == "Тригонометриялык; Фурье"


def test_fix_labels_are_counted():
    _, fixes = fix_text("к;осындылары алынFан")
    assert fixes.count("ocr_k_semicolon") == 1 and fixes.count("ocr_F_gh") == 1


def test_clean_spaces():
    assert clean_spaces("Bokan , Madina ") == "Bokan, Madina"


GLUED = ["инструментовPython", "шешілдіSobolev", "тыңPhD", "осыIV", "RGBDкамер", "ТуранаPn", "сандардыңXn"]


@pytest.mark.parametrize("word", GLUED)
def test_glued_tokens_stay_unchanged(word):
    assert fix_text(word) == (word, [])
    assert fix_text(f"текст {word} және", "kk")[0] == f"текст {word} және"
    assert fix_text(f"A study of {word} here")[0] == f"A study of {word} here"


def test_capital_cyrillic_i_to_latin():
    assert fix_text("Іn the article we study")[0] == "In the article we study"


def test_latin_acronym_not_forced_into_cyrillic():
    assert fix_text("жүйесі СOVID-19 туралы")[0] == "жүйесі СOVID-19 туралы".replace("С", "C")
