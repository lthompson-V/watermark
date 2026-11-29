import json, sys, warnings
warnings.filterwarnings("ignore")
from wm.detector import detect
from wm.watermark import watermark
key = bytes.fromhex(open("data/key.hex").read().strip())
P = json.load(open("data/passages.json"))
cal = [p for p in P if p["role"] == "watermark" and p["split"] == "calibration"]
CONFIGS = {
    "v1_tier01":            dict(use_tier2=False),
    "v2_tier012_1synset":   dict(use_tier2=True, t2_senses=6, t2_synsets=1),
    "v3_tier012_2synsets":  dict(use_tier2=True, t2_senses=10, t2_synsets=2),
    "v4_tier012_broad":     dict(use_tier2=True, t2_senses=40, t2_synsets=4, t2_minfreq=5, t2_ratio=0.02),
}
res = {}
for name, cfg in CONFIGS.items():
    rows = []
    for p in cal:
        out, info = watermark(p["text"], key, target=0.70, max_seconds=900, **cfg)
        rows.append(dict(id=p["id"], text=out, **{k: v for k, v in info.items() if k != "edits"}, edits=info["edits"]))
    res[name] = rows
    print(name)
    for r in rows:
        print("  %s n=%d start=%.3f final=%.3f edits=%d reached=%s" % (r["id"], r["n_words"], r["start_score"], r["final_score"], r["n_edits"], r["reached_target"]))
json.dump(res, open("results/calibration_watermark_variants.json", "w"), indent=1)
