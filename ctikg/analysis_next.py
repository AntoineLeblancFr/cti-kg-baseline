"""Offline analysis of the ChronoCTI runs (no API call).

  poetry run python -m ctikg.analysis_next            # filters table + sample of extra NEXT links

1. Precision filters on predicted NEXT relations, re-scored without new LLM calls:
   - base     : graph as produced by the pipeline
   - tr       : transitive reduction of each document's technique-level NEXT graph (an edge a->b is dropped
                when b is still reachable from a without it)
   - succ1    : at action level, each action keeps only its NEXT successor whose mention is nearest in the text
   - tr+succ1 : both
   OVERLAP / CONCURRENT and the techniques are left unchanged. The filters are generic, fixed before
   looking at the scores (no threshold tuned on the test reports).
2. Diagnostic: text distance (in sentences) between the two actions of correct vs wrong NEXT links.
3. A random sample of predicted NEXT links between two gold techniques that the gold does not relate,
   with their evidence, for manual checking (analysis/next_extra_links_sample.csv).
"""
import csv
import glob
import json
import os
import random
import re
from collections import Counter, defaultdict

from . import config as C
from . import data_chronocti as D
from . import metrics as M
from .prompts import parse_response
from .tasks import ChronoCTITask

RES = os.path.join(C.RESULTS_DIR, "chronocti")
OUT = os.path.join(RES, "analysis")
SENT = re.compile(r"(?<=[.!?])\s+")


def actions_and_next(graph, task):
    """Action-level NEXT links rebuilt from the raw answers: list of dicts with techniques, mentions,
    positions in the chunk and sentence distance."""
    links = []
    for ch in graph["chunks"]:
        parsed, err = parse_response(ch["raw"]) if ch.get("raw") else (None, "no raw")
        if not isinstance(parsed, dict):
            continue
        text = ch["text"]
        acts = {}
        for e in parsed.get("entities", []) or []:
            tid = task.normalise_technique(e.get("type"))
            if tid:
                m = str(e.get("mention") or "")
                pos = text.find(m) if m else -1
                acts[e.get("id")] = {"tid": tid, "mention": m, "pos": pos}
        for r in parsed.get("relations", []) or []:
            if str(r.get("relation_type", "")).upper().strip() != "NEXT":
                continue
            a, b = acts.get(r.get("source")), acts.get(r.get("target"))
            if not a or not b or a["tid"] == b["tid"]:
                continue
            dist = None
            if a["pos"] >= 0 and b["pos"] >= 0:
                lo, hi = sorted((a["pos"], b["pos"]))
                dist = len(SENT.findall(text[lo:hi]))
            links.append({"chunk": ch["chunk"], "src": r.get("source"), "a": a, "b": b, "dist": dist,
                          "text": text})
    return links


def succ1(links):
    """Each source action keeps its nearest NEXT successor (mention distance in characters)."""
    best = {}
    for l in links:
        key = (l["chunk"], l["src"])
        d = abs(l["b"]["pos"] - l["a"]["pos"]) if l["a"]["pos"] >= 0 and l["b"]["pos"] >= 0 else 10 ** 9
        if key not in best or d < best[key][0]:
            best[key] = (d, l)
    return [v[1] for v in best.values()]


def reachable(adj, a, b, skip):
    stack, seen = [a], {a}
    while stack:
        x = stack.pop()
        for y in adj.get(x, ()):
            if (x, y) == skip or y in seen:
                continue
            if y == b:
                return True
            seen.add(y)
            stack.append(y)
    return False


def transitive_reduction(pairs):
    pairs = set(pairs)
    for e in sorted(pairs):
        adj = defaultdict(set)
        for x, y in pairs:
            adj[x].add(y)
        if reachable(adj, e[0], e[1], skip=e):
            pairs.discard(e)
    return pairs


def rebuild(graph, next_pairs):
    edges = [e for e in graph["edges"] if e["label"] != "NEXT"]
    edges += [{"source": a, "target": b, "label": "NEXT"} for a, b in next_pairs]
    return {"nodes": graph["nodes"], "edges": edges}


