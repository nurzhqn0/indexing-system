from app.normalize import detect_lang, issn_check_digit_ok, normalize, parse_issn
from app.search import convex, rrf


def test_normalize_folds_kazakh_and_punctuation():
    assert normalize("Қазақстан-Британ  Хабаршысы!") == "казакстан британ хабаршысы"


def test_issn_checksum():
    assert issn_check_digit_ok("0378-5955")
    assert not issn_check_digit_ok("0378-5956")
    assert parse_issn("03785955") == "0378-5955"
    assert parse_issn("astana it") is None


def test_detect_lang():
    assert detect_lang("Вестник") == "ru" and detect_lang("Хабаршысы ғылым") == "kk"
    assert detect_lang("Journal") == "en"


def test_rrf_prefers_item_ranked_well_in_both_lists():
    a = [(1, 0.9), (2, 0.8), (3, 0.1)]
    b = [(2, 0.9), (1, 0.5), (4, 0.1)]
    fused = rrf([a, b], k=60)
    assert {fused[0][0], fused[1][0]} == {1, 2}
    assert fused[0][1] == 1/61 + 1/62


def test_convex_weights_one_list_only():
    a = [(1, 1.0), (2, 0.0)]
    assert convex([a, []], [1.0, 0.0])[0][0] == 1
