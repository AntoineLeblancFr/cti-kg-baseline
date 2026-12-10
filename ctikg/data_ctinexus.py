"""CTINexus data: the annotated reports of ctinexus/ctinexus/data/{test,demo,annotation}.

Each file: text, explicit_triplets (subject / relation / object strings), entities (name, type),
implicit_triplets (links the text implies but does not state; gold of CTINexus' link prediction).

Warning: 10 of the 11 test files are also in the demo set (the pool of in-context examples).
`demo_files_without_test()` gives a clean pool; selftest.py prints the overlap.
"""
import json
import os

from . import config as C

DATA = os.path.join(C.CTINEXUS_DIR, "ctinexus", "data")


def load_file(name, split="test"):
    with open(os.path.join(DATA, split, name), encoding="utf-8") as f:
        js = json.load(f)
    types = {e["entity_name"]: e["entity_type"] for e in js.get("entities", [])}
    gold = [(t["subject"], t["relation"], t["object"]) for t in js.get("explicit_triplets", [])]
    implicit = []
    for t in js.get("implicit_triplets", []):
        s, o = t["subject"], t["object"]
        implicit.append((s.get("entity_text", s) if isinstance(s, dict) else s, t["relation"],
                         o.get("entity_text", o) if isinstance(o, dict) else o))
    return {"id": os.path.splitext(name)[0], "text": js["text"], "gold_triplets": gold,
            "gold_implicit": implicit, "gold_types": types}


def load_split(split="test", docs=None):
    names = sorted(f for f in os.listdir(os.path.join(DATA, split)) if f.endswith(".json"))
    if docs:
        names = [n for n in names if os.path.splitext(n)[0] in set(docs)]
    return [load_file(n, split) for n in names]


def demo_files_without_test():
    test = set(os.listdir(os.path.join(DATA, "test")))
    return sorted(f for f in os.listdir(os.path.join(DATA, "demo")) if f.endswith(".json") and f not in test)


def test_demo_overlap():
    test = set(os.listdir(os.path.join(DATA, "test")))
    return sorted(test & set(os.listdir(os.path.join(DATA, "demo"))))


# ------------------------------------------------------------------ TACTIC-KG's TEST0
# TACTIC-KG (Bouchiha et al., ESORICS 2026) evaluates on "TEST0 = the 11 test reports of CTINexus".
# Same texts, but its gold (data/unseen_test_dataset_0.json of their repository, fetched into external/TACTIC-KG by scripts/fetch_external.sh)
# is NOT the CTINexus explicit gold: 164 triples instead of 152 (13 added, 11 of them CTINexus implicit
# triples; 1 explicit triple rewritten). check_tactic_data.py prints the differences.
TACTIC_DIR = C.TACTIC_DIR


def load_tactic_test0():
    """{report id: [(subject, relation, object), ...]} from TACTIC-KG's TEST0, or None if absent."""
    path = os.path.join(TACTIC_DIR, "data", "unseen_test_dataset_0.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        js = json.load(f)
    return {d["source_id"]: [(t["subject"], t["relation"], t["object"]) for t in d["triplets"]] for d in js}
