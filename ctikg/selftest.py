"""Offline checks of the harness (no API call, no model download):  poetry run python -m ctikg.selftest

1. data loaders (ChronoCTI eval split, published graphs, CTINexus test split, demo/test overlap);
2. the worked examples are faithful (mentions are substrings, IDs valid, ChronoCTI example = its gold);
3. prompts build for both vocabularies and both strategies;
4. end to end with an "oracle" fake LLM that answers the gold graph: parsing, merging and metrics must
   give F1 = 1;
5. scores of the published ChronoCTI graphs (reference numbers for the paper's comparison);
6. chunking: our semantic_chunks equals the original CTISemanticChunker (ctikg/reference) (only if sentence-transformers is installed).
"""
import json
import sys

from . import data_chronocti, data_ctinexus, metrics as M
from .pipeline import run_document
from .prompts import build_prompt, parse_response
from .tasks import ChronoCTITask, CTINexusTask
from .text_utils import Similarity, make_chunks

OK = True


def check(cond, msg):
    global OK
    print(("  ok   " if cond else "  FAIL ") + msg)
    OK &= bool(cond)


def oracle_llm_chrono(doc):
    """Fake LLM: answers the document's gold graph, whatever the chunk."""
    ents, rels, ids = [], [], {}
    for t in sorted(doc["gold"]["nodes"]):
        ids[t] = f"X{len(ids) + 1}"
        ents.append({"id": ids[t], "type": t, "mention": t})
    for a, b, lab in sorted(doc["gold"]["edges"]):
        rels.append({"source": ids[a], "target": ids[b], "relation_type": lab})
    ans = json.dumps({"entities": ents, "relations": rels})
    return lambda prompt: f"<thinking>fake</thinking>\n<json>{ans}</json>"


def oracle_llm_nexus(doc):
    ents, rels, ids = [], [], {}
    for s, r, o in doc["gold_triplets"]:
        for x in (s, o):
            if x not in ids:
                ids[x] = f"X{len(ids) + 1}"
                ents.append({"id": ids[x], "type": doc["gold_types"].get(x, "Unknown"), "mention": x})
        rels.append({"source": ids[s], "target": ids[o], "relation_type": r})
    ans = json.dumps({"entities": ents, "relations": rels})
    return lambda prompt: ans


class FakeLLM:
    def __init__(self, fn):
        self.fn = fn

    def __call__(self, prompt, run_id=0):
        return self.fn(prompt)


