import hmac
import secrets
from dataclasses import dataclass
from functools import lru_cache

from .text import tokenize

DEFAULT_THRESHOLD = 0.60


def new_key():
    return secrets.token_bytes(32)


def word_color(word, key):
    return hmac.digest(key, word.encode("utf-8"), "sha256")[-1] & 1


class Colorer:
    def __init__(self, key):
        self.key = key
        self._cache = {}

    def __call__(self, word):
        c = self._cache.get(word)
        if c is None:
            c = word_color(word, self.key)
            self._cache[word] = c
        return c


@dataclass(frozen=True)
class Detection:
    total: int
    green: int
    distinct: int
    distinct_green: int
    green_fraction: float
    threshold: float
    flagged: bool


def detect(text, key, threshold=DEFAULT_THRESHOLD, colorer=None):
    toks = tokenize(text)
    if not toks:
        raise ValueError("input contains no words")
    col = colorer or Colorer(key)
    green = sum(col(t) for t in toks)
    distinct = set(toks)
    dg = sum(col(t) for t in distinct)
    frac = green / len(toks)
    return Detection(len(toks), green, len(distinct), dg, frac, threshold, frac > threshold)
