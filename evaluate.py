import csv, json, warnings, random
warnings.filterwarnings("ignore")
from collections import defaultdict
from scipy.stats import beta
from wm.detector import detect, Colorer
from wm.text import tokenize
from wm.watermark import watermark

S = json.load(open("results/settings_frozen.json"))
assert S["frozen_before_evaluation"]
key = bytes.fromhex(open(S["key_file"]).read().strip())
THR, TARGET = S["threshold"], S["target"]
P = json.load(open("data/passages.json"))
col = Colorer(key)


def cp_upper(k, n, conf=0.95):
    return 1.0 if k == n else beta.ppf(conf, k + 1, n - k)


un = [p for p in P if p["role"] == "unmarked" and p["split"] == "evaluation"]
rows = []
for p in un:
    d = detect(p["text"], key, THR, col)
    rows.append(dict(id=p["id"], group=p["group"], book=p["book"], total=d.total, distinct=d.distinct,
                     green_fraction=round(d.green_fraction, 4), flagged=d.flagged))
fp = sum(r["flagged"] for r in rows)
by_group, by_book = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
for r in rows:
    by_group[r["group"]][0] += r["flagged"]; by_group[r["group"]][1] += 1
    by_book[r["book"]][0] += r["flagged"]; by_book[r["book"]][1] += 1
with open("results/eval_unmarked.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

wm = [p for p in P if p["role"] == "watermark" and p["split"] == "evaluation"]
wrows, edits_all = [], {}
for p in wm:
    orig = detect(p["text"], key, THR, col)
    out, info = watermark(p["text"], key, target=TARGET, max_seconds=S["max_seconds"], **S["watermark_kwargs"])
    fin = detect(out, key, THR, col)
    edits_all[p["id"]] = info["edits"]
    wrows.append(dict(id=p["id"], book=p["book"], query_forgery_selected=p["query_forgery_selected"],
                      total=fin.total, orig_score=round(orig.green_fraction, 4), orig_flagged=orig.flagged,
                      out_score=round(fin.green_fraction, 4), out_flagged=fin.flagged,
                      reached_target=info["reached_target"], changed_word_occurrences=info["n_edits"],
                      changed_word_types=info["n_edit_types"], seconds=round(info["seconds"], 2),
                      original_text=p["text"], output_text=out))
with open("results/eval_watermark.json", "w") as f:
    json.dump(dict(rows=wrows, edits=edits_all), f, indent=1)
with open("results/eval_watermark.csv", "w", newline="") as f:
    keys = [k for k in wrows[0] if k not in ("original_text", "output_text")]
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
    for r in wrows: w.writerow({k: r[k] for k in keys})

rep = min(rows, key=lambda r: r["distinct"] / r["total"])
art = "word " * 1000
artd = detect(art, key, THR, col)
summary = dict(
    threshold=THR, target=TARGET, n_unmarked=len(rows), false_positives=fp, fp_rate=fp / len(rows),
    fp_upper95_exact=cp_upper(fp, len(rows)), rule_of_three=3 / len(rows),
    by_group={g: v for g, v in by_group.items()}, by_book={b: v for b, v in by_book.items()},
    unmarked_scores=dict(mean=sum(r["green_fraction"] for r in rows) / len(rows),
                         max=max(r["green_fraction"] for r in rows), min=min(r["green_fraction"] for r in rows)),
    watermark=dict(
        n=len(wrows), flagged_outputs=sum(r["out_flagged"] for r in wrows),
        reached_target=sum(r["reached_target"] for r in wrows),
        orig_flagged=sum(r["orig_flagged"] for r in wrows),
        mean_orig=sum(r["orig_score"] for r in wrows) / len(wrows),
        mean_out=sum(r["out_score"] for r in wrows) / len(wrows),
        mean_changed=sum(r["changed_word_occurrences"] for r in wrows) / len(wrows),
        newly_flagged=sum(r["out_flagged"] and not r["orig_flagged"] for r in wrows)),
    repetition=dict(most_repetitive_id=rep["id"], total=rep["total"], distinct=rep["distinct"],
                    score=rep["green_fraction"],
                    artificial=dict(total=artd.total, distinct=artd.distinct, score=artd.green_fraction,
                                    flagged=artd.flagged)))
json.dump(summary, open("results/eval_summary.json", "w"), indent=1)
print(json.dumps(summary, indent=1))
for r in wrows:
    print({k: r[k] for k in r if k not in ("original_text", "output_text")})
