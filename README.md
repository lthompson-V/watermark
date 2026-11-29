# Keyed Text Watermarking

Detector, evaluation, threat model, service and attacks. The Milestone 1 report is `report/report-m1.md`, ~ 4 pages. The Milestone 2 report is `report/report-m2.md`, ~ 2 pages, with a separate policy memo at `report/policy-memo.md`, ~ 2 pages.

## Setup

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -c "import nltk; nltk.download('wordnet'); nltk.download('averaged_perceptron_tagger_eng')"
mkdir -p data/raw
curl -L -o data/raw/gutenberg.zip https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/gutenberg.zip
cd data/raw && unzip -oq gutenberg.zip && cd ../..
```

Python required. The scripts read the books from `data/raw/gutenberg`.

## Run, Milestone 1

```
python -m pytest -q tests
python make_data.py
python calibrate_step2.py
python calibrate_step3.py
python evaluate.py
python analysis_extra.py
```

`make_data.py` builds the 315 passages, the calibration and evaluation split, and the forgery selection. `calibrate_step2.py` tries four watermarking variants on the 5 calibration passages. `calibrate_step3.py` writes the threshold table and freezes the settings. `evaluate.py` scores the held out passages. `analysis_extra.py` computes the length, repetition and bound analyses.

Expected results: 8 tests pass, 7 of 150 unmarked evaluation passages are flagged, and 0 of 10 watermarked outputs are flagged.

`data/key.hex` is the demonstration key, generated once for the reported run. A new key gives different results, so keep this file. `make_data.py` is deterministic, so `data/passages.json` does not change.

## Run, Milestone 2

```
python run_attacks.py
```

This starts the local detection service against a fresh SQLite file under `state`, which is not committed, and writes its own results under `results`. Expected results: Attack 1 has 0 eligible real outputs since no Milestone 1 output was flagged, so the script builds one labeled artificial example and shows that case, punctuation and zero width edits leave its score unchanged, and that word substitution on it does not remove the flag. Attack 2 forges 0 of 10 originals. Attack 3 forges 0 of 5 selected originals in every one of its three service configurations, at both a 100 query and a 400 query color learning budget.

## Layout

The word rules are in `wm/text.py`. The detector, with HMAC colors, scoring and the threshold comparison, is in `wm/detector.py`. The key free candidate tables used by both the watermarker and the attacks are in `wm/candidates.py` and `wm/synonyms.py`. The watermarker itself, which needs the key, is in `wm/watermark.py`.

The detection service is in `service/core.py`, with a command line client in `client.py`. It is the only module that loads the key for the attack experiments.

The three attacks are in `attacks/removal_query.py`, `attacks/forgery_key.py` and `attacks/forgery_query.py`, with shared query handling in `attacks/oracle.py`. The query access attacks never import the detector module, the color function, the key, or the service's clock control, which `tests/test_boundary.py` checks by reading their imports rather than trusting a comment. `run_attacks.py` is the experiment driver that sets up each run, resets service state between configurations, and writes every result under `results`.

`data/passages.json` holds the 315 passages with their role, split, length group, book and forgery selection. `data/sources.csv` lists the sources.

`results/` holds every output from both milestones. It has the Milestone 1 calibration variants and thresholds, `settings_frozen.json`, the evaluation CSV and JSON files with each original and each edited version, the quality review files, and the three Milestone 2 attack result files, `attack1_removal_query.json`, `attack2_key_forgery.json` and `attack3_query_forgery.json`.

A reviewer who did not write the substitutions completed `results/review_sheet_blinded.csv`. The file `results/review_sheet_key_DO_NOT_SHARE.csv` maps its items to passage IDs, and `results/review_independent.csv` holds the answers by passage.

## Data sources

The texts are public domain Project Gutenberg books, taken from the NLTK `gutenberg` corpus, which Bird, Klein and Loper describe in their 2009 book on natural language processing with Python. Download:

https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/gutenberg.zip

The calibration books are three Austen novels, Melville, Carroll and Bryant. The evaluation books are three Chesterton books, Edgeworth and Burgess. Each book is in exactly one set. The raw text is not committed, so use the download step above.

## Contribution statement
Sole author: Lamir Thompson

I did all of the work: word rules and detector, data collection and split, watermarker, calibration and evaluation, threat model, and report. The location of this README is on the repo for this project.