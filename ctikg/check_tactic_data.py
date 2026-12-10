"""Checks on the data released with TACTIC-KG (Bouchiha et al., ESORICS 2026), fetched into external/TACTIC-KG by scripts/fetch_external.sh.

  poetry run python -m ctikg.check_tactic_data

1. TEST0 against the 11 CTINexus test reports: same texts? same gold?
2. Overlap of every TACTIC-KG split (training sets of the four agents, TEST0/1/2) with the CTINexus
   test split, the CTINexus demo pool (where CTINexus' kNN retriever takes its in-context examples)
   and the other TACTIC-KG splits. Reports are identified by source_id, confirmed on the text.
3. For test reports found in a training set: share of their gold triples present verbatim there.

Writes results/ctinexus/analysis/tactic_data.md.
"""
import json
import os

from . import config as C
from . import data_ctinexus as DN

TDATA = os.path.join(DN.TACTIC_DIR, "data")
TRAIN = {"extractor+typer": "train_extraction_typing_dataset.json",
         "extractor+typer (merged, with CTI-HAL)": "train_extraction_typing_dataset_merged.json",
         "verifier": "train_verification_dataset.json",
         "curator": "train_curation_dataset.json"}
TESTS = {"TEST0": "unseen_test_dataset_0.json", "TEST1": "unseen_test_dataset_1.json",
         "TEST2": "unseen_test_dataset_2.json"}


def _load(name):
    with open(os.path.join(TDATA, name), encoding="utf-8") as f:
        return json.load(f)


def _key(text):
    return " ".join(str(text).split())[:300]


def _triples(item):
    out = set()
    for k in ("triplets", "explicit_triplets", "implicit_triplets", "verified_triplets"):
        for t in item.get(k, []) or []:
            s, o = t.get("subject"), t.get("object")
            s = s.get("entity_text", s) if isinstance(s, dict) else s
            o = o.get("entity_text", o) if isinstance(o, dict) else o
            out.add((str(s).lower().strip(), str(t.get("relation")).lower().strip(), str(o).lower().strip()))
    return out


def main():
    lines = ["# TACTIC-KG data checks", ""]
    nx_test = {os.path.splitext(f)[0] for f in os.listdir(os.path.join(DN.DATA, "test")) if f.endswith(".json")}
    nx_demo = {os.path.splitext(f)[0] for f in os.listdir(os.path.join(DN.DATA, "demo")) if f.endswith(".json")}

    # 1. TEST0 vs CTINexus test
    t0 = _load(TESTS["TEST0"])
    docs = {d["id"]: d for d in DN.load_split("test")}
    same_ids = {d["source_id"] for d in t0} == set(docs)
    same_text = sum(_key(d["text"]) == _key(docs[d["source_id"]]["text"]) for d in t0 if d["source_id"] in docs)
    n_t, n_e, extra, extra_imp, missing, same_gold = 0, 0, 0, 0, 0, 0
    diffs = []
    for d in t0:
        ref = docs.get(d["source_id"])
        if not ref:
            continue
        g_t = {(t["subject"], t["relation"], t["object"]) for t in d["triplets"]}
        g_e, g_i = set(ref["gold_triplets"]), set(ref["gold_implicit"])
        n_t, n_e = n_t + len(g_t), n_e + len(g_e)
        extra, extra_imp, missing = extra + len(g_t - g_e), extra_imp + len((g_t - g_e) & g_i), missing + len(g_e - g_t)
        same_gold += g_t == g_e
        for t in sorted(g_t - g_e - g_i):
            diffs.append(f"  - {d['source_id']}: added {t}")
        for t in sorted(g_e - g_t):
            diffs.append(f"  - {d['source_id']}: CTINexus explicit triple absent {t}")
    lines += ["## 1. TEST0 vs the CTINexus test split", "",
              f"- Same 11 reports: {same_ids}; same text: {same_text}/{len(t0)}.",
              f"- Gold identical to the CTINexus explicit gold: {same_gold}/{len(t0)} reports.",
              f"- Triples: TEST0 {n_t}, CTINexus explicit {n_e}. Added in TEST0: {extra}, of which {extra_imp} are "
              f"CTINexus implicit triples (the link-prediction gold). Explicit triples absent from TEST0: {missing}.",
              "- Other differences:"] + (diffs or ["  - none"]) + [""]

    # 2. overlaps
    splits = {**{k: _load(v) for k, v in TRAIN.items()}, **{k: _load(v) for k, v in TESTS.items()}}
    ids = {k: {d["source_id"] for d in v} for k, v in splits.items()}
    texts = {k: {_key(d["text"]) for d in v} for k, v in splits.items()}
    cols = ["CTINexus test", "CTINexus demo pool"] + list(TESTS)
    lines += ["## 2. Report overlaps (source_id; identical text in brackets)", "",
              "| split | reports | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
    for k in splits:
        row = [len(ids[k] & nx_test), len(ids[k] & nx_demo)]
        row_s = [str(x) for x in row]
        for t in TESTS:
            row_s.append("-" if t == k else f"{len(ids[k] & ids[t])} [{len(texts[k] & texts[t])}]")
        lines.append(f"| {k} | {len(ids[k])} | " + " | ".join(row_s) + " |")
    lines.append("")

    # 3. gold triples of test reports present in training data
    lines += ["## 3. Test gold found verbatim in training data (reports in both)", "",
              "| test set | training set | shared reports | gold triples of those reports | found in training data |",
              "|---|---|---|---|---|"]
    for t, tf in TESTS.items():
        test_items = {d["source_id"]: d for d in splits[t]}
        for k in TRAIN:
            train_items = {d["source_id"]: d for d in splits[k]}
            shared = sorted(set(test_items) & set(train_items))
            if not shared:
                continue
            g = sum(len(_triples(test_items[s])) for s in shared)
            found = sum(len(_triples(test_items[s]) & _triples(train_items[s])) for s in shared)
            lines.append(f"| {t} | {k} | {len(shared)} | {g} | {found} ({100 * found / max(g, 1):.0f}%) |")
    lines += ["", "The paper (Sect. 5.1) calls TEST0/1/2 held-out sets and trains the verifier and curator on 85 reports."]

    text = "\n".join(lines)
    print(text)
    path = os.path.join(C.RESULTS_DIR, "ctinexus", "analysis", "tactic_data.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\n-> {path}")


if __name__ == "__main__":
    main()
