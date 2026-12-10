"""Offline analyses asked by the AINA 2027 reviewer (no API call: judge answers read from the cache only).

  python3 -m ctikg.analysis_reviewer      ->  results/analysis_reviewer.md

1. Refusals per configuration, and CoT vs few-shot on ChronoCTI restricted to the reports on which the
   CoT run had no refused chunk (paired bootstrap on labelled F1 and macro-F1).
2. CTINexus, LLM judge: ours vs CTINexus(+LP) per model on the reports both processed, with triples per
   report and judge P/R (extraction volume), and CoT vs few-shot.
3. Cost: LLM calls per report and prompt size of our pipeline (characters / 4 ~ tokens).
4. Degree-15 pruning on CTINexus: can it fire, and which nodes did the cleaner remove?
"""
import json
import os
import random
from collections import Counter

import numpy as np

from . import config as C
from . import data_chronocti, data_ctinexus
from . import metrics as M
from .evaluate import find_systems

OUT = os.path.join(C.RESULTS_DIR, "analysis_reviewer.md")


def refused(chunk, model):
    e = str(chunk.get("parse_error") or "")
    return e.startswith("refusal") or (chunk.get("raw") == "" and e == "empty answer" and model.startswith("claude"))


def paired(per_a, per_b, docs, key, n=C.BOOTSTRAP_SAMPLES, seed=C.SEED):
    """pooled F1(a) - F1(b) over docs, 95% CI and two-sided bootstrap p."""
    def f1(per, ds, k):
        return M.prf(*np.sum([per[d][k] for d in ds], 0))[2]

    def macro(per, ds):
        return np.mean([f1(per, ds, k) for k in ("NEXT", "OVERLAP", "CONCURRENT")])

    fn = (lambda per, ds: macro(per, ds)) if key == "macro3" else (lambda per, ds: f1(per, ds, key))
    obs = fn(per_a, docs) - fn(per_b, docs)
    rng = random.Random(seed)
    s = []
    for _ in range(n):
        ds = [rng.choice(docs) for _ in docs]
        s.append(fn(per_a, ds) - fn(per_b, ds))
    s = np.sort(s)
    p = min(1.0, 2 * min((s <= 0).mean(), (s >= 0).mean()))
    return fn(per_a, docs), fn(per_b, docs), obs, s[int(0.025 * n)], s[int(0.975 * n) - 1], p


def fmt(t):
    a, b, d, lo, hi, p = t
    return f"{a:.3f} | {b:.3f} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | {p:.3f}"


def chrono_section():
    gold = {d["id"]: d["gold"] for d in data_chronocti.load_split("eval")}
    systems = find_systems("chronocti")
    out = ["## 1. ChronoCTI: refusals and CoT vs few-shot without refusals", "",
           "| model | chunking | CoT chunks refused | reports with a refusal | reports kept | metric | CoT | few-shot | "
           "CoT − few-shot [95% CI] | p |", "|---|---|---|---|---|---|---|---|---|---|"]
    for model in ("claude-opus-5-5", "claude-haiku-5-5", "gemini-3.1-flash-lite", "gemini-4-neon"):
        for ch in ("semantic", "none", "fixed"):
            cot, few = systems.get(f"ours-cot-{ch} [{model}]"), systems.get(f"ours-fewshot-{ch} [{model}]")
            if not cot or not few:
                continue
            cg, fg = cot["run0"], few["run0"]
            n = r = 0
            bad = set()
            for d, g in cg.items():
                rr = sum(refused(c, model) for c in g.get("chunks", []))
                n, r = n + len(g.get("chunks", [])), r + rr
                if rr:
                    bad.add(d)
            pa = {d: M.chronocti_counts(cg[d], gold[d]) for d in cg if d in gold}
            pb = {d: M.chronocti_counts(fg[d], gold[d]) for d in fg if d in gold}
            for label, docs in (("all", sorted(set(pa) & set(pb))), ("no refusal", sorted((set(pa) & set(pb)) - bad))):
                if not docs:
                    continue
                for key in ("labelled", "macro3"):
                    out.append(f"| {model} | {ch} | {r}/{n} ({100 * r / max(n, 1):.0f}%) | {len(bad)} | "
                               f"{label}: {len(docs)} | {key} | {fmt(paired(pa, pb, docs, key))} |")
    return out


