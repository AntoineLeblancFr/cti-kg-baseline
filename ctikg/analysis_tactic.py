"""CTINexus test split: why TACTIC-KG's metric and the LLM judge rank the systems differently.

  poetry run python -m ctikg.analysis_tactic                      # TACTIC-KG TEST0 gold for part 1
  poetry run python -m ctikg.analysis_tactic --gold explicit      # CTINexus explicit gold for part 1

1. Paired bootstrap under the TACTIC-KG protocol: each of our systems against CTINexus (IE+ET+EA+LP) with
   the same model, on the reports both have. Difference of the macro F1 (their averaging: mean of the
   per-report F1) and of the micro F1, 95% interval from resampling reports, two-sided bootstrap p.
2. Triple-level agreement between the TACTIC-KG match and the LLM judge, on the CTINexus explicit gold
   (the gold the judge was run with). The judge answers are read from the cache ONLY: a missing answer is
   skipped, never requested, so this script makes no API call.
   Per system: gold triples matched by both, by TACTIC only (accepted by the embedding, rejected by the
   judge), by the judge only (same fact for the judge, cosine < threshold); wording indicators; examples.

Writes results/ctinexus/analysis/tactic_vs_judge[-explicit].md.
"""
import argparse
import os
import random

import numpy as np

from . import config as C
from . import data_ctinexus as DN
from . import metrics as M
from .evaluate import find_systems
from .llm import LLM
from .text_utils import Similarity

BASELINE = "ctinexus-IE+ET+EA+LP"


def _split(label):
    name, model = label.rsplit(" [", 1)
    return name, model.rstrip("]")


def _first_run(runs):
    return runs[sorted(runs)[0]]


def _boot(per_doc_a, per_doc_b, docs, n=C.BOOTSTRAP_SAMPLES, seed=C.SEED):
    """a - b. per_doc_*: {doc: (F1, (tp, fp, fn))}. -> macro (diff, lo, hi, p), micro (diff, lo, hi, p)."""
    def stats(ds):
        ma = np.mean([per_doc_a[d][0] for d in ds]) - np.mean([per_doc_b[d][0] for d in ds])
        ca = np.sum([per_doc_a[d][1] for d in ds], 0)
        cb = np.sum([per_doc_b[d][1] for d in ds], 0)
        return ma, M.prf(*ca)[2] - M.prf(*cb)[2]
    obs = stats(docs)
    rng = random.Random(seed)
    samples = np.array([stats([rng.choice(docs) for _ in docs]) for _ in range(n)])
    out = []
    for k in range(2):
        s = np.sort(samples[:, k])
        p = min(1.0, 2 * min((s <= 0).mean(), (s >= 0).mean()))
        out.append((obs[k], s[int(0.025 * n)], s[int(0.975 * n) - 1], p))
    return out


def paired_section(systems, gold, sim, threshold, canonical=False):
    lines = ["| model | our system | reports | macro F1 ours − CTINexus [95% CI] | p | micro F1 diff [95% CI] | p |",
             "|---|---|---|---|---|---|---|"]
    by_model = {}
    for label in systems:
        name, model = _split(label)
        by_model.setdefault(model, {})[name] = _first_run(systems[label])
    for model, syss in sorted(by_model.items()):
        if BASELINE not in syss:
            continue
        base = {d: M.tactic_scores(p.get("triples", []), gold[d], sim, threshold, canonical)
                for d, p in syss[BASELINE].items() if d in gold}
        for name in sorted(n for n in syss if n.startswith("ours-")):
            ours = {d: M.tactic_scores(p.get("triples", []), gold[d], sim, threshold, canonical)
                    for d, p in syss[name].items() if d in gold}
            docs = sorted(set(base) & set(ours))
            a = {d: (ours[d]["doc"]["F1"], ours[d]["tactic"]) for d in docs}
            b = {d: (base[d]["doc"]["F1"], base[d]["tactic"]) for d in docs}
            (m, mlo, mhi, mp), (u, ulo, uhi, up) = _boot(a, b, docs)
            lines.append(f"| {model} | {name} | {len(docs)} | {100 * m:+.1f} [{100 * mlo:+.1f}, {100 * mhi:+.1f}] | "
                         f"{mp:.3f} | {100 * u:+.1f} [{100 * ulo:+.1f}, {100 * uhi:+.1f}] | {up:.3f} |")
    return lines


