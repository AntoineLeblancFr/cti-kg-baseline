"""Score every system found in results/<benchmark>/ and write summary tables.

  poetry run python -m ctikg.evaluate --benchmark chronocti
  poetry run python -m ctikg.evaluate --benchmark ctinexus --judge          # + LLM-judge protocol
  poetry run python -m ctikg.evaluate --benchmark ctinexus --implicit       # gold = explicit + implicit triples
  poetry run python -m ctikg.evaluate --benchmark ctinexus --tactic         # TACTIC-KG's protocol and TEST0 gold

ChronoCTI: the published ChronoCTI graphs (GEXF, 18 of the 21 eval reports) are added as the system
"chronocti-published". Two tables: all eval reports a system has, and the 18 reports common to all
systems (the head-to-head comparison).
Each cell: mean over runs (and std when runs > 1); [lo, hi] is a 95% bootstrap interval over documents,
computed on the counts pooled over runs.
"""
import argparse
import glob
import json
import os

import numpy as np

from . import config as C
from . import data_chronocti, data_ctinexus, metrics as M

CHRONO_COLS = [("nodes", "F1"), ("NEXT", "P"), ("NEXT", "R"), ("NEXT", "F1"), ("OVERLAP", "F1"),
               ("CONCURRENT", "F1"), ("macro3", "F1"), ("labelled", "F1"), ("unlabelled", "F1"), ("NEXT+", "F1")]
NEXUS_COLS = [("triples", "P"), ("triples", "R"), ("triples", "F1"), ("pairs", "F1"), ("typed", "F1"),
              ("entities", "F1"), ("judge", "P"), ("judge", "R"), ("judge", "F1")]


ONLY = []   # --only filters (substrings of "<system> [<model>]")


def find_systems(benchmark):
    """{system label: {run name: {doc: prediction}}}"""
    systems = {}
    for sysdir in sorted(glob.glob(os.path.join(C.RESULTS_DIR, benchmark, "*", "*"))):
        if not os.path.isdir(sysdir):
            continue
        model, name = sysdir.split(os.sep)[-2:]
        if ONLY and not any(o in f"{name} [{model}]" for o in ONLY):
            continue
        runs = {}
        for rd in sorted(glob.glob(os.path.join(sysdir, "run*"))):
            preds = {}
            for f in glob.glob(os.path.join(rd, "*.json")):
                with open(f, encoding="utf-8") as fh:
                    preds[os.path.splitext(os.path.basename(f))[0]] = json.load(fh)
            if preds:
                runs[os.path.basename(rd)] = preds
        if runs:
            systems[f"{name} [{model}]"] = runs
    return systems


def summarise(per_run_counts, metric_fn, cols):
    """per_run_counts: {run: {doc: counts}} -> {(metric, field): (mean, std)} plus pooled CI."""
    sums = {run: metric_fn(c) for run, c in per_run_counts.items()}
    pooled = {}
    for run, c in per_run_counts.items():
        for d, cnt in c.items():
            for k, v in cnt.items():
                pooled.setdefault(d, {}).setdefault(k, np.zeros(3))
                pooled[d][k] = pooled[d][k] + np.array(v)
    ci = M.aggregate({d: {k: tuple(v) for k, v in m.items()} for d, m in pooled.items()})
    row = {}
    for k, fld in cols:
        vals = [s[k][fld] for s in sums.values() if k in s and fld in s[k]]
        if not vals:
            continue
        row[(k, fld)] = (float(np.mean(vals)), float(np.std(vals)) if len(vals) > 1 else None)
        if fld == "F1" and k in ci:
            row[(k, "CI")] = (ci[k]["F1_lo"], ci[k]["F1_hi"])
    return row


