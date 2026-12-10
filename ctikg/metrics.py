"""Metrics. Everything is computed per document (counts), then micro-averaged; confidence intervals
come from a bootstrap over documents.

ChronoCTI (technique graphs, exact IDs):
  nodes        techniques of the report
  NEXT         directed pairs;  OVERLAP / CONCURRENT  unordered pairs
  labelled     the three classes together (a pair with the wrong label counts as FP + FN)
  unlabelled   unordered pairs carrying any temporal relation
  NEXT+        NEXT after transitive closure of both graphs (order recovered through a path)
  macro-F1 is over NEXT / OVERLAP / CONCURRENT, without the NULL class.

CTINexus (open-vocabulary triples, two matching protocols):
  soft   one-to-one greedy matching; subject and object similarity >= tau_e, relation >= tau_r,
         on the surface mentions of each triple
  entities  distinct gold arguments vs predicted entities (any alias of a merged entity counts)
  judge  the LLM aligns gold and predicted triples (one call per document, cached)
  pairs  same as soft without the relation (who is linked to whom, directed)
  typed  soft triples whose subject and object types also equal the gold types
  tactic the protocol of TACTIC-KG (Bouchiha et al., ESORICS 2026), reimplemented from their
         src/utils/evaluate_semantic.py: one embedding per whole triple, optimal one-to-one alignment,
         P/R/F1 per document then averaged over documents (macro), and GraphSim.
"""
import json
import random
import re

import numpy as np

from . import config as C


# ============================================================ generic
def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def aggregate(per_doc, keys=None, bootstrap=C.BOOTSTRAP_SAMPLES, seed=C.SEED):
    """per_doc: {doc: {metric: (tp, fp, fn)}} -> {metric: {P, R, F1, F1_lo, F1_hi, tp, fp, fn}}"""
    docs = sorted(per_doc)
    keys = keys or sorted({k for d in docs for k in per_doc[d]})
    rng = random.Random(seed)
    samples = [[rng.choice(docs) for _ in docs] for _ in range(bootstrap)] if bootstrap and docs else []
    out = {}
    for k in keys:
        tot = np.array([per_doc[d].get(k, (0, 0, 0)) for d in docs], dtype=float).sum(0) if docs else np.zeros(3)
        p, r, f = prf(*tot)
        res = {"P": p, "R": r, "F1": f, "tp": int(tot[0]), "fp": int(tot[1]), "fn": int(tot[2])}
        if samples:
            fs = sorted(prf(*np.array([per_doc[d].get(k, (0, 0, 0)) for d in s], dtype=float).sum(0))[2]
                        for s in samples)
            res["F1_lo"], res["F1_hi"] = fs[int(0.025 * len(fs))], fs[int(0.975 * len(fs)) - 1]
        out[k] = res
    return out


# ============================================================ ChronoCTI
def _closure(pairs):
    succ = {}
    for a, b in pairs:
        succ.setdefault(a, set()).add(b)
    out = set()
    for a in list(succ):
        stack, seen = list(succ[a]), set()
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            stack.extend(succ.get(x, ()))
        out.update((a, b) for b in seen if b != a)
    return out


def _counts(pred, gold):
    return len(pred & gold), len(pred - gold), len(gold - pred)


def chronocti_counts(pred_graph, gold):
    pn = {n["id"] for n in pred_graph["nodes"]}
    pe = set()
    for e in pred_graph["edges"]:
        a, b, lab = e["source"], e["target"], e["label"]
        pe.add((a, b, lab) if lab == "NEXT" else (*sorted((a, b)), lab))
    pn |= {x for e in pe for x in e[:2]}
    ge = gold["edges"]
    res = {"nodes": _counts(pn, gold["nodes"]), "labelled": _counts(pe, ge),
           "unlabelled": _counts({tuple(sorted(e[:2])) for e in pe}, {tuple(sorted(e[:2])) for e in ge})}
    for lab in ("NEXT", "OVERLAP", "CONCURRENT"):
        res[lab] = _counts({e for e in pe if e[2] == lab}, {e for e in ge if e[2] == lab})
    res["NEXT+"] = _counts(_closure({e[:2] for e in pe if e[2] == "NEXT"}),
                           _closure({e[:2] for e in ge if e[2] == "NEXT"}))
    return res


def chronocti_summary(per_doc):
    agg = aggregate(per_doc, ["nodes", "NEXT", "OVERLAP", "CONCURRENT", "labelled", "unlabelled", "NEXT+"])
    agg["macro3"] = {"F1": float(np.mean([agg[k]["F1"] for k in ("NEXT", "OVERLAP", "CONCURRENT")]))}
    return agg