def _cached(llm, prompt):
    path = os.path.join(llm.cache_dir, llm._key(prompt, 0) + ".json")
    if not os.path.exists(path):
        return None
    import json
    with open(path, encoding="utf-8") as f:
        return json.load(f)["text"]


def _in_text(s, text):
    return bool(s) and s.lower().strip() in text.lower()


EXPORT_SYSTEMS = ("ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite]", "ours-fewshot-none [gemini-3.1-flash-lite]")


def export_disagreements(examples, docs, path, seed=C.SEED):
    """Blind CSV of the gold triples on which the two protocols disagree, for a manual check; system names go
    to a separate key file. Two verdicts: does the triple of the delivered graph (merged names) state the gold
    fact? does the triple as extracted (mentions) state it?"""
    import csv
    rows = []
    for label in EXPORT_SYSTEMS:
        if label not in examples:
            continue
        ex_t, ex_j = examples[label]
        for kind, exs in (("TACTIC only", ex_t), ("judge only", ex_j)):
            for d, g, t, c in exs:
                ss, os_ = t.get("subject_surface") or t["subject"], t.get("object_surface") or t["object"]
                rows.append({"report": d, "gold": f"{g[0]} | {g[1]} | {g[2]}",
                             "predicted_in_graph": f"{t['subject']} | {t['relation']} | {t['object']}",
                             "predicted_as_extracted": f"{ss} | {t['relation']} | {os_}",
                             "_system": label, "_accepted_by": kind, "_cosine": f"{c:.2f}"})
    random.Random(seed).shuffle(rows)
    for i, r in enumerate(rows, 1):
        r["id"] = i
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "report", "gold", "predicted_in_graph", "predicted_as_extracted",
                    "same_fact_in_graph (y/n)", "same_fact_as_extracted (y/n)", "comment"])
        for r in rows:
            w.writerow([r["id"], r["report"], r["gold"], r["predicted_in_graph"],
                        "" if r["predicted_as_extracted"] == r["predicted_in_graph"] else r["predicted_as_extracted"],
                        "", "", ""])
    key = path.replace(".csv", "_key.csv")
    with open(key, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "system", "accepted_by", "cosine"])
        for r in sorted(rows, key=lambda r: r["id"]):
            w.writerow([r["id"], r["_system"], r["_accepted_by"], r["_cosine"]])
    return len(rows), key


