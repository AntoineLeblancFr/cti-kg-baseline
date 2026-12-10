"""ChronoCTI data: report texts, gold temporal graphs (eval split) and the published ChronoCTI graphs.

Gold: data/chronocti/temporal_relation_dataset.xlsx, columns report, T1, T2, relation, comment,
mask (train / eval). A row with an empty T2 only declares a technique present in the report.
Text: data/chronocti/report_sentences.json, the sentence segmentation ChronoCTI worked on.
Published predictions: data/chronocti/published_graphs/r-*_graph.gexf (18 of the 21 eval reports).
"""
import json
import os
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from functools import lru_cache

from . import config as C

TL = C.CHRONOCTI_DIR
GOLD_XLSX = os.path.join(C.CHRONOCTI_DIR, "temporal_relation_dataset.xlsx")
GEXF_DIR = os.path.join(C.CHRONOCTI_DIR, "published_graphs")


def _tid(value):
    m = re.match(r"\s*(T\d{4})", str(value or ""))
    return m.group(1) if m else None


@lru_cache(maxsize=1)
def load_techniques():
    with open(os.path.join(TL, "selected_techniquesWName.json"), encoding="utf-8") as f:
        return [{"id": t["id"], "name": t["name"]} for t in json.load(f)]


@lru_cache(maxsize=1)
def _sentences():
    with open(os.path.join(TL, "report_sentences.json"), encoding="utf-8") as f:
        by = defaultdict(list)
        for s in json.load(f):
            by[s["report"]].append((s["line"], s["text"].strip()))
    return {r: [t for _, t in sorted(v)] for r, v in by.items()}


def load_report_text(report):
    return " ".join(_sentences()[report])


@lru_cache(maxsize=1)
def _gold_rows():
    import openpyxl
    ws = openpyxl.load_workbook(GOLD_XLSX, read_only=True)["Sheet1"]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h).strip() if h else "" for h in rows[0]]
    idx = {k: head.index(k) for k in ("report", "T1", "T2", "relation", "mask")}
    return [{k: r[i] for k, i in idx.items()} for r in rows[1:] if r[idx["report"]]]


def gold_graph(report):
    """nodes: techniques of the report; edges: set of (a, b, label), (a, b) sorted for symmetric labels."""
    valid = {t["id"] for t in load_techniques()}
    nodes, edges = set(), set()
    for r in _gold_rows():
        if r["report"] != report:
            continue
        a, b, lab = _tid(r["T1"]), _tid(r["T2"]), (r["relation"] or "").strip().upper()
        nodes.update(t for t in (a, b) if t in valid)
        if a in valid and b in valid and a != b and lab in ("NEXT", "OVERLAP", "CONCURRENT"):
            edges.add((a, b, lab) if lab == "NEXT" else (*sorted((a, b)), lab))
    return {"nodes": nodes, "edges": edges}


@lru_cache(maxsize=1)
def load_descriptions():
    with open(os.path.join(C.HERE, "attack_descriptions.json"), encoding="utf-8") as f:
        return json.load(f)["descriptions"]


EXAMPLE_REPORT = "r-dfir-40"   # the worked example of the prompts (train split)
DEV_SIZE = 12


def dev_reports():
    """Development set for prompt changes: 12 train reports (fixed seed), never the worked example,
    each with at least 5 gold relations. The eval split is not used to choose prompts."""
    import random
    train = sorted({r["report"] for r in _gold_rows() if r["mask"] == "train"} - {EXAMPLE_REPORT})
    rich = [r for r in train if len(gold_graph(r)["edges"]) >= 5 and r in _sentences()]
    return sorted(random.Random(C.SEED).sample(rich, DEV_SIZE))


def load_split(split="eval", reports=None):
    if split == "dev":
        names = dev_reports()
        if reports:
            names = [n for n in names if n in set(reports)]
        return [{"id": n, "text": load_report_text(n), "gold": gold_graph(n)} for n in names]
    names = sorted({r["report"] for r in _gold_rows() if r["mask"] == split})
    if reports:
        names = [n for n in names if n in set(reports)]
    return [{"id": n, "text": load_report_text(n), "gold": gold_graph(n)} for n in names]


def published_graph(report):
    """ChronoCTI's own predicted graph (GEXF written by NetworkX), or None when not released."""
    path = os.path.join(GEXF_DIR, f"{report}_graph.gexf")
    if not os.path.exists(path):
        return None
    ns = {"g": "http://www.gexf.net/1.2draft"}
    root = ET.parse(path).getroot()
    attr = {a.get("id"): a.get("title") for a in root.iter("{http://www.gexf.net/1.2draft}attribute")}
    nodes = {n.get("id") for n in root.iterfind(".//g:node", ns)}
    edges = []
    for e in root.iterfind(".//g:edge", ns):
        vals = {attr.get(v.get("for")): v.get("value") for v in e.iterfind(".//g:attvalue", ns)}
        lab = (vals.get("edgeType") or "").upper()
        a, b = e.get("source"), e.get("target")
        if lab == "NEXT":
            edges.append({"source": a, "target": b, "label": lab})
        elif lab in ("OVERLAP", "CONCURRENT"):
            a, b = sorted((a, b))
            edges.append({"source": a, "target": b, "label": lab})
    return {"nodes": [{"id": n} for n in sorted(nodes)], "edges": edges}
