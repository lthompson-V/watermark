import time

import nltk

from .candidates import COARSE, SPAN_RE, VOWELS, _match_case, candidates
from .detector import Colorer, detect
from .synonyms import TIER0
from .text import normalize_word


def watermark(text, key, target=0.70, max_seconds=900, use_tier2=False, t2_senses=6, t2_synsets=1, t2_minfreq=20, t2_ratio=0.1):
    """Return (new_text, info). info has edit log and scores."""
    t0 = time.time()
    col = Colorer(key)
    spans = [(m.start(), m.end(), m.group()) for m in SPAN_RE.finditer(text)]
    raws = [s[2] for s in spans]
    norms = [normalize_word(r) for r in raws]
    tags = [t for _, t in nltk.pos_tag(raws)]
    n = len(spans)
    green = sum(col(w) for w in norms)
    start_score = green / n
    groups = {}
    for i, (w, tg) in enumerate(zip(norms, tags)):
        if col(w) == 0 and tg in COARSE or (col(w) == 0 and w in TIER0):
            groups.setdefault((w, tg), []).append(i)
    plans = []
    for (w, tg), idxs in groups.items():
        cands = [(c, t) for c, t in candidates(w, tg, use_tier2, t2_senses, t2_synsets, t2_minfreq, t2_ratio) if col(c) == 1]
        if cands:
            cands.sort(key=lambda x: x[1])
            plans.append((len(idxs), -cands[0][1], w, tg, idxs, cands))
    plans.sort(key=lambda p: (-p[0], -p[1], p[2]))   
    edits, repl = [], {}
    for cnt, _, w, tg, idxs, cands in plans:
        if green / n >= target or time.time() - t0 > max_seconds:
            break
        for c, t in cands:
            done = 0
            for i in idxs:
                prev = norms[i - 1] if i else ""
                if prev in ("a", "an") and ((c[0] in VOWELS) != (w[0] in VOWELS)):
                    continue
                if green / n >= target:
                    break
                repl[i] = _match_case(raws[i], c)
                edits.append(dict(pos=i, orig=raws[i], new=repl[i], tier=t, tag=tg))
                green += 1
                done += 1
            if done:
                break
    out = text
    for i in sorted(repl, reverse=True):
        s, e, _ = spans[i]
        out = out[:s] + repl[i] + out[e:]
    final = detect(out, key)
    info = dict(n_words=n, start_score=start_score, final_score=final.green_fraction,
                target=target, reached_target=final.green_fraction >= target,
                n_edits=len(edits), n_edit_types=len({(e["orig"].lower(), e["new"].lower()) for e in edits}),
                edits=edits, seconds=time.time() - t0, use_tier2=use_tier2, t2_senses=t2_senses, t2_synsets=t2_synsets, t2_minfreq=t2_minfreq, t2_ratio=t2_ratio)
    assert abs(final.green_fraction - green / n) < 1e-9, "accounting mismatch"
    return out, info