# ============================================================ CTINexus
def _greedy(cands):
    """cands: list of (score, gold_index, pred_index) -> one-to-one matches."""
    used_g, used_p, out = set(), set(), []
    for s, g, p in sorted(cands, reverse=True):
        if g not in used_g and p not in used_p:
            used_g.add(g)
            used_p.add(p)
            out.append((g, p))
    return out


def _best(sim, golds, preds_alts):
    """similarity of each gold string to each prediction (max over the prediction's mentions)."""
    flat = [m for alts in preds_alts for m in alts]
    if not golds or not flat:
        return np.zeros((len(golds), len(preds_alts)))
    m = sim.matrix(golds, flat)
    out, j = np.zeros((len(golds), len(preds_alts))), 0
    for i, alts in enumerate(preds_alts):
        out[:, i] = m[:, j:j + len(alts)].max(1)
        j += len(alts)
    return out


def ctinexus_counts(pred_triples, doc, sim, include_implicit=False):
    gold = list(doc["gold_triplets"]) + (list(doc["gold_implicit"]) if include_implicit else [])
    gs, gr, go = [g[0] for g in gold], [g[1] for g in gold], [g[2] for g in gold]
    # triples are matched on the surface form the extractor read for THIS fact; aliases gathered by
    # entity merging only count in the entity metric (a wrong merge must not create a match)
    ss = [[t.get("subject_surface") or t["subject"]] for t in pred_triples]
    os_ = [[t.get("object_surface") or t["object"]] for t in pred_triples]
    ps = [t.get("subject_mentions") or [t["subject"]] for t in pred_triples]
    po = [t.get("object_mentions") or [t["object"]] for t in pred_triples]
    S, O = _best(sim, gs, ss), _best(sim, go, os_)
    R = sim.matrix(gr, [t["relation"] for t in pred_triples]) if gold and pred_triples else np.zeros((len(gold), len(pred_triples)))
    te, tr = C.MATCH_TAU_ENTITY, C.MATCH_TAU_RELATION
    pair_c = [((S[i, j] + O[i, j]) / 2, i, j) for i in range(len(gold)) for j in range(len(pred_triples))
              if S[i, j] >= te and O[i, j] >= te]
    trip_c = [((S[i, j] + O[i, j] + R[i, j]) / 3, i, j) for _, i, j in pair_c if R[i, j] >= tr]
    trip = _greedy(trip_c)
    pairs = _greedy(pair_c)
    types = doc.get("gold_types", {})
    typed = sum(1 for i, j in trip
                if types.get(gs[i]) == pred_triples[j].get("subject_type")
                and types.get(go[i]) == pred_triples[j].get("object_type"))
    # entities: distinct gold arguments vs distinct predicted nodes
    g_ent = sorted(set(gs) | set(go))
    p_ent, seen = [], set()
    for alts in ps + po:
        if alts[0].lower() not in seen:
            seen.add(alts[0].lower())
            p_ent.append(alts)
    E = _best(sim, g_ent, p_ent)
    ent = _greedy([(E[i, j], i, j) for i in range(len(g_ent)) for j in range(len(p_ent)) if E[i, j] >= te])
    n_p, n_g = len(pred_triples), len(gold)
    return {"triples": (len(trip), n_p - len(trip), n_g - len(trip)),
            "pairs": (len(pairs), n_p - len(pairs), n_g - len(pairs)),
            "typed": (typed, n_p - typed, n_g - typed),
            "entities": (len(ent), len(p_ent) - len(ent), len(g_ent) - len(ent))}


JUDGE_PROMPT = """You compare a predicted knowledge graph with a reference one, both extracted from the same CTI text.
A predicted triple MATCHES a reference triple when it states the same fact: same subject entity, same
object entity (aliases, abbreviations and longer/shorter names of the same entity are fine) and a
relation with the same meaning (paraphrases are fine, the opposite direction is not).
Each reference triple matches at most one predicted triple and vice versa.

TEXT:
{text}

REFERENCE TRIPLES:
{gold}

PREDICTED TRIPLES:
{pred}

Return ONLY a JSON object {{"matches": [[reference_number, predicted_number], ...]}}."""


PAIR_RE = re.compile(r"\[\s*[\"']?[Rr]?(\d+)[\"']?\s*,\s*[\"']?[Pp]?(\d+)[\"']?\s*\]")


def judge_prompt(pred_triples, doc, include_implicit=False):
    """The judge prompt (its exact text is part of the cache key), or None if nothing to compare."""
    gold = list(doc["gold_triplets"]) + (list(doc["gold_implicit"]) if include_implicit else [])
    if not gold or not pred_triples:
        return None
    g = "\n".join(f"R{i}. ({s} | {r} | {o})" for i, (s, r, o) in enumerate(gold, 1))
    p = "\n".join(f"P{j}. ({t['subject']} | {t['relation']} | {t['object']})" for j, t in enumerate(pred_triples, 1))
    return JUDGE_PROMPT.format(text=doc["text"], gold=g, pred=p)


