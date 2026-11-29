import json, warnings
warnings.filterwarnings("ignore")
import numpy as np
from wm.detector import detect
key = bytes.fromhex(open("data/key.hex").read().strip())
P = json.load(open("data/passages.json"))
cal_un = [p for p in P if p["role"] == "unmarked" and p["split"] == "calibration"]
un = np.array([detect(p["text"], key).green_fraction for p in cal_un])
V = json.load(open("results/calibration_watermark_variants.json"))
rows = {}
THR = [0.55, 0.60, 0.62, 0.65]
for name, lst in V.items():
    out = np.array([r["final_score"] for r in lst])
    start = np.array([r["start_score"] for r in lst])
    rows[name] = dict(
        outputs=[round(x, 3) for x in out], starts=[round(x, 3) for x in start],
        unflagged_outputs={str(t): int((out <= t).sum()) for t in THR},
        flagged_start={str(t): int((start > t).sum()) for t in THR})
table = dict(
    n_unmarked=len(un), unmarked_mean=float(un.mean()), unmarked_sd=float(un.std(ddof=1)),
    unmarked_max=float(un.max()),
    flagged_unmarked={str(t): int((un > t).sum()) for t in THR},
    watermark_variants=rows)
json.dump(table, open("results/calibration_thresholds.json", "w"), indent=1)
print(json.dumps(table, indent=1))
settings = dict(
    key_file="data/key.hex", threshold=0.62, target=0.70, max_seconds=900,
    procedure="v1_tier01 (hand-built tier 0 + tier 1 lists only; use_tier2=False)",
    watermark_kwargs=dict(use_tier2=False), word_rules="wm/text.py (NFKC, strip Cf, casefold, \\w+ with internal apostrophes)",
    frozen_before_evaluation=True)
json.dump(settings, open("results/settings_frozen.json", "w"), indent=1)
