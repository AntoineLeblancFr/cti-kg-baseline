"""Share of chunks refused by the model, per model and configuration (no API call).

  poetry run python -m ctikg.refusals
"""
import glob
import json
import os
from collections import Counter

from . import config as C


def main():
    rows = []
    for rd in sorted(glob.glob(os.path.join(C.RESULTS_DIR, "*", "*", "*", "run0"))):
        bench, model, system = rd.split(os.sep)[-4:-1]
        n = ref = docs_with = 0
        cats = Counter()
        for f in glob.glob(os.path.join(rd, "*.json")):
            g = json.load(open(f, encoding="utf-8"))
            chunks = g.get("chunks", [])
            r = [c for c in chunks if str(c.get("parse_error") or "").startswith("refusal")
                 or (c.get("raw") == "" and str(c.get("parse_error")) == "empty answer" and model.startswith("claude"))]
            for c in r:
                cats[str(c.get("parse_error") or "refusal: (before categories were logged)").split(": ", 1)[-1]] += 1
            n, ref, docs_with = n + len(chunks), ref + len(r), docs_with + (1 if r else 0)
        if n:
            rows.append((bench, model, system, n, ref, docs_with, dict(cats)))
    print("| benchmark | model | system | chunks | refused | % | reports with a refusal | categories |")
    print("|---|---|---|---|---|---|---|---|")
    for b, m, s, n, r, d, c in rows:
        if r or m.startswith("claude"):
            print(f"| {b} | {m} | {s} | {n} | {r} | {100 * r / n:.0f}% | {d} | {c} |")


if __name__ == "__main__":
    main()
