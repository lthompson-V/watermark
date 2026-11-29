import re
from collections import Counter

import nltk

from wm.candidates import candidates
from wm.text import normalize_word, tokenize
from .oracle import Budget, learn_color, query


def _word_tags(text):
    raws = re.findall(r"[^\W_]+(?:['\u2019][^\W_]+)*", text, re.UNICODE)
    tags = Counter()
    best = {}
    seen = Counter()
    for raw, tag in nltk.pos_tag(raws):
        w = normalize_word(raw)
        seen[(w, tag)] += 1
    by_word = {}
    for (w, tag), n in seen.items():
        by_word.setdefault(w, []).append((n, tag))
    return {w: max(v)[1] for w, v in by_word.items()}


def forge_with_queries(svc, token, text, prep_budget, edit_budget, cache):
    words = tokenize(text)
    counts = Counter(words)
    order = sorted(set(words), key=lambda w: -counts[w])
    for w in order:
        if not prep_budget.left():
            break
        learn_color(svc, token, w, prep_budget, cache)
    tags = _word_tags(text)
    cur = text
    edits = []
    for w in order:
        if cache.get(w) != 0 or not edit_budget.left():
            continue
        tag = tags.get(w, "NN")
        cands = [x for x, _ in candidates(w, tag, use_tier2=False)]
        green_cands = [c for c in cands if cache.get(c) == 1]
        if not green_cands:
            continue
        repl = green_cands[0]
        new = re.sub(r"\b%s\b" % re.escape(w), repl, cur, flags=re.IGNORECASE)
        if new == cur:
            continue
        r = query(svc, token, new, edit_budget)
        edits.append(dict(word=w, replacement=repl, tag=tag, response=r))
        cur = new
        if r.get("status") == 200 and r.get("decision") is True:
            return dict(success=True, text=cur, edits=edits,
                        prep_used=prep_budget.used, edit_used=edit_budget.used, rejected=edit_budget.rejected)
    final = query(svc, token, cur, edit_budget) if cur != text else dict(status=0, decision=False)
    return dict(success=bool(final.get("decision")), text=cur, edits=edits,
                prep_used=prep_budget.used, edit_used=edit_budget.used, rejected=edit_budget.rejected)