def judge_pairs(raw, n_gold, n_pred, doc_id=""):
    """Parse a judge answer -> one-to-one [(gold index, pred index)]."""
    raw = raw or ""
    # tolerant parsing: the model often writes [[R1, P18], ...] without quotes, which is not valid JSON
    body = raw[raw.find("matches"):] if "matches" in raw else raw
    pairs = PAIR_RE.findall(body)
    if not pairs and "[]" not in body:
        print(f"    [!] judge answer not parsable for {doc_id}")
    cands = []
    for a, b in pairs:
        gi, pj = int(a) - 1, int(b) - 1
        if 0 <= gi < n_gold and 0 <= pj < n_pred:
            cands.append((1.0, gi, pj))
    return _greedy(cands)


def judge_counts(pred_triples, doc, llm, include_implicit=False, run_id=0):
    n_gold = len(doc["gold_triplets"]) + (len(doc["gold_implicit"]) if include_implicit else 0)
    prompt = judge_prompt(pred_triples, doc, include_implicit)
    if prompt is None:
        return {"judge": (0, len(pred_triples), n_gold)}
    tp = len(judge_pairs(llm(prompt, run_id=run_id), n_gold, len(pred_triples), doc["id"]))
    return {"judge": (tp, len(pred_triples) - tp, n_gold - tp)}


# ============================================================ TACTIC-KG protocol
TACTIC_ENCODER = "sentence-transformers/all-MiniLM-L12-v2"   # their configs/*.yaml (the paper text says all-mpnet-base-v2)
TACTIC_THRESHOLD = 0.6


def _triple_text(s, r, o):
    return " ".join(str(x).lower().strip() for x in (s, r, o))


def tactic_scores(pred_triples, gold, sim, threshold=TACTIC_THRESHOLD, canonical=False):
    """TACTIC-KG's triple metric, faithful to their evaluate_semantic.py:
    - each triple -> one embedding of "subject relation object" (lowercased), cosine similarity;
    - P/R/F1: Hungarian alignment on 1 - similarity, then the aligned pairs with similarity >= threshold
      are true positives (score_triplet_sets_semantic_optimal);
    - GraphSim = M / (|G| + |P| - M), where M comes from THEIR greedy first-fit matching (gold order,
      first unused prediction above the threshold), not from the Hungarian alignment (graph_similarity).
    Predicted entities are the surface mentions of the triple (canonical=True: the merged entity name).
    Returns {"tactic": (tp, fp, fn), "doc": {P, R, F1, GraphSim}} (doc = their per-document scores)."""
    from scipy.optimize import linear_sum_assignment
    g_txt = [_triple_text(*t) for t in gold]
    if canonical:
        p_txt = [_triple_text(t["subject"], t["relation"], t["object"]) for t in pred_triples]
    else:
        p_txt = [_triple_text(t.get("subject_surface") or t["subject"], t["relation"],
                              t.get("object_surface") or t["object"]) for t in pred_triples]
    n_g, n_p = len(g_txt), len(p_txt)
    if not n_g and not n_p:
        return {"tactic": (0, 0, 0), "doc": {"P": 1.0, "R": 1.0, "F1": 1.0, "GraphSim": 0.0}, "pairs": [], "S": None}
    if not n_g or not n_p:
        return {"tactic": (0, n_p, n_g), "doc": {"P": 0.0, "R": 0.0, "F1": 0.0, "GraphSim": 0.0}, "pairs": [], "S": None}
    S = sim.matrix(g_txt, p_txt)
    rows, cols = linear_sum_assignment(1 - S)
    tp = int(sum(S[r, c] >= threshold for r, c in zip(rows, cols)))
    pairs = [(int(r), int(c)) for r, c in zip(rows, cols) if S[r, c] >= threshold]
    fp, fn = n_p - tp, n_g - tp
    p, r = tp / (tp + fp + 1e-9), tp / (tp + fn + 1e-9)
    f = 2 * p * r / (p + r + 1e-9)
    used, m = set(), 0
    for i in range(n_g):
        for j in range(n_p):
            if j not in used and S[i, j] >= threshold:
                used.add(j)
                m += 1
                break
    return {"tactic": (tp, fp, fn), "doc": {"P": p, "R": r, "F1": f, "GraphSim": m / (n_g + n_p - m + 1e-9)},
            "pairs": pairs, "S": S}
