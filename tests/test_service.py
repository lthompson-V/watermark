import json, subprocess, sys
import pytest
from service.core import DetectionService

TEXT = "the quick brown fox jumps over the lazy dog and then it rests in the warm afternoon sun while the river runs slowly past the old stone bridge near the mill"


@pytest.fixture
def svc(tmp_path):
    s = DetectionService(tmp_path / "s.db", "data/key.hex")
    s.set_sim_time(1000.0)
    toks = {"sub": s.add_account("alice", "submitter"), "aud": s.add_account("auditor1", "auditor"),
            "sub2": s.add_account("bob", "submitter")}
    return s, toks, tmp_path


def test_invalid_credentials(svc):
    s, t, _ = svc
    assert s.handle("nope", "detect", TEXT)["status"] == 401
    assert s.handle(None, "detect", TEXT)["status"] == 401


def test_roles(svc):
    s, t, _ = svc
    assert s.handle(t["sub"], "detect", TEXT)["status"] == 200
    assert s.handle(t["sub"], "logs")["status"] == 403
    assert s.handle(t["aud"], "logs")["status"] == 200


def test_logs_hold_no_text_or_scores(svc):
    s, t, _ = svc
    s.handle(t["sub"], "detect", TEXT)
    logs = s.handle(t["aud"], "logs")["logs"]
    blob = json.dumps(logs)
    assert "quick" not in blob and "green" not in blob and "score" not in blob
    assert logs[-1]["outcome"] == "ok" and logs[-1]["n_words"] > 0


def test_binary_hides_score(svc):
    s, t, _ = svc
    s.set_config(mode="binary")
    r = s.handle(t["sub"], "detect", TEXT)
    assert set(r) == {"status", "decision"}


def test_score_digits(svc):
    s, t, _ = svc
    r = s.handle(t["sub"], "detect", TEXT)
    assert round(r["green_fraction"], 3) == r["green_fraction"]
    s.set_config(digits=1)
    assert round(s.handle(t["sub"], "detect", TEXT)["green_fraction"], 1) == s.handle(t["sub"], "detect", TEXT)["green_fraction"]


def test_input_limits(svc):
    s, t, _ = svc
    assert s.handle(t["sub"], "detect", "too short")["status"] == 400
    assert s.handle(t["sub"], "detect", "")["status"] == 400


def test_rate_limit_persists_across_restart(svc):
    s, t, tmp = svc
    for _ in range(20):
        assert s.handle(t["sub"], "detect", TEXT)["status"] == 200
    s2 = DetectionService(tmp / "s.db", "data/key.hex")          
    r = s2.handle(t["sub"], "detect", TEXT)
    assert r["status"] == 429 and r["retry_after"] > 0
    assert s2.handle(t["sub2"], "detect", TEXT)["status"] == 200   
    s2.advance(61)
    assert s2.handle(t["sub"], "detect", TEXT)["status"] == 200


def test_cli_restart(svc, tmp_path):
    s, t, tmp = svc
    f = tmp / "p.txt"; f.write_text(TEXT)
    for _ in range(20):
        s.handle(t["sub"], "detect", TEXT)
    out = subprocess.run([sys.executable, "client.py", "--db", str(tmp / "s.db"), "detect", "--token", t["sub"], str(f)],
                         capture_output=True, text=True)
    assert json.loads(out.stdout)["status"] == 429