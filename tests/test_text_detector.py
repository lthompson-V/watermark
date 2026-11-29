import pytest
from wm.text import tokenize
from wm.detector import detect, word_color, Colorer, new_key


def test_case_and_punct():
    assert tokenize("Book, book! BOOK.") == ["book"] * 3


def test_apostrophe_and_hyphen():
    assert tokenize("Don\u2019t stop; well-known") == ["don't", "stop", "well", "known"]


def test_zero_width_removed():
    assert tokenize("wa\u200btermark") == ["watermark"]
    assert tokenize("a\u00adb c") == ["ab", "c"]


def test_nfkc():
    assert tokenize("\uff28\uff49") == ["hi"]


def test_empty_rejected():
    for s in ["", "   ", "...!!!", "\u200b\u200b"]:
        with pytest.raises(ValueError):
            detect(s, b"k" * 32)


def test_threshold_strict(monkeypatch):
    key = b"k" * 32
    greens = [w for w in "abcdefghijklmnopqrstuvwxyz" if word_color(w, key) == 1]
    reds = [w for w in "abcdefghijklmnopqrstuvwxyz" if word_color(w, key) == 0]
    text = " ".join(greens[:3] + reds[:2])  # 3/5 = 0.6
    d = detect(text, key, threshold=0.60)
    assert d.green_fraction == 0.6 and d.flagged is False
    assert detect(text, key, threshold=0.59).flagged is True


def test_repetition_counts():
    key = new_key()
    d = detect("word " * 1000, key)
    assert d.total == 1000 and d.distinct == 1 and d.green_fraction in (0.0, 1.0)


def test_colorer_matches():
    key = new_key()
    c = Colorer(key)
    for w in ["the", "of", "xyzzy"]:
        assert c(w) == word_color(w, key)