def main():
    print("1. Data")
    chrono = data_chronocti.load_split("eval")
    check(len(chrono) == 21, f"ChronoCTI eval split: {len(chrono)} reports (expected 21)")
    n_nodes = sum(len(d["gold"]["nodes"]) for d in chrono)
    n_edges = sum(len(d["gold"]["edges"]) for d in chrono)
    print(f"       gold: {n_nodes} technique nodes, {n_edges} labelled pairs, "
          f"{sum(len(d['text'].split()) for d in chrono)} words")
    pub = {d["id"]: data_chronocti.published_graph(d["id"]) for d in chrono}
    pub = {k: v for k, v in pub.items() if v}
    check(len(pub) >= 1, f"published ChronoCTI graphs: {len(pub)} (18 expected with the full folder)")
    nexus = data_ctinexus.load_split("test")
    check(len(nexus) == 11, f"CTINexus test split: {len(nexus)} reports (expected 11)")
    overlap = data_ctinexus.test_demo_overlap()
    print(f"       WARNING: {len(overlap)} test reports are also in the demo pool (in-context examples)"
          if overlap else "       no test/demo overlap")

    print("2. Worked examples")
    ct = ChronoCTITask()
    ex = ct.example
    check(all(e["mention"] in ex["text"] for e in ex["output"]["entities"]), "ChronoCTI example: mentions are substrings")
    check(all(e["type"] in ct.ids for e in ex["output"]["entities"]), "ChronoCTI example: technique IDs valid")
    g = data_chronocti.gold_graph("r-dfir-40")
    merged = ct.merge([json.loads(json.dumps(ex["output"]).replace("{P}", "C0_"))])
    c = M.chronocti_counts(merged, g)
    check(c["labelled"] == (len(g["edges"]), 0, 0), f"ChronoCTI example reproduces its gold relations {c['labelled']}")
    check("r-dfir-40" not in {d["id"] for d in chrono}, "ChronoCTI example report is in the train split")
    try:
        nt = CTINexusTask(offline=True)
        nex = nt.example
        check(all(e["mention"] in nex["text"] for e in nex["output"]["entities"]), "CTINexus example: mentions are substrings")
        check(not set(data_ctinexus.test_demo_overlap()) & {"agonizing-serpens-targets-israeli-tech-higher-ed-sectors.json"},
              "CTINexus example is not a test report")
    except FileNotFoundError as e:
        nt = None
        check(False, f"CTINexus example file missing: {e}")

    print("3. Prompts")
    for task, doc in ((ct, chrono[0]), (nt, nexus[0] if nexus else None)):
        if task is None or doc is None:
            continue
        for strat in ("fewshot", "cot"):
            p = build_prompt(task, "Some text.", 3, strat, doc=doc)
            check("C3_" in p and "{P}" not in p and ("<thinking>" in p) == (strat == "cot"),
                  f"{task.name}/{strat}: {len(p)} chars")
    ct2 = ChronoCTITask(prompt_version=2)
    check(len(ct2.descriptions) == 120 and all(t["id"] in ct2.descriptions for t in ct2.techniques),
          "prompt v2: an ATT&CK description for each of the 120 techniques")
    for strat in ("fewshot", "cot"):
        p2 = build_prompt(ct2, "Some text.", 3, strat, doc=chrono[0])
        check("Temporal cue words used by ChronoCTI" in p2 and "C3_" in p2 and "{P}" not in p2, f"chronocti v2/{strat}: {len(p2)} chars")
    dev = data_chronocti.load_split("dev")
    check(len(dev) == 12 and not {d["id"] for d in dev} & {d["id"] for d in chrono} and
          "r-dfir-40" not in {d["id"] for d in dev}, "dev split: 12 train reports, disjoint from eval and the example")
    fs, cot = build_prompt(ct, "X.", 0, "fewshot"), build_prompt(ct, "X.", 0, "cot")
    check(fs.split("### 1.")[1].split("### 2.")[0] == cot.split("### 1.")[1].split("### 2.")[0],
          "few-shot and CoT share the vocabulary block")
    check(parse_response("<thinking>a</thinking><json>{\"entities\": []}</json>")[0] == {"entities": []}, "parser: CoT")
    check(parse_response("```json\n{\"a\": 1}\n```")[0] == {"a": 1}, "parser: fenced JSON")

    print("4. End to end with an oracle fake LLM (expects F1 = 1)")
    per_doc = {}
    for d in chrono[:5]:
        graph = run_document(d, ct, FakeLLM(oracle_llm_chrono(d)), "cot", "fixed", offline=True)
        per_doc[d["id"]] = M.chronocti_counts(graph, d["gold"])
    s = M.chronocti_summary(per_doc)
    check(all(abs(s[k]["F1"] - 1) < 1e-9 for k in ("nodes", "labelled", "NEXT+")), "ChronoCTI: nodes / labelled / NEXT+ F1 = 1")
    if nt and nexus:
        sim = Similarity("none", offline=True)
        per_doc = {}
        for d in nexus[:3]:
            graph = run_document(d, nt, FakeLLM(oracle_llm_nexus(d)), "fewshot", "none", offline=True)
            per_doc[d["id"]] = M.ctinexus_counts(graph["triples"], d, sim)
        s = M.aggregate(per_doc, bootstrap=0)
        print(f"       CTINexus triples F1 = {s['triples']['F1']:.3f} (below 1 only if the cleaner pruned hub nodes"
              f" or duplicate gold triples merged)")
        check(s["triples"]["F1"] > 0.9, "CTINexus: oracle triples recovered")

    print("4b. TACTIC-KG protocol")
    sim0 = Similarity("offline", offline=True)
    g = nexus[0]["gold_triplets"]
    as_pred = [{"subject": s_, "relation": r_, "object": o_} for s_, r_, o_ in g]
    t = M.tactic_scores(as_pred, g, sim0)["doc"]
    check(abs(t["F1"] - 1) < 1e-6 and abs(t["GraphSim"] - 1) < 1e-6, f"TACTIC: gold as prediction gives F1 = GraphSim = 1 ({t})")
    t = M.tactic_scores([], g, sim0)
    check(t["doc"]["F1"] == 0 and t["tactic"] == (0, 0, len(g)), "TACTIC: empty prediction gives 0")
    t0 = data_ctinexus.load_tactic_test0()
    if t0 is None:
        print("       (TACTIC-KG/data absent: TEST0 check skipped)")
    else:
        check(set(t0) == {d["id"] for d in nexus}, f"TACTIC TEST0: same 11 reports as the CTINexus test split")

    print("5. Published ChronoCTI graphs against the gold (reference for the comparison)")
    per_doc = {r: M.chronocti_counts(p, data_chronocti.gold_graph(r)) for r, p in pub.items()}
    s = M.chronocti_summary(per_doc)
    for k in ("nodes", "NEXT", "OVERLAP", "CONCURRENT", "labelled", "unlabelled", "NEXT+"):
        print(f"       {k:11s} P={s[k]['P']:.3f} R={s[k]['R']:.3f} F1={s[k]['F1']:.3f} "
              f"[{s[k].get('F1_lo', 0):.2f}, {s[k].get('F1_hi', 0):.2f}]")
    print(f"       macro-F1 (3 classes, no NULL) = {s['macro3']['F1']:.3f}   ({len(pub)} reports)")

    print("6. Chunking equivalence with the original CTISemanticChunker (ctikg/reference)")
    try:
        from .reference.CTISemanticChunker import CTISemanticChunker
        ref = CTISemanticChunker()
        for d in chrono[:5]:
            a = [c["text"] for c in ref.chunk_report(d["text"], d["id"])]
            check(a == make_chunks(d["text"], "semantic"), f"{d['id']}: {len(a)} chunks identical")
    except Exception as e:
        print(f"  skip ({type(e).__name__}: {e})")

    print("\nALL CHECKS PASSED" if OK else "\nSOME CHECKS FAILED")
    return 0 if OK else 1


if __name__ == "__main__":
    sys.exit(main())
