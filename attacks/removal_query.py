import re
from collections import Counter

import nltk

from wm.candidates import candidates
from wm.text import normalize_word, tokenize
from .oracle import Budget, learn_color, query
from .forgery_query import _word_tags

CHAR_TESTS = {
    "case": lambda s: s.swapcase(),
    "punct": lambda s: s.replace(",", " ;").replace(".", " !!").replace("--", " - - "),
    "zero_width": lambda s: "\u200b".join(s),
}


def character_change_tests(svc, token, text, budget):
    """Run the three character-change tests; return dict of variant -> (unflagged, response)."""
    out = {}
    for name, fn in CHAR_TESTS.items():
        edited = fn(text)
        r = query(svc, token, edited, budget)
        out[name] = dict(unflagged=(r.get("status") == 200 and r.get("decision") is False), response=r)
    return out


def word_substitution_removal(svc, token, text, budget, cache, rng, max_swaps=200):
    words = tokenize(text)
    counts = Counter(words)
    order = sorted(set(words), key=lambda w: -counts[w])
    tags = _word_tags(text)
    edits = []
    cur = text
    for w in order:
        if not budget.left():
            break
        c = learn_color(svc, token, w, budget, cache)
        if c != 1:
            continue
        tag = tags.get(w, "NN")
        cands = [x for x, _ in candidates(w, tag, use_tier2=False)]
        if not cands:
            continue
        repl = cands[0]
        new = re.sub(r"\b%s\b" % re.escape(w), repl, cur, flags=re.IGNORECASE)
        if new == cur:
            continue
        r = query(svc, token, new, budget)
        edits.append(dict(word=w, replacement=repl, tag=tag, response=r))
        cur = new
        if r.get("status") == 200 and r.get("decision") is False:
            return dict(success=True, text=cur, edits=edits, budget_used=budget.used, rejected=budget.rejected)
        if len(edits) >= max_swaps:
            break
    return dict(success=False, text=cur, edits=edits, budget_used=budget.used, rejected=budget.rejected)