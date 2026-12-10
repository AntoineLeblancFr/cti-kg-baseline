"""Blind manual check of "extra" NEXT links on ChronoCTI (links the gold does not contain), ours and ChronoCTI's mixed.

  poetry run python -m ctikg.blind_next_check build                      # writes the annotation files
  poetry run python -m ctikg.blind_next_check score FILLED.csv [FILLED2.csv]   # results (+ agreement)

build
  Candidates, on the 18 eval reports that have a published ChronoCTI graph: predicted NEXT links A -> B
  between two techniques of the gold whose pair the gold leaves unrelated.
    - ours:      --system (default gemini-3.1-flash-lite/ours-fewshot-semantic, run0)
    - ChronoCTI: its published graphs
  plus gold NEXT links as controls (their order is known to be stated). Links are shown at technique level
  only, the same way for every source, so the annotator cannot tell where a link comes from. For each
  technique the 2 report sentences closest to its MITRE description (sentence encoder, same for all links)
  are given as a starting point; the full numbered report is in reports_for_check.txt.
  Output in results/chronocti/analysis/blind_check/:
    next_blind_check.csv        the file to annotate (give the same file to each annotator)
    next_blind_check_key.csv    where each link comes from: do not open before annotating
    reports_for_check.txt       the reports, one numbered sentence per line

score
  Joins the filled file(s) with the key; share of links whose order the text supports (explicit or
  implied) per source, with a 95% bootstrap interval; Cohen's kappa when two files are given.
"""
import argparse
import csv
import glob
import json
import os
import random

import numpy as np

from . import config as C
from . import data_chronocti as D

OUT = os.path.join(C.RESULTS_DIR, "chronocti", "analysis", "blind_check")
VERDICTS = ["explicit", "implied", "no", "opposite", "wrong-technique", "unclear"]
SUPPORTED = {"explicit", "implied"}


def _pairs_related(gold):
    return {frozenset(e[:2]) for e in gold["edges"]}


def _extra_next(edges, gold):
    rel, nodes = _pairs_related(gold), set(gold["nodes"])
    out = set()
    for e in edges:
        if e["label"] != "NEXT":
            continue
        a, b = e["source"], e["target"]
        if a != b and a in nodes and b in nodes and frozenset((a, b)) not in rel:
            out.add((a, b))
    return out


def build(a):
    reports = [d["id"] for d in D.load_split("eval")]
    gold = {r: D.gold_graph(r) for r in reports}
    pub = {r: g for r in reports if (g := D.published_graph(r)) is not None}
    run_dir = os.path.join(C.RESULTS_DIR, "chronocti", a.system, "run0")
    ours = {}
    for path in glob.glob(os.path.join(run_dir, "*.json")):
        with open(path, encoding="utf-8") as f:
            g = json.load(f)
        ours[os.path.splitext(os.path.basename(path))[0]] = g
    common = sorted(set(pub) & set(ours))
    cand = {}                                       # (report, a, b) -> set of sources
    for r in common:
        for ab in _extra_next(ours[r]["edges"], gold[r]):
            cand.setdefault((r, *ab), set()).add("ours")
        for ab in _extra_next(pub[r]["edges"], gold[r]):
            cand.setdefault((r, *ab), set()).add("chronocti")
    rng = random.Random(C.SEED)
    pick = []
    for src in ("ours", "chronocti"):
        pool = sorted(k for k, s in cand.items() if src in s and k not in pick)
        rng.shuffle(pool)
        pick += pool[:a.per_system]
    controls = sorted((r, e[0], e[1]) for r in common for e in gold[r]["edges"] if e[2] == "NEXT")
    rng.shuffle(controls)
    controls = [c for c in controls if c not in cand][:a.controls]
    items = [(k, "+".join(sorted(cand[k]))) for k in pick] + [(k, "gold-control") for k in controls]
    rng.shuffle(items)

    names = {t["id"]: t["name"] for t in D.load_techniques()}
    desc = D.load_descriptions()
    sents = {r: D._sentences()[r] for r in common}
    from .text_utils import Similarity
    sim = Similarity(C.MATCH_ENCODER)
    if sim.model is None:
        raise SystemExit("[STOP] sentence encoder not available")

    def evidence(r, t):
        q = f"{names.get(t, t)}. {desc.get(t, '') if isinstance(desc, dict) else ''}"
        s = sents[r]
        sc = sim.matrix([q], s)[0]
        top = sorted(np.argsort(-sc)[:2])
        return " / ".join(f"[s{i + 1}] {s[i]}" for i in top)

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "next_blind_check.csv"), "w", newline="", encoding="utf-8") as f, \
         open(os.path.join(OUT, "next_blind_check_key.csv"), "w", newline="", encoding="utf-8") as fk:
        w, wk = csv.writer(f), csv.writer(fk)
        w.writerow(["id", "report", "technique_A", "technique_B", "question", "evidence_A (hint)",
                    "evidence_B (hint)", "verdict (" + " / ".join(VERDICTS) + ")", "sentences used", "comment"])
        wk.writerow(["id", "source", "report", "A", "B"])
        for i, ((r, x, y), src) in enumerate(items, 1):
            w.writerow([i, r, f"{x} {names.get(x, '')}", f"{y} {names.get(y, '')}",
                        "Does the report state or clearly imply that A happens before B?",
                        evidence(r, x), evidence(r, y), "", "", ""])
            wk.writerow([i, src, r, x, y])
    with open(os.path.join(OUT, "reports_for_check.txt"), "w", encoding="utf-8") as f:
        for r in sorted({k[0] for k, _ in items}):
            f.write(f"===== {r}\n" + "\n".join(f"[s{i}] {t}" for i, t in enumerate(sents[r], 1)) + "\n\n")
    n_src = {s: sum(1 for _, x in items if x == s) for s in {x for _, x in items}}
    print(f"{len(items)} links ({n_src}) from {len(common)} reports, system {a.system}; candidate pool: "
          f"{sum('ours' in s for s in cand.values())} ours, {sum('chronocti' in s for s in cand.values())} ChronoCTI, "
          f"{sum(len(s) == 2 for s in cand.values())} shared.\n-> {OUT}")


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    head = rows[0]
    vi = next(i for i, h in enumerate(head) if h.startswith("verdict"))
    return {int(r[0]): r[vi].strip().lower() for r in rows[1:] if r and r[0].isdigit()}