def agreement_section(systems, docs, sim, threshold, judge, n_examples):
    head = ("| system | reports | gold | both | TACTIC only | judge only | neither | pred/report | "
            "cosine of judge matches (mean; share ≥ thr) | relation = gold relation (judge matches) | "
            "relation verbatim in text | subject & object verbatim in text | "
            "argument renamed by merging | TACTIC matches with merged names |")
    lines = [head, "|" + "---|" * 14]
    examples = {}
    missing = 0
    for label, runs in systems.items():
        preds = _first_run(runs)
        tot = dict(gold=0, both=0, t_only=0, j_only=0, neither=0, pred=0, n=0, canon=0)
        renamed = []
        cos_j, rel_same, rel_txt, ent_txt = [], [], [], []
        ex_t, ex_j = [], []
        for d, p in sorted(preds.items()):
            if d not in docs:
                continue
            triples = p.get("triples", [])
            prompt = M.judge_prompt(triples, docs[d])
            if prompt is None:
                continue
            raw = _cached(judge, prompt)
            if raw is None:
                missing += 1
                continue
            gold = docs[d]["gold_triplets"]
            jp = M.judge_pairs(raw, len(gold), len(triples), d)
            ts = M.tactic_scores(triples, gold, sim, threshold)
            S = ts["S"]
            tg = {g for g, _ in ts["pairs"]}
            jg = {g for g, _ in jp}
            tot["n"] += 1
            tot["gold"] += len(gold)
            tot["pred"] += len(triples)
            tot["both"] += len(tg & jg)
            tot["t_only"] += len(tg - jg)
            tot["j_only"] += len(jg - tg)
            tot["neither"] += len(gold) - len(tg | jg)
            text = docs[d]["text"]
            for g, j in jp:
                cos_j.append(S[g, j])
                rel_same.append(triples[j]["relation"].lower().strip() == gold[g][1].lower().strip())
            tot["canon"] += M.tactic_scores(triples, gold, sim, threshold, canonical=True)["tactic"][0]
            for t in triples:
                renamed.append((t.get("subject_surface") or t["subject"]).lower() != t["subject"].lower()
                               or (t.get("object_surface") or t["object"]).lower() != t["object"].lower())
                rel_txt.append(_in_text(t["relation"], text))
                ent_txt.append(_in_text(t.get("subject_surface") or t["subject"], text)
                               and _in_text(t.get("object_surface") or t["object"], text))
            for g, j in ts["pairs"]:
                if g not in jg:
                    ex_t.append((d, gold[g], triples[j], S[g, j]))
            for g, j in jp:
                if g not in tg:
                    ex_j.append((d, gold[g], triples[j], S[g, j]))
        if not tot["n"]:
            continue
        cj = np.array(cos_j) if cos_j else np.zeros(0)
        lines.append(
            f"| {label} | {tot['n']} | {tot['gold']} | {tot['both']} | {tot['t_only']} | {tot['j_only']} | "
            f"{tot['neither']} | {tot['pred'] / tot['n']:.1f} | "
            + (f"{cj.mean():.2f}; {100 * (cj >= threshold).mean():.0f}%" if len(cj) else "-") + " | "
            + (f"{100 * np.mean(rel_same):.0f}%" if rel_same else "-") + " | "
            f"{100 * np.mean(rel_txt):.0f}% | {100 * np.mean(ent_txt):.0f}% | {100 * np.mean(renamed):.0f}% | "
            f"{tot['canon']} (vs {tot['both'] + tot['t_only']}) |")
        examples[label] = (ex_t, ex_j)
    agreement_section.examples = examples
    out = lines + ["", "Last two columns: share of predicted triples whose subject or object the judge saw under a "
                   "merged name differing from the extracted mention; TACTIC true positives when scored on those merged "
                   "names (default scoring uses the mentions).",
                   "", f"Judge answers missing from the cache (skipped, not requested): {missing} system-report pairs."]

    def fmt(t):
        return f"({t[0]} | {t[1]} | {t[2]})"

    def pfmt(t):
        ss, os_ = t.get("subject_surface") or t["subject"], t.get("object_surface") or t["object"]
        merged = "" if (ss, os_) == (t["subject"], t["object"]) else f"  {{judge saw: {t['subject']} | {t['object']}}}"
        return f"({ss} | {t['relation']} | {os_}){merged}"
    for label in sorted(examples):
        name, model = _split(label)
        if model != "gemini-3.1-flash-lite" or name not in (BASELINE, "ours-fewshot-none"):
            continue
        ex_t, ex_j = examples[label]
        out += ["", f"#### {label}: examples", "",
                f"Accepted by TACTIC, rejected by the judge ({len(ex_t)}; highest cosine first):", ""]
        for d, g, t, c in sorted(ex_t, key=lambda x: -x[3])[:n_examples]:
            out.append(f"- {c:.2f}  gold {fmt(g)}  →  pred {pfmt(t)}  [{d}]")
        out += ["", f"Accepted by the judge, below the TACTIC threshold ({len(ex_j)}; lowest cosine first):", ""]
        for d, g, t, c in sorted(ex_j, key=lambda x: x[3])[:n_examples]:
            out.append(f"- {c:.2f}  gold {fmt(g)}  →  pred {pfmt(t)}  [{d}]")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gold", default="tactic", choices=["tactic", "explicit"], help="gold of part 1 (part 2 always uses explicit)")
    ap.add_argument("--encoder", default=M.TACTIC_ENCODER)
    ap.add_argument("--threshold", type=float, default=M.TACTIC_THRESHOLD)
    ap.add_argument("--judge-model", default="claude-opus-5-5")
    ap.add_argument("--judge-provider", default="claude")
    ap.add_argument("--examples", type=int, default=12)
    ap.add_argument("--canonical", action="store_true", help="part 1 scored on the merged entity names (the output graph)")
    ap.add_argument("--export", action="store_true", help="also write the blind CSV of the disagreements (flash-lite: "
                                                          "CTINexus IE+ET+EA+LP and ours few-shot) for a manual check")
    a = ap.parse_args(argv)

    sim = Similarity(a.encoder)
    if sim.model is None:
        raise SystemExit(f"[STOP] encoder {a.encoder} could not be loaded")
    docs = {d["id"]: d for d in DN.load_split("test")}
    explicit = {d: v["gold_triplets"] for d, v in docs.items()}
    gold1 = DN.load_tactic_test0() if a.gold == "tactic" else explicit
    systems = find_systems("ctinexus")
    g1 = "TACTIC-KG TEST0 gold" if a.gold == "tactic" else "CTINexus explicit gold"

    out = ["# TACTIC-KG metric vs LLM judge (CTINexus test split)", "",
           f"Encoder {a.encoder}, threshold {a.threshold}; first run of each system.", "",
           f"## 1. Paired bootstrap, TACTIC-KG protocol, {g1}, "
           + ("merged entity names" if a.canonical else "extracted mentions")
           + " (our system − CTINexus IE+ET+EA+LP, same model)", "",
           *paired_section(systems, gold1, sim, a.threshold, a.canonical), "",
           "Negative = CTINexus higher. Reports = those both systems have. "
           f"{C.BOOTSTRAP_SAMPLES} resamples of reports, seed {C.SEED}; p = two-sided bootstrap p.", "",
           f"## 2. Agreement between the TACTIC-KG match and the LLM judge ({a.judge_model}), CTINexus explicit gold", "",
           "Counts are gold triples. both / TACTIC only / judge only / neither: matched by each protocol. "
           "Wording indicators: whole-triple cosine of the pairs the judge accepts; share of those pairs whose "
           "relation string equals the gold one; share of predicted triples whose relation, or both entity "
           "mentions, occur verbatim in the report.", ""]
    judge = LLM(provider=a.judge_provider, model=a.judge_model)
    out += agreement_section(systems, docs, sim, a.threshold, judge, a.examples)

    if a.export:
        csv_path = os.path.join(C.RESULTS_DIR, "ctinexus", "analysis", "tactic_judge_disagreements.csv")
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        n, key = export_disagreements(agreement_section.examples, docs, csv_path)
        out += ["", f"Blind manual check: {n} disagreements -> {os.path.relpath(csv_path, C.ROOT)} (systems and protocol in {os.path.relpath(key, C.ROOT)}; "
                "do not open the key before filling in the verdicts)."]
    text = "\n".join(out)
    print(text)
    name = "tactic_vs_judge" + ("" if a.gold == "tactic" else "-explicit") + ("-canonical" if a.canonical else "") + ".md"
    path = os.path.join(C.RESULTS_DIR, "ctinexus", "analysis", name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\n-> {path}")


if __name__ == "__main__":
    main()
