import hashlib
import json
import secrets
import sqlite3
import time
from pathlib import Path

from wm.detector import Colorer, detect
from wm.text import tokenize

ROLES = {"submitter": {"detect"}, "auditor": {"detect", "logs"}}
DEFAULTS = dict(rate_limit=20, window=60.0, rate_enabled=1, mode="score", digits=3,
                min_words=30, max_words=2000, log_limit=50)
SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts(name TEXT PRIMARY KEY, role TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS rl(account TEXT PRIMARY KEY, window_start REAL NOT NULL, count INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, account TEXT, action TEXT,
                                outcome TEXT, rate_status TEXT, n_words INTEGER);
"""


def _h(token):
    return hashlib.sha256(token.encode()).hexdigest()


class DetectionService:
    def __init__(self, db_path, key_path, threshold=0.62):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.key = bytes.fromhex(Path(key_path).read_text().strip())
        self.colorer = Colorer(self.key)
        self.threshold = threshold
        self.hidden = []          
        with self._conn() as c:
            c.executescript(SCHEMA)
            for k, v in DEFAULTS.items():
                c.execute("INSERT OR IGNORE INTO meta VALUES(?,?)", (k, json.dumps(v)))

    def _conn(self):
        c = sqlite3.connect(self.db_path, timeout=10)
        return c

    def get_config(self):
        with self._conn() as c:
            return {k: json.loads(v) for k, v in c.execute("SELECT k, v FROM meta") if k in DEFAULTS}

    def set_config(self, **kw):                      
        with self._conn() as c:
            for k, v in kw.items():
                assert k in DEFAULTS, k
                c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, json.dumps(v)))

    def now(self):
        with self._conn() as c:
            r = c.execute("SELECT v FROM meta WHERE k='sim_now'").fetchone()
        return float(json.loads(r[0])) if r else time.time()

    def set_sim_time(self, t):
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO meta VALUES('sim_now',?)", (json.dumps(t),))

    def advance(self, dt):
        self.set_sim_time(self.now() + dt)

    def add_account(self, name, role):
        assert role in ROLES
        token = secrets.token_hex(16)
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO accounts VALUES(?,?,?)", (name, role, _h(token)))
        return token

    def reset_state(self):
        with self._conn() as c:
            c.execute("DELETE FROM rl"); c.execute("DELETE FROM logs")
        self.hidden = []

    def purge_logs(self, older_than_seconds):
        cutoff = self.now() - older_than_seconds
        with self._conn() as c:
            return c.execute("DELETE FROM logs WHERE ts < ?", (cutoff,)).rowcount

    def poll(self, token, action, text=None, max_wait=3600.0):
        waited, rejections = 0.0, 0
        while True:
            r = self.handle(token, action, text)
            if r["status"] != 429 or waited >= max_wait:
                return r, rejections
            rejections += 1
            wait = min(r["retry_after"] + 0.001, max_wait - waited)
            self.advance(wait)
            waited += wait

    def _log(self, c, ts, account, action, outcome, rate_status, n_words=None):
        c.execute("INSERT INTO logs(ts,account,action,outcome,rate_status,n_words) VALUES(?,?,?,?,?,?)",
                  (ts, account, action, outcome, rate_status, n_words))

    def handle(self, token, action, text=None):
        cfg, now = self.get_config(), self.now()
        with self._conn() as c:
            row = c.execute("SELECT name, role FROM accounts WHERE token_hash=?", (_h(token or ""),)).fetchone()
            if not row:
                self._log(c, now, None, action, "invalid_credential", "n/a")
                return dict(status=401, error="invalid credential")
            name, role = row
            if action not in ROLES[role]:
                self._log(c, now, name, action, "forbidden", "n/a")
                return dict(status=403, error="role %s may not perform %s" % (role, action))
            rate_status = "disabled"
            if cfg["rate_enabled"]:
                r = c.execute("SELECT window_start, count FROM rl WHERE account=?", (name,)).fetchone()
                ws, cnt = (r if r else (now, 0))
                if now - ws >= cfg["window"]:
                    ws, cnt = now, 0
                if cnt >= cfg["rate_limit"]:
                    self._log(c, now, name, action, "rate_limited", "limited")
                    return dict(status=429, error="rate limit", retry_after=round(ws + cfg["window"] - now, 3))
                c.execute("INSERT OR REPLACE INTO rl VALUES(?,?,?)", (name, ws, cnt + 1))
                rate_status = "ok"
            if action == "logs":
                rows = c.execute("SELECT ts,account,action,outcome,rate_status,n_words FROM logs ORDER BY id DESC LIMIT ?",
                                 (cfg["log_limit"],)).fetchall()
                self._log(c, now, name, action, "ok", rate_status)
                return dict(status=200, logs=[dict(ts=a, account=b, action=d, outcome=e, rate_status=f, n_words=g)
                                              for a, b, d, e, f, g in rows])
            n = len(tokenize(text or ""))
            if n < cfg["min_words"] or n > cfg["max_words"]:
                self._log(c, now, name, action, "rejected_input", rate_status, n)
                return dict(status=400, error="input must have %d to %d words" % (cfg["min_words"], cfg["max_words"]))
            d = detect(text, self.key, self.threshold, self.colorer)
            self.hidden.append(dict(account=name, ts=now, green_fraction=d.green_fraction, flagged=d.flagged))
            self._log(c, now, name, action, "ok", rate_status, n)
            resp = dict(status=200, decision=d.flagged)
            if cfg["mode"] == "score":
                resp["green_fraction"] = round(d.green_fraction, cfg["digits"])
            return resp