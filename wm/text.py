import re
import unicodedata

_APOS = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'"})
_WORD_RE = re.compile(r"[^\W_]+(?:'[^\W_]+)*", re.UNICODE)


def _strip_format_chars(s):
    return "".join(ch for ch in s if unicodedata.category(ch) != "Cf")


def normalize_text(text):
    s = unicodedata.normalize("NFKC", text)
    s = _strip_format_chars(s)
    s = s.casefold()
    return s.translate(_APOS)


def tokenize(text):
    return _WORD_RE.findall(normalize_text(text))


def normalize_word(word):
    toks = tokenize(word)
    return toks[0] if toks else ""
