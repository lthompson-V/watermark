import argparse
import json
import sys

from service.core import DetectionService


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--key", default="data/key.hex")
    sub = ap.add_subparsers(dest="action", required=True)
    d = sub.add_parser("detect"); d.add_argument("--token", required=True); d.add_argument("file")
    g = sub.add_parser("logs"); g.add_argument("--token", required=True)
    a = ap.parse_args(argv)
    svc = DetectionService(a.db, a.key)
    text = open(a.file, encoding="utf-8").read() if a.action == "detect" else None
    r = svc.handle(a.token, a.action, text)
    print(json.dumps(r))
    return 0 if r["status"] == 200 else 1


if __name__ == "__main__":
    sys.exit(main())