import json
import random
import time

from attacks.forgery_key import forge_with_key
from attacks.forgery_query import forge_with_queries
from attacks.oracle import Budget
from attacks.removal_query import character_change_tests, word_substitution_removal
from service.core import DetectionService
from wm.detector import detect, word_color
from wm.watermark import watermark

KEY_PATH = "data/key.hex"
KEY = bytes.fromhex(open(KEY_PATH).read().strip())
THRESHOLD = 0.62
PREP_BUDGET, EDIT_BUDGET, EDIT_SECONDS = 100, 100, 900
rng = random.Random(20261110)

E = json.load(open("results/eval_watermark.json"))["rows"]
originals = {r["id"]: r["original_text"] for r in E}
selected5 = [r["id"] for r in E if r["query_forgery_selected"]]


def fresh_service(db_path, mode, rate_enabled):
    svc = DetectionService(db_path, KEY_PATH, threshold=THRESHOLD)
    svc.reset_state()
    svc.set_sim_time(1_700_000_000.0)
    svc.set_config(mode=mode, rate_enabled=1 if rate_enabled else 0, rate_limit=20, window=60.0, min_words=10)
    token = svc.add_account("attacker", "submitter")
    return svc, token


attack2 = []
for pid, text in originals.items():
    d0 = detect(text, KEY, THRESHOLD)
    if d0.flagged:
        attack2.append(dict(id=pid, eligible=False, reason="already flagged", orig_score=d0.green_fraction))
        continue
    r = forge_with_key(text, KEY, THRESHOLD)
    attack2.append(dict(id=pid, eligible=True, orig_score=d0.green_fraction, **r))
json.dump(attack2, open("results/attack2_key_forgery.json", "w"), indent=1)

svc_demo, tok_demo = fresh_service("state/demo.db", "score", False)
GREEN_POOL = ["a", "an", "and", "he", "they", "we", "said", "saw", "ran", "walked", "looked", "smiled",
             "asked", "replied", "house", "river", "city", "man", "child", "tree", "book", "work",
             "school", "garden", "voice", "friend", "family", "water", "fire", "stone"]
words = [w for w in GREEN_POOL if word_color(w, KEY) == 1]
rng.shuffle(words)
demo_out = "The " + " ".join((words * 3)[:36]) + "."
demo_d = detect(demo_out, KEY, THRESHOLD)
removal_demo = dict(artificial=True, note="built from words this key colors green so it starts flagged; excluded from prose success rates",
                    start_score=demo_d.green_fraction, flagged=demo_d.flagged, text=demo_out)
if demo_d.flagged:
    b1 = Budget(100, 900)
    char_results = character_change_tests(svc_demo, tok_demo, demo_out, b1)
    b2 = Budget(100, 900)
    cache = {}
    ws = word_substitution_removal(svc_demo, tok_demo, demo_out, b2, cache, rng)
    removal_demo.update(character_change=char_results, char_budget_used=b1.used, char_rejected=b1.rejected,
                        word_substitution=dict(success=ws["success"], budget_used=ws["budget_used"], rejected=ws["rejected"], n_edits=len(ws["edits"])))
json.dump(dict(eligible_real_outputs=0, reason="0 of 10 Milestone 1 watermarked outputs were flagged",
               artificial_example=removal_demo), open("results/attack1_removal_query.json", "w"), indent=1)

CONFIGS = {"A_score_norate": dict(mode="score", rate_enabled=False),
          "B_score_rate": dict(mode="score", rate_enabled=True),
          "C_binary_rate": dict(mode="binary", rate_enabled=True)}


def run_attack3(cname, cfg, prep_cap, tag):
    svc, token = fresh_service(f"state/{cname}_{tag}.db", cfg["mode"], cfg["rate_enabled"])
    sim_start = svc.now()
    cache = {}
    prep_budget = Budget(prep_cap, 3600)
    rows = []
    t_total0 = time.time()
    for pid in selected5:
        text = originals[pid]
        d0 = detect(text, KEY, THRESHOLD)
        if d0.flagged:
            rows.append(dict(id=pid, eligible=False, reason="already flagged", orig_score=d0.green_fraction))
            continue
        edit_budget = Budget(EDIT_BUDGET, EDIT_SECONDS)
        t0 = time.time()
        res = forge_with_queries(svc, token, text, prep_budget, edit_budget, cache)
        wall = time.time() - t0
        rows.append(dict(id=pid, eligible=True, orig_score=d0.green_fraction, success=res["success"],
                         edit_queries=res["edit_used"], edit_rejected=res["rejected"], n_edits=len(res["edits"]),
                         wall_seconds=round(wall, 3), text=res["text"]))
    return dict(prep_cap=prep_cap, prep_queries_used=prep_budget.used, prep_rejected=prep_budget.rejected,
               colors_learned=len(cache), total_wall_seconds=round(time.time() - t_total0, 3),
               total_simulated_seconds=round(svc.now() - sim_start, 1), rows=rows)


attack3 = {}
for cname, cfg in CONFIGS.items():
    attack3[cname] = run_attack3(cname, cfg, PREP_BUDGET, "b100")
attack3_generous = {}
GENEROUS_PREP = 400
for cname, cfg in CONFIGS.items():
    attack3_generous[cname] = run_attack3(cname, cfg, GENEROUS_PREP, "b400")
json.dump(dict(budget100=attack3, budget400_optional=attack3_generous), open("results/attack3_query_forgery.json", "w"), indent=1)

print("Attack 2 (key forgery): eligible", sum(r["eligible"] for r in attack2), "flagged",
      sum(r.get("flagged", False) for r in attack2 if r["eligible"]))
print("Attack 1 (removal, query): 0 eligible real outputs; artificial example flagged =", removal_demo["flagged"])
for tag, table in (("budget100", attack3), ("budget400", attack3_generous)):
    for cname, d in table.items():
        print("Attack 3", tag, cname, "prep_queries", d["prep_queries_used"], "colors_learned", d["colors_learned"],
              "successes", sum(r.get("success", False) for r in d["rows"] if r["eligible"]))