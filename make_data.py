import csv, json, random, re, hashlib
from pathlib import Path
from wm.text import tokenize

SEED = 20261026
RAW = Path("data/raw/gutenberg")
CAL_BOOKS = ["austen-emma", "austen-persuasion", "austen-sense",
             "melville-moby_dick", "carroll-alice", "bryant-stories"]
EVAL_BOOKS = ["chesterton-ball", "chesterton-brown", "chesterton-thursday",
              "edgeworth-parents", "burgess-busterbrown"]
GROUPS = {"30-99": (30, 99), "100-199": (100, 199), "200-400": (200, 400)}
WM_RANGE = (100, 200)
N_UNMARKED_PER_GROUP_PER_SET = 50   
N_WM = {"calibration": 5, "evaluation": 10}

SENT_RE = re.compile(r'(?<=[.!?])(["\')\]]*)\s+(?=["\'(\[]*[A-Z])')


def load_book(name):
    raw = (RAW / f"{name}.txt").read_text(encoding="utf-8", errors="ignore")
    if name == "melville-moby_dick":            
        raw = raw[raw.index("CHAPTER 1"):]
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", raw)]
    keep = []
    for p in paras:
        if len(tokenize(p)) < 4:
            continue
        if re.match(r"^(CHAPTER|VOLUME|BOOK|PART)\b", p) or p.isupper() or p.startswith("["):
            continue
        keep.append(p)
    sents = []  
    for i, p in enumerate(keep):
        parts = SENT_RE.split(p)
        buf, out = "", []
        for j, part in enumerate(parts):
            if j % 2 == 0:
                if buf:
                    out.append(buf)
                buf = part
            else:
                buf += part
        if buf:
            out.append(buf)
        sents += [(s.strip(), i) for s in out if s.strip()]
    return sents


def make_passage(sents, used, lo, hi, rng):
    for _ in range(400):
        start = rng.randrange(len(sents))
        target = rng.uniform(lo, lo + 0.9 * (hi - lo))
        end, n = start, 0
        while end < len(sents) and n < target:
            if end in used:
                break
            n += len(tokenize(sents[end][0]))
            end += 1
        else:
            if lo <= n <= hi and not any(k in used for k in range(start, end)):
                text, last = "", None
                for s, pi in sents[start:end]:
                    text += ("\n\n" if last is not None and pi != last else (" " if text else "")) + s
                    last = pi
                used.update(range(start, end))
                return text, n
    raise RuntimeError("could not build passage")


def main():
    rng = random.Random(SEED)
    books = {b: load_book(b) for b in CAL_BOOKS + EVAL_BOOKS}
    used = {b: set() for b in books}
    passages = []
    for split, blist in (("calibration", CAL_BOOKS), ("evaluation", EVAL_BOOKS)):
        for k in range(N_WM[split]):
            b = blist[k % len(blist)]
            text, n = make_passage(books[b], used[b], *WM_RANGE, rng)
            passages.append(dict(role="watermark", split=split, group="100-200", book=b, text=text))
        for g, (lo, hi) in GROUPS.items():
            for k in range(N_UNMARKED_PER_GROUP_PER_SET):
                b = blist[k % len(blist)]
                text, n = make_passage(books[b], used[b], lo, hi, rng)
                passages.append(dict(role="unmarked", split=split, group=g, book=b, text=text))
    seen = set()
    counters = {}
    for p in passages:
        toks = tokenize(p["text"])
        p["n_words"], p["n_distinct"] = len(toks), len(set(toks))
        h = hashlib.sha256(" ".join(toks).encode()).hexdigest()
        assert h not in seen, "duplicate passage"
        seen.add(h)
        key = (p["role"], p["split"])
        counters[key] = counters.get(key, 0) + 1
        p["id"] = f"{'U' if p['role']=='unmarked' else 'W'}-{p['split'][:3]}-{counters[key]:03d}"
    ev_wm = [p["id"] for p in passages if p["role"] == "watermark" and p["split"] == "evaluation"]
    sel = set(random.Random(SEED + 1).sample(ev_wm, 5))
    for p in passages:
        p["query_forgery_selected"] = p["id"] in sel
    Path("data").mkdir(exist_ok=True)
    json.dump(passages, open("data/passages.json", "w"), indent=1, ensure_ascii=False)
    with open("data/sources.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["book", "split", "n_unmarked", "n_watermark_passages", "origin"])
        for b in CAL_BOOKS + EVAL_BOOKS:
            sp = "calibration" if b in CAL_BOOKS else "evaluation"
            w.writerow([b, sp,
                        sum(p["book"] == b and p["role"] == "unmarked" for p in passages),
                        sum(p["book"] == b and p["role"] == "watermark" for p in passages),
                        "Project Gutenberg (public domain) via NLTK gutenberg corpus"])
    print(len(passages), "passages;", counters)
    print("query-forgery selection:", sorted(sel))


if __name__ == "__main__":
    main()
