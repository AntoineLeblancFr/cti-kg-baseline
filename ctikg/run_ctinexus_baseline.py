"""Run the CTINexus baseline (their code, external/ctinexus) on the CTINexus test split, with OUR model.

Needs the ctinexus package: it has its own Poetry environment, ctinexus_env (from the repository root):
    poetry -P ctinexus_env install
    poetry -P ctinexus_env run python -m ctikg.run_ctinexus_baseline --runs 3

Two deviations from the released CTINexus defaults, both needed for a fair test, both switchable:
1. Demonstration pool without test leakage: 10 of the 11 test reports are also in data/demo, the pool
   the kNN retriever draws in-context examples from. We use data/demo minus data/test.
2. Query-based kNN: as released, DemoRetriever.retrievekNNDemo ranks the demo pool by similarity to
   its FIRST file (index 0), not to the query, so every report gets the same 3 examples. We insert the
   query at index 0, which is what the code's "skip doc 0" logic expects (paper behaviour).
   --as-released keeps the released behaviour (and the leaking pool) for reference.
Their own sampling settings are kept (e.g. temperature 0.8 for Gemini in LLMCaller).

Outputs, in the format read by evaluate.py:
  results/ctinexus/<model>/ctinexus-IE+ET+EA/run<k>/<doc>.json        extracted + aligned triples
  results/ctinexus/<model>/ctinexus-IE+ET+EA+LP/run<k>/<doc>.json     + predicted links
  results/ctinexus/<model>/<system>/run<k>/raw/<doc>.json             full CTINexus output
"""
import argparse
import json
import os
import re
import shutil
import sys

from . import config as C
from . import data_ctinexus

CLEAN_POOL = os.path.join(C.EXTERNAL_DIR, "_ctinexus_demo_pool")
SENTINEL = "__bench_demo_pool__"


def strip_type(text):
    return re.sub(r"\s*\([^)]+\)\s*$", "", str(text or "")).strip()


def prepare_pool():
    os.makedirs(CLEAN_POOL, exist_ok=True)
    keep = data_ctinexus.demo_files_without_test()
    for f in os.listdir(CLEAN_POOL):
        if f not in keep:
            os.remove(os.path.join(CLEAN_POOL, f))
    for f in keep:
        dst = os.path.join(CLEAN_POOL, f)
        if not os.path.exists(dst):
            shutil.copy(os.path.join(data_ctinexus.DATA, "demo", f), dst)
    return len(keep)


def patch_ctinexus(as_released):
    import ctinexus.llm_processor as lp
    if as_released:
        return
    original_resolve = lp.resolve_path

    def resolve(*parts):
        return CLEAN_POOL if parts == (SENTINEL,) else original_resolve(*parts)
    lp.resolve_path = resolve

    original_init = lp.DemoRetriever.__init__

    def init(self, extractor):
        original_init(self, extractor)
        self.query = getattr(extractor, "query", "")
    lp.DemoRetriever.__init__ = init

    def knn(self, permutation, k):
        """Their retrievekNNDemo with the query as document 0 (same cleaning, TF-IDF and ranking)."""
        import numpy as np
        import pandas as pd
        from sklearn.feature_extraction.text import TfidfVectorizer
        demo_path = lp.resolve_path(*self.config.demoSet.split("/"))
        documents = [(self.query, "__query__")]
        for f in sorted(os.listdir(demo_path)):
            with open(os.path.join(demo_path, f)) as fh:
                documents.append((json.load(fh)["text"], f))
        df = pd.DataFrame([d[0] for d in documents], columns=["documents"])
        stop = lp.get_english_stopwords()
        df["clean"] = df.documents.apply(lambda x: " ".join(
            re.sub(r"[^a-zA-Z]", " ", w).lower() for w in x.split()
            if re.sub(r"[^a-zA-Z]", " ", w).lower() not in stop))
        vec = TfidfVectorizer().fit(df.clean)
        tf = vec.transform(df.clean)
        sims = np.dot(tf, tf.T).toarray()[0]
        order = [i for i in np.argsort(sims)[::-1] if i != 0][:k]
        top = [(documents[i], sims[i]) for i in order]
        return top[::-1] if permutation == "asc" else top
    lp.DemoRetriever.retrievekNNDemo = knn


def _mentions(node):
    """Canonical name first, then the mention and the mentions CTINexus merged into the same entity."""
    names = [node.get("entity_text"), node.get("mention_text"), *(node.get("mention_merged") or [])]
    return list(dict.fromkeys(strip_type(x) for x in names if x))


