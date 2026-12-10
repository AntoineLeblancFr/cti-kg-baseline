"""Run our pipeline on a benchmark, in that benchmark's vocabulary.

  poetry run python -m ctikg.run_benchmark --benchmark chronocti --strategy cot --chunking semantic
  poetry run python -m ctikg.run_benchmark --benchmark chronocti --strategy cot,fewshot --chunking semantic,none --runs 3
  poetry run python -m ctikg.run_benchmark --benchmark chronocti --oracle          # techniques of the report given
  poetry run python -m ctikg.run_benchmark --benchmark ctinexus --strategy cot,fewshot --chunking none
  poetry run python -m ctikg.run_benchmark --benchmark chronocti --dry-run          # first prompt + call count, no API
  # full ChronoCTI comparison in one command (2 strategies x 3 chunkings x end-to-end/oracle x 3 runs; resumable)
  poetry run python -m ctikg.run_benchmark --benchmark chronocti --strategy cot,fewshot --chunking semantic,fixed,none --with-oracle --runs 3

(from the repository root, in the project's Poetry environment). Outputs: results/<benchmark>/<model>/<system>/run<k>/<doc>.json
"""
import argparse
import json
import os
import sys
import time

from . import config as C
from . import data_chronocti, data_ctinexus
from .llm import LLM, FatalAPIError, set_max_concurrency
from .pipeline import run_documents
from .prompts import build_prompt
from .tasks import make_task
from .text_utils import make_chunks


def complete(path):
    """A saved document counts as done unless one of its chunks failed on an API error (redone then)."""
    if not os.path.exists(path):
        return False
    try:
        with open(path, encoding="utf-8") as f:
            g = json.load(f)
    except Exception:
        return False
    return not any(str(c.get("parse_error") or "").startswith("api error") for c in g.get("chunks", []))


def system_name(strategy, chunking, oracle=False, clean=True, prompt_version=1):
    return (f"ours-{strategy}-{chunking}" + ("-oracle" if oracle else "") + ("" if clean else "-noclean")
            + (f"-p{prompt_version}" if prompt_version > 1 else ""))


def results_key(benchmark, split):
    """results/<key>/: 'chronocti' for the eval split, 'chronocti-dev' for the development reports."""
    return benchmark if split in (None, "eval", "test") else f"{benchmark}-{split}"


