import json, warnings, math, csv
warnings.filterwarnings("ignore")
from collections import Counter
import numpy as np
from scipy.stats import beta
from wm.detector import detect, Colorer
from wm.text import tokenize
key = bytes.fromhex(open("data/key.hex").read().strip()); col = Colorer(key)
P = json.load(open("data/passages.json"))
ev = [p for p in P if p["role"] == "unmarked" and p["split"] == "evaluation"]
cal = [p for p in P if p["role"] == "unmarked" and p["split"] == "calibration"]
out = {}

for name, S in (("eval", ev), ("cal", cal)):
    g = {}
    for grp in ("30-99", "100-199", "200-400"):
        sc = np.array([detect(p["text"], key, 0.62, col).green_fraction for p in S if p["group"] == grp])
        n = np.array([detect(p["text"], key, 0.62, col).total for p in S if p["group"] == grp])
        d = np.array([detect(p["text"], key, 0.62, col).distinct for p in S if p["group"] == grp])
        binom = float(np.sqrt(0.25 / n).mean())
        g[grp] = dict(mean=float(sc.mean()), sd=float(sc.std(ddof=1)), binomial_sd=binom,
                      overdispersion=float(sc.std(ddof=1) / binom), mean_total=float(n.mean()),
                      mean_distinct=float(d.mean()), distinct_ratio=float((d / n).mean()),
                      max=float(sc.max()), flagged=int((sc > 0.62).sum()), n=len(sc))
    out[name + "_by_group"] = g
allt = Counter()
for p in ev + cal:
    allt.update(tokenize(p["text"]))
top = [w for w, _ in allt.most_common(20)]
tot = sum(allt.values())
out["top20"] = dict(words=[(w, int(col(w))) for w in top],
                    token_share=sum(allt[w] for w in top) / tot,
                    green_share_of_top20_tokens=sum(allt[w] for w in top if col(w)) / sum(allt[w] for w in top),
                    green_share_of_other_tokens=sum(allt[w] for w in allt if w not in top and col(w)) / sum(allt[w] for w in allt if w not in top))
rep = max(ev, key=lambda p: 1 - detect(p["text"], key).distinct / detect(p["text"], key).total)
d = detect(rep["text"], key, 0.62, col)
c = Counter(tokenize(rep["text"]))
out["repetitive_example"] = dict(id=rep["id"], total=d.total, distinct=d.distinct, score=d.green_fraction,
                                 distinct_green_fraction=d.distinct_green / d.distinct,
                                 top_words=[(w, n, int(col(w))) for w, n in c.most_common(6)])
out["repetitive_example"]["distinct_score_if_counted_once"] = d.distinct_green / d.distinct
scores = np.array([detect(p["text"], key, 0.62, col).green_fraction for p in ev])
def cp(k, n): return 1.0 if k == n else float(beta.ppf(0.95, k + 1, n - k))
out["bounds"] = dict(zero_of_100=cp(0, 100), zero_of_150=cp(0, 150), seven_of_150=cp(7, 150), seven_of_50_short=cp(7, 50),
                     zero_of_100_long=cp(0, 100))
art = {}
for w in ("the", "of", "word"):
    dd = detect((w + " ") * 1000, key, 0.62, col)
    art[w] = dict(color=int(col(w)), total=dd.total, distinct=dd.distinct, score=dd.green_fraction, flagged=dd.flagged)
out["artificial"] = art
json.dump(out, open("results/analysis_extra.json", "w"), indent=1)
print(json.dumps(out, indent=1))