def _cached(llm, prompt):
    path = os.path.join(llm.cache_dir, llm._key(prompt, 0) + ".json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)["text"]


def judge_doc(triples, doc, judge):
    n_gold = len(doc["gold_triplets"])
    prompt = M.judge_prompt(triples, doc)
    if prompt is None:
        return (0, len(triples), n_gold)
    raw = _cached(judge, prompt)
    if raw is None:
        return None
    tp = len(M.judge_pairs(raw, n_gold, len(triples), doc["id"]))
    return (tp, len(triples) - tp, n_gold - tp)


def nexus_section():
    from .llm import LLM
    docs = {d["id"]: d for d in data_ctinexus.load_split("test")}
    judge = LLM(provider="claude", model="claude-opus-5-5")
    systems = find_systems("ctinexus")
    per, missing = {}, 0
    for name, runs in systems.items():
        per[name] = {}
        for d, g in runs["run0"].items():
            if d not in docs:
                continue
            c = judge_doc(g.get("triples", []), docs[d], judge)
            if c is None:
                missing += 1
                continue
            per[name][d] = {"judge": c, "n": len(g.get("triples", []))}
    out = ["", "## 2. CTINexus, LLM judge (Claude Opus 5.5), run0 of each system", "",
           "| model | system | reports | triples/report | judge P | judge R | judge F1 |", "|---|---|---|---|---|---|---|"]
    for name in sorted(per):
        ds = sorted(per[name])
        if not ds:
            continue
        tp, fp, fn = np.sum([per[name][d]["judge"] for d in ds], 0)
        p, r, f = M.prf(tp, fp, fn)
        out.append(f"| {name.split(' [')[1][:-1]} | {name.split(' [')[0]} | {len(ds)} | "
                   f"{np.mean([per[name][d]['n'] for d in ds]):.1f} | {p:.3f} | {r:.3f} | {f:.3f} |")
    out += ["", "Paired (pooled judge F1, reports processed by both):", "",
            "| model | a | b | reports | a | b | a − b [95% CI] | p |", "|---|---|---|---|---|---|---|---|"]
    models = sorted({n.split(" [")[1][:-1] for n in per})
    for m in models:
        for a, b in (("ours-fewshot-none", "ctinexus-IE+ET+EA+LP"), ("ours-cot-none", "ctinexus-IE+ET+EA+LP"),
                     ("ours-cot-none", "ours-fewshot-none")):
            A, B = per.get(f"{a} [{m}]"), per.get(f"{b} [{m}]")
            if not A or not B:
                continue
            ds = sorted(set(A) & set(B))
            pa = {d: {"judge": A[d]["judge"]} for d in ds}
            pb = {d: {"judge": B[d]["judge"]} for d in ds}
            out.append(f"| {m} | {a} | {b} | {len(ds)} | {fmt(paired(pa, pb, ds, 'judge'))} |")
    # Table 1: CTINexus with Flash-Lite was run three times; its counts are pooled over the runs
    out += ["", "Paired, CTINexus counts pooled over all its runs (Table 1):", "",
            "| model | runs | reports | ours | CTINexus | ours − CTINexus [95% CI] | p |", "|---|---|---|---|---|---|---|"]
    for m in models:
        A, runs = per.get(f"ours-fewshot-none [{m}]"), systems.get(f"ctinexus-IE+ET+EA+LP [{m}]", {})
        if not A or len(runs) < 2:
            continue
        ds = sorted(d for d in A if all(d in r for r in runs.values()))
        pb = {d: {"judge": tuple(np.sum([judge_doc(runs[r][d].get("triples", []), docs[d], judge) for r in sorted(runs)], 0))}
              for d in ds}
        pa = {d: {"judge": A[d]["judge"]} for d in ds}
        out.append(f"| {m} | {len(runs)} | {len(ds)} | {fmt(paired(pa, pb, ds, 'judge'))} |")
    # second judge (Gemini 3.1 Flash-Lite) on the Flash-Lite runs, first run of each system
    second = LLM(provider="gemini", model="gemini-3.1-flash-lite")
    m = "gemini-3.1-flash-lite"
    A, B = systems.get(f"ours-fewshot-none [{m}]"), systems.get(f"ctinexus-IE+ET+EA+LP [{m}]")
    if A and B:
        pa, pb = {}, {}
        for d in docs:
            a, b = judge_doc(A["run0"][d]["triples"], docs[d], second), judge_doc(B["run0"][d]["triples"], docs[d], second)
            if a is not None and b is not None:
                pa[d], pb[d] = {"judge": a}, {"judge": b}
        if pa:
            out += ["", "Second judge (Gemini 3.1 Flash-Lite), Flash-Lite runs, first run of each system:", "",
                    "| reports | ours | CTINexus | ours − CTINexus [95% CI] | p |", "|---|---|---|---|---|",
                    f"| {len(pa)} | {fmt(paired(pa, pb, sorted(pa), 'judge'))} |"]
    out.append(f"\nJudge answers missing from the cache (skipped): {missing} system-report pairs.")
    return out


def cost_section():
    from .prompts import build_prompt
    from .tasks import make_task
    out = ["", "## 3. Our pipeline: LLM calls per report and prompt size (run0, few-shot)", "",
           "| benchmark | model | system | reports | calls/report (mean, min–max) | prompt chars/call (mean) | "
           "≈ input tokens/report | answer chars/call (mean) |", "|---|---|---|---|---|---|---|---|"]
    tasks = {"chronocti": make_task("chronocti"), "ctinexus": make_task("ctinexus", offline=True)}
    for bench in ("chronocti", "ctinexus"):
        docs = {d["id"]: d for d in (data_chronocti.load_split("eval") if bench == "chronocti"
                                     else data_ctinexus.load_split("test"))}
        for name, runs in sorted(find_systems(bench).items()):
            if not name.startswith("ours-") or "oracle" in name or "-p2" in name:
                continue
            if "gemini-3.1-flash-lite" not in name and "opus" not in name:
                continue
            g = runs["run0"]
            calls, pch, ach = [], [], []
            strategy = "cot" if "-cot-" in name else "fewshot"
            for d, gr in g.items():
                calls.append(len(gr.get("chunks", [])))
                for c in gr.get("chunks", []):
                    pch.append(len(build_prompt(tasks[bench], c["text"], c["chunk"], strategy, doc=docs.get(d))))
                    ach.append(len(c.get("raw") or ""))
            out.append(f"| {bench} | {name.split(' [')[1][:-1]} | {name.split(' [')[0]} | {len(calls)} | "
                       f"{np.mean(calls):.1f} ({min(calls)}–{max(calls)}) | {np.mean(pch):,.0f} | "
                       f"{np.mean(calls) * np.mean(pch) / 4:,.0f} | {np.mean(ach):,.0f} |")
    return out


def pruning_section():
    out = ["", "## 4. CTINexus: can the degree-15 pruning fire? (relations returned per report before merging)", "",
           "| model | system | reports | relations/report (mean) | max | reports with ≥ 16 relations | "
           "max node degree, exact-name merge | removed by cleaner (degree > 15 or isolated) |",
           "|---|---|---|---|---|---|---|---|"]
    for name, runs in sorted(find_systems("ctinexus").items()):
        if not name.startswith("ours-"):
            continue
        rels, maxdeg, removed = [], 0, 0
        for d, gr in runs["run0"].items():
            n, deg = 0, Counter()
            for c in gr.get("chunks", []):
                try:
                    parsed = json.loads(c["raw"][c["raw"].find("{"):c["raw"].rfind("}") + 1]) if c.get("raw") else {}
                except Exception:
                    parsed = {}
                ents = {e.get("id"): (str(e.get("type")), str(e.get("mention") or "").lower())
                        for e in parsed.get("entities", []) or [] if isinstance(e, dict)}
                for r in parsed.get("relations", []) or []:
                    if not isinstance(r, dict):
                        continue
                    a, b = ents.get(r.get("source")), ents.get(r.get("target"))
                    if a and b:
                        n += 1
                        deg[a] += 1
                        deg[b] += 1
            rels.append(n)
            maxdeg = max([maxdeg] + list(deg.values()))
            removed += gr.get("merge_stats", {}).get("removed_by_cleaner", 0)
        out.append(f"| {name.split(' [')[1][:-1]} | {name.split(' [')[0]} | {len(rels)} | {np.mean(rels):.1f} | "
                   f"{max(rels)} | {sum(x >= 16 for x in rels)} | {maxdeg} | {removed} |")
    return out


def pruning_detail_section():
    """Which nodes the cleaner removed: the merge is re-run without the cleaner (difflib similarity in place
    of ATT&CK-BERT, so no model download); the counts reproduce the recorded number of removed nodes."""
    from .prompts import parse_response
    from .tasks import make_task
    task = make_task("ctinexus", offline=True)
    task.clean = False
    out = ["", "### 4b. Which nodes the cleaner removed (merge re-run without the cleaner, difflib similarity "
           "in place of ATT&CK-BERT)", "",
           "| system | nodes with degree > 15 | isolated nodes | recorded removed |", "|---|---|---|---|"]
    for name, runs in sorted(find_systems("ctinexus").items()):
        if not name.startswith("ours-"):
            continue
        hi = iso = rec = 0
        for d, g in runs["run0"].items():
            parsed = [parse_response(c["raw"])[0] if c.get("raw") else None for c in g.get("chunks", [])]
            m = task.merge(parsed)
            deg = Counter()
            for e in m["edges"]:
                deg[e["source"]] += 1
                deg[e["target"]] += 1
            hi += sum(1 for n in m["nodes"] if deg[n["id"]] > C.CLEANER_MAX_DEGREE)
            iso += sum(1 for n in m["nodes"] if deg[n["id"]] == 0)
            rec += g.get("merge_stats", {}).get("removed_by_cleaner", 0)
        out.append(f"| {name} | {hi} | {iso} | {rec} |")
    return out


def main():
    lines = ["# Offline analyses for the AINA 2027 review", ""]
    for sec in (chrono_section, nexus_section, cost_section, pruning_section, pruning_detail_section):
        try:
            lines += sec()
        except Exception as e:      # one failing section must not hide the others
            lines += ["", f"## {sec.__name__} failed: {type(e).__name__}: {e}"]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("\nwritten", OUT)


if __name__ == "__main__":
    main()