def to_triples(result, with_links):
    out = []
    for t in result.get("EA", {}).get("aligned_triplets", []) or []:
        s, o = t.get("subject", {}), t.get("object", {})
        out.append({"subject": strip_type(s.get("entity_text") or s.get("mention_text")),
                    "relation": t.get("relation", ""),
                    "object": strip_type(o.get("entity_text") or o.get("mention_text")),
                    "subject_mentions": _mentions(s), "object_mentions": _mentions(o),
                    "subject_surface": strip_type(s.get("mention_text") or s.get("entity_text")),
                    "object_surface": strip_type(o.get("mention_text") or o.get("entity_text")),
                    "subject_type": s.get("mention_class"), "object_type": o.get("mention_class"),
                    "stage": "EA"})
    if with_links:
        for t in result.get("LP", {}).get("predicted_links", []) or []:
            s, o = t.get("subject", {}), t.get("object", {})
            if s.get("entity_id") == "hallucination":
                continue
            st = strip_type(s.get("entity_text") or s.get("mention_text"))
            ot = strip_type(o.get("entity_text") or o.get("mention_text"))
            out.append({"subject": st, "relation": t.get("relation", ""), "object": ot,
                        "subject_mentions": [st], "object_mentions": [ot], "stage": "LP"})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--first-run", type=int, default=0)
    ap.add_argument("--provider", default="Gemini", choices=["Gemini", "Anthropic"],
                    help="LLM provider of CTINexus' IE / ET / LP stages (entity-alignment embeddings stay Gemini)")
    ap.add_argument("--model", default=C.MODEL)
    ap.add_argument("--embedding-model", default="gemini-embedding-001")
    ap.add_argument("--similarity-threshold", type=float, default=0.6, help="their entity-alignment default")
    ap.add_argument("--as-released", action="store_true", help="released kNN retrieval and demo pool")
    ap.add_argument("--docs", help="comma-separated document ids")
    a = ap.parse_args(argv)

    os.environ["GEMINI_API_KEY"] = C.api_key("GEMINI_API_KEY")      # embeddings (entity alignment)
    if a.provider == "Anthropic":
        os.environ["ANTHROPIC_API_KEY"] = C.api_key("ANTHROPIC_API_KEY")
    try:
        from ctinexus.utils import model_utils
        from ctinexus.utils.gradio_utils import (get_config, run_entity_alignment, run_entity_tagging,
                                                 run_intel_extraction, run_link_prediction)
    except ImportError:
        sys.exit("ctinexus is not installed in this environment: run this script with "
                 "poetry -P ctinexus_env run python -m ctikg.run_ctinexus_baseline (see README)")

    model_utils.check_api_key()
    model_utils.MODELS.setdefault(a.provider, {})[a.model] = "benchmark model"
    model_utils.EMBEDDING_MODELS.setdefault("Gemini", {})[a.embedding_model] = "benchmark embedding"
    n_pool = prepare_pool()
    patch_ctinexus(a.as_released)
    print(f"[ctinexus] {a.provider} / {a.model} | demo pool: "
          + ("released data/demo (with test leakage), released kNN" if a.as_released
             else f"{n_pool} demo files without test files, query-based kNN"))

    def cfg(model=None, emb=None, thr=None):
        c = get_config(f"{a.provider}/{model}" if model else None, f"Gemini/{emb}" if emb else None, thr)
        if not a.as_released:
            c.demoSet = SENTINEL
        if model and a.provider == "Anthropic":
            # their Anthropic branch passes config.model straight to litellm: the prefix makes litellm route it
            # to the Anthropic API even when its model list does not know this model name yet
            c.model = f"anthropic/{model}"
        return c

    suffix = "-asreleased" if a.as_released else ""
    docs = data_ctinexus.load_split("test", a.docs.split(",") if a.docs else None)
    for run in range(a.first_run, a.first_run + a.runs):
        dirs = {k: os.path.join(C.RESULTS_DIR, "ctinexus", a.model, f"ctinexus-{k}{suffix}", f"run{run}")
                for k in ("IE+ET+EA", "IE+ET+EA+LP")}
        for d in dirs.values():
            os.makedirs(os.path.join(d, "raw"), exist_ok=True)
        for i, doc in enumerate(docs, 1):
            raw_path = os.path.join(dirs["IE+ET+EA+LP"], "raw", f"{doc['id']}.json")
            if os.path.exists(raw_path):                 # resume
                with open(raw_path) as f:
                    result = json.load(f)
            else:
                print(f"[ctinexus | run {run}] {i}/{len(docs)} {doc['id']}")
                r = run_intel_extraction(cfg(a.model), doc["text"])
                r = run_entity_tagging(cfg(a.model), r)
                ea = cfg(emb=a.embedding_model, thr=a.similarity_threshold)
                ea.similarity_threshold = a.similarity_threshold
                r = run_entity_alignment(ea, r)
                result = run_link_prediction(cfg(a.model), r)
                with open(raw_path, "w") as f:
                    json.dump(result, f, indent=1, default=str)
            for key, links in (("IE+ET+EA", False), ("IE+ET+EA+LP", True)):
                with open(os.path.join(dirs[key], f"{doc['id']}.json"), "w") as f:
                    json.dump({"doc": doc["id"], "triples": to_triples(result, links)}, f, indent=1)
    print("done -> poetry run python -m ctikg.evaluate --benchmark ctinexus")


if __name__ == "__main__":
    main()
