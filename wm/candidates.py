import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from lemminflect import getInflection, getLemma
from nltk.corpus import wordnet as wn

from .synonyms import TIER0, TIER1
from .text import tokenize

CAL_BOOKS = ["austen-emma", "austen-persuasion", "austen-sense",
             "melville-moby_dick", "carroll-alice", "bryant-stories"]

SPAN_RE = re.compile(r"[^\W_]+(?:['\u2019\u2018\u02bc][^\W_]+)*", re.UNICODE)
COARSE = {"NN": "n", "NNS": "n", "JJ": "a", "RB": "r",
          "VB": "v", "VBD": "v", "VBG": "v", "VBN": "v", "VBP": "v", "VBZ": "v"}
UPOS = {"n": "NOUN", "v": "VERB", "a": "ADJ", "r": "ADV"}
WNPOS = {"n": wn.NOUN, "v": wn.VERB, "a": wn.ADJ, "r": wn.ADV}
VOWELS = set("aeiou")


@lru_cache(maxsize=1)
def corpus_freq(raw_dir="data/raw/gutenberg"):
    c = Counter()
    for b in CAL_BOOKS:
        c.update(tokenize((Path(raw_dir) / f"{b}.txt").read_text(encoding="utf-8", errors="ignore")))
    return c


def _inflect(lemma, tag):
    t = "VBP" if tag == "VBP" else tag
    try:
        r = getInflection(lemma, tag=t)
    except Exception:
        return None
    return r[0] if r else None


def tier2_lemmas(lemma, pos, max_senses=6, n_synsets=1, minfreq=20, ratio=0.1):
    syn = wn.synsets(lemma, WNPOS[pos])
    if not (1 <= len(syn) <= max_senses):
        return []
    f = corpus_freq()
    out = []
    for s in syn[:n_synsets]:
        for l in s.lemmas():
            n = l.name().lower()
            if n == lemma or n in out or not n.isalpha() or f[n] < minfreq or f[n] < ratio * f[lemma]:
                continue
            out.append(n)
    return out


def candidates(norm, tag, use_tier2, t2_senses=6, t2_synsets=1, t2_minfreq=20, t2_ratio=0.1):
    out = [(c, 0) for c in TIER0.get(norm, [])]
    pos = COARSE.get(tag)
    if pos:
        lemma = (getLemma(norm, UPOS[pos]) or (norm,))[0]
        for s in TIER1[pos].get(lemma, []):
            f = _inflect(s, tag)
            if f:
                out.append((f, 1))
        if use_tier2:
            for s in tier2_lemmas(lemma, pos, t2_senses, t2_synsets, t2_minfreq, t2_ratio):
                f = _inflect(s, tag)
                if f:
                    out.append((f, 2))
    seen, res = set(), []
    for c, t in out:
        if c != norm and c not in seen and len(tokenize(c)) == 1:
            seen.add(c)
            res.append((c, t))
    return res


def _match_case(raw, new):
    if len(raw) > 1 and raw.isupper():
        return new.upper()
    if raw[0].isupper():
        return new[0].upper() + new[1:]
    return new