def table(rows, cols, title):
    head = "| system | docs | runs | " + " | ".join(f"{k} {f}" for k, f in cols) + " |"
    lines = [f"### {title}", "", head, "|" + "---|" * (len(cols) + 3)]
    for name, (n_docs, n_runs, row) in rows.items():
        cells = []
        for k, f in cols:
            if (k, f) not in row:
                cells.append("-")
                continue
            m, s = row[(k, f)]
            cell = f"{m:.3f}" + (f" ±{s:.3f}" if s else "")
            if (k, "CI") in row and f == "F1":
                lo, hi = row[(k, "CI")]
                cell += f" [{lo:.2f}, {hi:.2f}]"
            cells.append(cell)
        lines.append(f"| {name} | {n_docs} | {n_runs} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def eval_chronocti(split="eval"):
    gold = {d["id"]: d["gold"] for d in data_chronocti.load_split(split)}
    systems = find_systems("chronocti" if split == "eval" else f"chronocti-{split}")
    published = {r: g for r in gold if (g := data_chronocti.published_graph(r)) is not None}
    if published:
        systems["chronocti-published [ChronoCTI]"] = {"run0": published}
    else:
        print(f"(no published ChronoCTI graph for the {split} reports: ChronoCTI was trained on them)")
    common = set(published)
    for runs in systems.values():
        for preds in runs.values():
            common &= set(preds)
    out = []
    tables = [(f"all {split} reports of each system", None)]
    if published:
        tables.append((f"{len(common)} reports common to all systems", common))
    for label, subset in tables:
        rows = {}
        for name, runs in systems.items():
            counts = {run: {d: M.chronocti_counts(p, gold[d]) for d, p in preds.items()
                            if d in gold and (subset is None or d in subset)} for run, preds in runs.items()}
            n_docs = len(next(iter(counts.values())))
            rows[name] = (n_docs, len(runs), summarise(counts, M.chronocti_summary, CHRONO_COLS))
        out.append(table(rows, CHRONO_COLS, f"ChronoCTI, {label}"))
    g_edges = sum(len(g["edges"]) for g in gold.values())
    out.append(f"\nGold: {len(gold)} {split} reports, {sum(len(g['nodes']) for g in gold.values())} technique nodes, "
               f"{g_edges} labelled pairs. Published ChronoCTI graphs for {len(published)} reports.")
    return "\n\n".join(out)


def eval_ctinexus(judge=False, implicit=False, offline=False, judge_model=None, judge_provider=None):
    docs = {d["id"]: d for d in data_ctinexus.load_split("test")}
    sim = M_sim(offline)
    llm = None
    if judge:
        from .llm import LLM
        llm = LLM(provider=judge_provider, model=judge_model)
    rows = {}
    for name, runs in find_systems("ctinexus").items():
        counts = {}
        for run, preds in runs.items():
            counts[run] = {}
            for d, p in preds.items():
                if d not in docs:
                    continue
                c = M.ctinexus_counts(p.get("triples", []), docs[d], sim, implicit)
                if llm:
                    c.update(M.judge_counts(p.get("triples", []), docs[d], llm, implicit))
                counts[run][d] = c
        n_docs = len(next(iter(counts.values())))
        rows[name] = (n_docs, len(runs), summarise(counts, lambda c: M.aggregate(c, bootstrap=0), NEXUS_COLS))
    gold_kind = "explicit + implicit" if implicit else "explicit"
    note = (f"\nGold: {len(docs)} test reports, {sum(len(d['gold_triplets']) for d in docs.values())} explicit "
            f"triples ({gold_kind} used). Soft match: {sim.backend}, tau_entity={C.MATCH_TAU_ENTITY}, "
            f"tau_relation={C.MATCH_TAU_RELATION}." + (f" LLM judge: {llm.model}." if judge else " LLM judge: not run (--judge)."))
    return table(rows, NEXUS_COLS, f"CTINexus test split ({gold_kind} gold)") + "\n" + note


# published TEST0 results of TACTIC-KG (Bouchiha et al., ESORICS 2026, Table 2), mean of 3 runs, in %
TACTIC_PUBLISHED = [("CTINexus + DeepSeek-V3.1 (671B)", 74, 56), ("CTINexus + Devstral-2 (123B)", 73, 60),
                    ("TACTIC-KG Ministral-3-3B + LoRA", 73, 62), ("TACTIC-KG Ministral-3-8B + LoRA", 77, 62)]
TACTIC_COLS = ["P", "R", "F1", "GraphSim"]


def eval_tactic(gold_kind="tactic", encoder=None, threshold=None, canonical=False, offline=False):
    """TACTIC-KG protocol on the CTINexus test reports. Their averaging: per-document P/R/F1/GraphSim,
    mean over documents (then mean over runs). Micro F1 with a bootstrap CI added for comparison."""
    encoder = encoder or M.TACTIC_ENCODER
    threshold = M.TACTIC_THRESHOLD if threshold is None else threshold
    if gold_kind == "tactic":
        gold = data_ctinexus.load_tactic_test0()
        if gold is None:
            raise SystemExit(f"TACTIC-KG's TEST0 not found under {data_ctinexus.TACTIC_DIR}/data; use --tactic-gold explicit")
    else:
        gold = {d["id"]: d["gold_triplets"] for d in data_ctinexus.load_split("test")}
    from .text_utils import Similarity
    sim = Similarity(encoder, offline=offline)
    if sim.model is None and not offline:
        raise SystemExit(f"[STOP] encoder {encoder} could not be loaded (see above); the TACTIC-KG protocol needs it. "
                         "Check the network access to huggingface.co, or use --offline for a difflib dry run.")
    systems = find_systems("ctinexus")
    scored = {}
    for name, runs in systems.items():
        scored[name] = {run: {d: M.tactic_scores(p.get("triples", []), gold[d], sim, threshold, canonical)
                              for d, p in preds.items() if d in gold} for run, preds in runs.items()}
    common = set(gold)
    for runs in scored.values():
        for docs in runs.values():
            common &= set(docs)

    def rows_for(subset):
        head = "| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |"
        lines = [head, "|---|---|---|---|---|---|---|---|"]
        for name, runs in scored.items():
            per_run = []
            pooled = {}
            for run, docs in runs.items():
                ds = [d for d in docs if subset is None or d in subset]
                if not ds:
                    continue
                per_run.append({k: float(np.mean([docs[d]["doc"][k] for d in ds])) for k in TACTIC_COLS})
                for d in ds:
                    pooled.setdefault(d, np.zeros(3))
                    pooled[d] = pooled[d] + np.array(docs[d]["tactic"])
            if not per_run:
                continue
            cells = []
            for k in TACTIC_COLS:
                vals = [r[k] for r in per_run]
                cells.append(f"{100 * np.mean(vals):.1f}" + (f" ±{100 * np.std(vals):.1f}" if len(vals) > 1 else ""))
            agg = M.aggregate({d: {"t": tuple(v)} for d, v in pooled.items()})["t"]
            cells.append(f"{100 * agg['F1']:.1f} [{100 * agg['F1_lo']:.0f}, {100 * agg['F1_hi']:.0f}]")
            lines.append(f"| {name} | {len(pooled)} | {len(per_run)} | " + " | ".join(cells) + " |")
        return "\n".join(lines)

    g_name = "TACTIC-KG TEST0 gold" if gold_kind == "tactic" else "CTINexus explicit gold"
    out = [f"### TACTIC-KG protocol, {g_name}, all reports of each system", "", rows_for(None)]
    if len(common) < len(gold):
        out += ["", f"### TACTIC-KG protocol, {g_name}, the {len(common)} reports common to all systems", "",
                rows_for(common)]
    out += ["", "Published on TEST0 (TACTIC-KG, Table 2; F1 / GraphSim, %): "
            + "; ".join(f"{n} {f} / {g}" for n, f, g in TACTIC_PUBLISHED) + ".",
            f"Gold: {len(gold)} reports, {sum(len(v) for v in gold.values())} triples ({g_name}). "
            f"Encoder: {sim.backend}, threshold {threshold}. Predicted entities: "
            + ("merged entity names" if canonical else "surface mentions") + ". P/R/F1/GraphSim are means of "
            "per-document scores (their averaging); micro F1 pools the counts over documents."]
    return "\n".join(out)


def M_sim(offline):
    from .text_utils import Similarity
    return Similarity(C.MATCH_ENCODER, offline=offline)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--benchmark", required=True, choices=["chronocti", "ctinexus"])
    ap.add_argument("--split", default="eval", choices=["eval", "dev"], help="ChronoCTI: eval (default) or dev")
    ap.add_argument("--judge", action="store_true", help="CTINexus: add the LLM-judge protocol")
    ap.add_argument("--judge-model", help="judge model (default: config.MODEL); a model from another family "
                                          "avoids the judge favouring outputs of its own family")
    ap.add_argument("--judge-provider", choices=["gemini", "claude"], help="provider of --judge-model")
    ap.add_argument("--implicit", action="store_true", help="CTINexus: include the implicit gold triples")
    ap.add_argument("--tactic", action="store_true", help="CTINexus: TACTIC-KG's protocol (whole-triple embedding, "
                                                         "Hungarian alignment, macro P/R/F1, GraphSim)")
    ap.add_argument("--tactic-gold", default="tactic", choices=["tactic", "explicit"],
                    help="with --tactic: TACTIC-KG's TEST0 gold (default) or the CTINexus explicit gold")
    ap.add_argument("--tactic-encoder", help=f"with --tactic: encoder (default {M.TACTIC_ENCODER}; the paper "
                                             "text names sentence-transformers/all-mpnet-base-v2)")
    ap.add_argument("--tactic-threshold", type=float, help=f"with --tactic: threshold (default {M.TACTIC_THRESHOLD})")
    ap.add_argument("--tactic-canonical", action="store_true", help="with --tactic: merged entity names instead of surface mentions")
    ap.add_argument("--offline", action="store_true", help="difflib instead of the sentence encoder")
    ap.add_argument("--only", help="comma-separated substrings: keep only matching systems, e.g. gemini,ctinexus")
    a = ap.parse_args(argv)
    if a.only:
        ONLY.extend(s.strip() for s in a.only.split(","))
    if a.benchmark == "ctinexus" and a.tactic:
        text = eval_tactic(a.tactic_gold, a.tactic_encoder, a.tactic_threshold, a.tactic_canonical, a.offline)
    elif a.benchmark == "chronocti":
        text = eval_chronocti(a.split)
    else:
        text = eval_ctinexus(a.judge, a.implicit, a.offline, a.judge_model, a.judge_provider)
    print(text)
    key = a.benchmark if a.split == "eval" else f"{a.benchmark}-{a.split}"
    name = "summary.md" if not a.judge_model else f"summary_judge-{a.judge_model}.md"
    if a.benchmark == "ctinexus" and a.tactic:
        enc = (a.tactic_encoder or M.TACTIC_ENCODER).split("/")[-1]
        name = f"summary_tactic-{a.tactic_gold}-{enc}" + ("-canonical" if a.tactic_canonical else "") + ".md"
    path = os.path.join(C.RESULTS_DIR, key, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\n-> {path}")


if __name__ == "__main__":
    main()