def load_docs(benchmark, docs=None, limit=0, split=None):
    if benchmark == "chronocti":
        data = data_chronocti.load_split(split or "eval", docs)
    else:
        data = data_ctinexus.load_split("test", docs)
    return data[:limit] if limit else data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--benchmark", required=True, choices=["chronocti", "ctinexus"])
    ap.add_argument("--strategy", default="cot", help="cot, fewshot or both: cot,fewshot")
    ap.add_argument("--chunking", default="semantic", help="semantic, fixed, none (comma-separated list)")
    ap.add_argument("--runs", type=int, default=1, help="repeated runs (distinct cached calls)")
    ap.add_argument("--first-run", type=int, default=0, help="index of the first run (to add runs later)")
    ap.add_argument("--workers", type=int, default=16,
                    help="maximum simultaneous API calls in this process, all configurations together "
                         "(default 16; lower it if the provider returns rate-limit errors)")
    ap.add_argument("--oracle", action="store_true", help="ChronoCTI: give the report's gold techniques")
    ap.add_argument("--with-oracle", action="store_true",
                    help="ChronoCTI: run every configuration twice, end-to-end and with --oracle")
    ap.add_argument("--no-clean", action="store_true", help="CTINexus: skip the degree-based sanitisation")
    ap.add_argument("--prompt-version", type=int, default=1, choices=[1, 2],
                    help="ChronoCTI prompt: 1 = technique names only; 2 = + MITRE ATT&CK descriptions and "
                         "ChronoCTI's relation definitions and temporal cue words (default 1: v2 did not help on dev)")
    ap.add_argument("--split", default="eval", choices=["eval", "dev"],
                    help="ChronoCTI: eval = the 21 test reports; dev = 12 train reports used to compare prompts")
    ap.add_argument("--docs", help="comma-separated document ids (default: whole test split)")
    ap.add_argument("--limit-docs", type=int, default=0)
    ap.add_argument("--provider", help=f"default {C.PROVIDER}")
    ap.add_argument("--model", help=f"default {C.MODEL}")
    ap.add_argument("--dry-run", action="store_true", help="print the first prompt and the number of calls")
    ap.add_argument("--offline", action="store_true", help="hash encoder + difflib instead of the neural models")
    ap.add_argument("--mock", action="store_true", help="fake LLM answering an empty graph (tests)")
    a = ap.parse_args(argv)

    pv = a.prompt_version if a.benchmark == "chronocti" else 1
    docs = load_docs(a.benchmark, a.docs.split(",") if a.docs else None, a.limit_docs, a.split)
    oracle_modes = [False, True] if a.with_oracle else [a.oracle]
    task = make_task(a.benchmark, oracle=oracle_modes[0], offline=a.offline, clean=not a.no_clean, prompt_version=pv)
    strategies = [s.strip() for s in a.strategy.split(",")]
    chunkings = [c.strip() for c in a.chunking.split(",")]

    if a.dry_run:
        for ch in chunkings:
            parts = [c for d in docs for c in make_chunks(d["text"], ch, offline=a.offline)]
            n = len(parts)
            words = sum(len(c.split()) for c in parts) / max(n, 1)
            print(f"[{ch}] {len(docs)} documents -> {n} chunks (mean {words:.0f} words) -> "
                  f"{n * len(strategies) * a.runs} LLM calls")
        first = make_chunks(docs[0]["text"], chunkings[0], offline=a.offline)[0]
        print(f"prompt version {pv}, split {a.split}")
        print("\n" + "=" * 80 + "\n" + build_prompt(task, first, 0, strategies[0], doc=docs[0]))
        return

    mock = (lambda p: '<json>{"entities": [], "relations": []}</json>') if a.mock else None
    llm = LLM(a.provider, a.model, mock=mock)
    model_dir = "mock" if a.mock else llm.model
    combos = [(o, st, ch) for o in oracle_modes for st in strategies for ch in chunkings]
    print(f"{len(combos)} configurations x {a.runs} run(s): "
          + ", ".join(system_name(st, ch, o, not a.no_clean, pv) for o, st, ch in combos))
    set_max_concurrency(a.workers)

    def run_combo(oracle, strategy, chunking):
        task = make_task(a.benchmark, oracle=oracle, offline=a.offline, clean=not a.no_clean, prompt_version=pv)
        name = system_name(strategy, chunking, oracle, not a.no_clean, pv)
        base = os.path.join(C.RESULTS_DIR, results_key(a.benchmark, a.split), model_dir, name)
        os.makedirs(base, exist_ok=True)
        with open(os.path.join(base, "config.json"), "w") as f:
            json.dump({"benchmark": a.benchmark, "strategy": strategy, "chunking": chunking, "oracle": oracle,
                       "clean": not a.no_clean, "provider": llm.provider, "model": llm.model,
                       "gen_config": C.GEN_CONFIG, "model_settings": llm.settings, "theta": C.CHUNK_THETA,
                       "m": C.CHUNK_MIN_SENTENCES, "o": C.CHUNK_OVERLAP, "fixed_size": C.FIXED_CHUNK_SENTENCES,
                       "vocabulary": task.vocabulary, "example_source": task.example["source"],
                       "prompt_version": pv, "split": a.split}, f, indent=2)
        for run in range(a.first_run, a.first_run + a.runs):
            out_dir = os.path.join(base, f"run{run}")
            os.makedirs(out_dir, exist_ok=True)
            todo = [d for d in docs if not complete(os.path.join(out_dir, f"{d['id']}.json"))]
            if not todo:
                print(f"[{name} | run {run}] already complete, skipped")
                continue
            t0 = time.time()
            print(f"[{name} | run {run}] {len(todo)}/{len(docs)} documents to do")

            def save(doc, graph, out_dir=out_dir):
                with open(os.path.join(out_dir, f"{doc['id']}.json"), "w", encoding="utf-8") as f:
                    json.dump(graph, f, indent=1, ensure_ascii=False)
            run_documents(todo, task, llm, strategy, chunking, run_id=run, offline=a.offline,
                          workers=a.workers, on_done=save, label=f"{name} r{run} ")
            print(f"    [{name} | run {run}] done in {(time.time() - t0) / 60:.1f} min")

    # chunking (sentence encoder) runs once per document before the threads start, so it is not repeated
    # concurrently; then every configuration runs at the same time, the API limit being shared
    for ch in chunkings:
        for d in docs:
            make_chunks(d["text"], ch, offline=a.offline)
    from concurrent.futures import ThreadPoolExecutor
    t_all = time.time()
    with ThreadPoolExecutor(max_workers=len(combos)) as pool:
        futures = [pool.submit(run_combo, *c) for c in combos]
        for fut in futures:
            fut.result()                       # re-raises a fatal API error
    print(f"\nAll configurations done in {(time.time() - t_all) / 60:.1f} min | API calls {llm.calls}, "
          f"cache hits {llm.cache_hits}" + (f", refused by the model's safety filters: {llm.refusals}" if llm.refusals else ""))
    print(f"\nResults in {os.path.join(C.RESULTS_DIR, results_key(a.benchmark, a.split))} -> "
          f"poetry run python -m ctikg.evaluate --benchmark {a.benchmark}" + (f" --split {a.split}" if a.split == "dev" else ""))


if __name__ == "__main__":
    try:
        main()
    except FatalAPIError as e:
        sys.exit(f"\n[STOP] {e}\nThe API refuses every call (credit, key or permission). Finished documents are "
                 f"saved; fix the problem and rerun the same command to resume.")