def main():
    os.makedirs(OUT, exist_ok=True)
    task = ChronoCTITask()
    gold = {d["id"]: d["gold"] for d in D.load_split("eval")}
    common = {r for r in gold if D.published_graph(r) is not None}
    systems = sorted(glob.glob(os.path.join(RES, "*", "ours-*", "run0")))
    filters = ["base", "tr", "succ1", "tr+succ1"]
    rows, dist_counts = [], {"TP": Counter(), "FP": Counter()}
    for rd in systems:
        name = f"{rd.split(os.sep)[-2]} [{rd.split(os.sep)[-3]}]"   # system [model]
        counts = {f: {} for f in filters}
        for path in glob.glob(os.path.join(rd, "*.json")):
            g = json.load(open(path, encoding="utf-8"))
            d = g["doc"]
            if d not in common:
                continue
            links = actions_and_next(g, task)
            base = {(e["source"], e["target"]) for e in g["edges"] if e["label"] == "NEXT"}
            s1 = {(l["a"]["tid"], l["b"]["tid"]) for l in succ1(links)}
            variants = {"base": base, "tr": transitive_reduction(base), "succ1": s1,
                        "tr+succ1": transitive_reduction(s1)}
            for f, pairs in variants.items():
                counts[f][d] = M.chronocti_counts(rebuild(g, pairs), gold[d])
            if name == f"ours-fewshot-semantic [{C.MODEL}]":   # Flash-Lite, as in the paper
                gn = {(a, b) for a, b, lab in gold[d]["edges"] if lab == "NEXT"}
                for l in links:
                    if l["dist"] is not None:
                        k = "TP" if (l["a"]["tid"], l["b"]["tid"]) in gn else "FP"
                        dist_counts[k][min(l["dist"], 4)] += 1
        for f in filters:
            s = M.chronocti_summary(counts[f])
            rows.append((name, f, s))
    pub = M.chronocti_summary({r: M.chronocti_counts(D.published_graph(r), gold[r]) for r in common})
    lines = ["| system | filter | NEXT P | NEXT R | NEXT F1 | NEXT+ F1 | macro-3 F1 | labelled F1 | unlabelled F1 |",
             "|---|---|---|---|---|---|---|---|---|"]
    fmt = lambda s: (f"| {s['NEXT']['P']:.3f} | {s['NEXT']['R']:.3f} | {s['NEXT']['F1']:.3f} | {s['NEXT+']['F1']:.3f} "
                     f"| {s['macro3']['F1']:.3f} | {s['labelled']['F1']:.3f} [{s['labelled']['F1_lo']:.2f}, "
                     f"{s['labelled']['F1_hi']:.2f}] | {s['unlabelled']['F1']:.3f} |")
    lines.append("| ChronoCTI (published) | - " + fmt(pub))
    for name, f, s in rows:
        lines.append(f"| {name} | {f} " + fmt(s))
    table = "\n".join(lines)
    print(table)
    tot = {k: sum(v.values()) for k, v in dist_counts.items()}
    dist_txt = f"\nSentence distance between the two actions of action-level NEXT links (ours-fewshot-semantic, {C.MODEL}, run0):\n"
    for k in ("TP", "FP"):
        dist_txt += f"  {k}: " + ", ".join(f"{'4+' if i == 4 else i}: {dist_counts[k][i] / max(tot[k], 1):.0%}"
                                          for i in range(5)) + f"  (n={tot[k]})\n"
    print(dist_txt)
    with open(os.path.join(OUT, "next_filters.md"), "w", encoding="utf-8") as f:
        f.write("18 reports common with the published ChronoCTI graphs, run0.\n\n" + table + "\n" + dist_txt)

    # ---------------- sample of extra NEXT links for manual checking
    rd = os.path.join(RES, C.MODEL, "ours-fewshot-semantic", "run0")   # Flash-Lite, as in the paper
    cands = []
    for path in sorted(glob.glob(os.path.join(rd, "*.json"))):
        g = json.load(open(path, encoding="utf-8"))
        d = g["doc"]
        if d not in common:
            continue
        rel = {frozenset(e[:2]) for e in gold[d]["edges"]}
        nodes = gold[d]["nodes"]
        seen = set()
        for l in actions_and_next(g, task):
            a, b = l["a"]["tid"], l["b"]["tid"]
            if a in nodes and b in nodes and frozenset((a, b)) not in rel and (a, b) not in seen:
                seen.add((a, b))
                cands.append({"doc": d, "source": a, "target": b, "source_mention": l["a"]["mention"],
                              "target_mention": l["b"]["mention"], "sentence_distance": l["dist"],
                              "chunk": l["chunk"], "chunk_text": " ".join(l["text"].split())})
    random.Random(C.SEED).shuffle(cands)
    sample = cands[:50]
    names = {t["id"]: t["name"] for t in D.load_techniques()}
    with open(os.path.join(OUT, "next_extra_links_sample.json"), "w", encoding="utf-8") as f:
        json.dump(sample, f, indent=1, ensure_ascii=False)
    print(f"{len(cands)} distinct extra NEXT links between gold techniques; sample of {len(sample)} written. "
          f"Technique names: {len(names)}")


if __name__ == "__main__":
    main()