def _kappa(x, y, cats):
    n = len(x)
    po = sum(a == b for a, b in zip(x, y)) / n
    pe = sum((x.count(c) / n) * (y.count(c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def score(a):
    with open(os.path.join(OUT, "next_blind_check_key.csv"), newline="", encoding="utf-8") as f:
        key = {int(r["id"]): r["source"] for r in csv.DictReader(f)}
    files = [_read(p) for p in a.files]
    for fi, v in enumerate(files, 1):
        bad = sorted({x for x in v.values() if x and x not in VERDICTS})
        empty = sum(1 for x in v.values() if not x)
        print(f"annotator {fi}: {len(v)} rows, {empty} empty" + (f", unknown verdicts {bad}" if bad else ""))
    rng = random.Random(C.SEED)
    print("\n| source | links | supported (explicit + implied) [95% CI] | explicit | no / opposite | wrong technique | unclear |")
    print("|---|---|---|---|---|---|---|")
    for src in sorted(set(key.values())):
        ids = [i for i in key if key[i] == src]
        vals = [v.get(i, "") for v in files for i in ids if v.get(i, "") in VERDICTS]
        if not vals:
            continue
        sup = np.array([x in SUPPORTED for x in vals], dtype=float)
        bs = sorted(np.mean([sup[rng.randrange(len(sup))] for _ in sup]) for _ in range(1000))
        cnt = {c: vals.count(c) for c in VERDICTS}
        print(f"| {src} | {len(ids)} | {100 * sup.mean():.0f}% [{100 * bs[25]:.0f}, {100 * bs[974]:.0f}] | "
              f"{cnt['explicit']} | {cnt['no'] + cnt['opposite']} | {cnt['wrong-technique']} | {cnt['unclear']} |")
    print("\n(pooled over annotators; gold-control rows check that the annotation finds stated orders)")
    if len(files) == 2:
        ids = [i for i in key if files[0].get(i) in VERDICTS and files[1].get(i) in VERDICTS]
        x, y = [files[0][i] for i in ids], [files[1][i] for i in ids]
        kb = _kappa([v in SUPPORTED for v in x], [v in SUPPORTED for v in y], [True, False])
        print(f"\nCohen's kappa on {len(ids)} links: {_kappa(x, y, VERDICTS):.2f} (6 categories), {kb:.2f} (supported vs not)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--system", default="gemini-3.1-flash-lite/ours-fewshot-semantic", help="<model>/<system> under results/chronocti")
    b.add_argument("--per-system", type=int, default=25)
    b.add_argument("--controls", type=int, default=10)
    s = sub.add_parser("score")
    s.add_argument("files", nargs="+")
    a = ap.parse_args(argv)
    build(a) if a.cmd == "build" else score(a)


if __name__ == "__main__":
    main()
