"""Our pipeline, parameterised by the target vocabulary:
chunking -> stateless per-chunk LLM extraction -> parsing -> document-level reconciliation (task.merge).

Chunks are extracted independently (stateless prompts), so the LLM calls of all chunks of all
documents can run in parallel without changing the result: `run_documents` does that with a thread
pool, then merges each document in chunk order.
"""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .llm import FatalAPIError
from .prompts import build_prompt, parse_response
from .text_utils import make_chunks


def _extract(llm, prompt, run_id):
    t0 = time.time()
    try:
        raw = llm(prompt, run_id=run_id)
        parsed, err = parse_response(raw)
    except FatalAPIError:
        raise
    except Exception as e:     # API failure after retries: the chunk counts as empty (and is redone on resume)
        raw, parsed, err = None, None, f"api error: {type(e).__name__}: {e}"
    return raw, parsed, err, time.time() - t0


def _finish(doc, task, chunks, results):
    records, parsed_all = [], []
    for i, (chunk, (raw, parsed, err, _)) in enumerate(zip(chunks, results)):
        if err and not err.startswith("refusal"):
            print(f"    [!] {doc['id']} chunk {i}: {err}")
        parsed_all.append(parsed)
        records.append({"chunk": i, "text": chunk, "raw": raw, "parse_error": err})
    graph = task.merge(parsed_all)
    graph.update({"doc": doc["id"], "n_chunks": len(chunks),
                  "parse_failures": sum(1 for r in records if r["parse_error"]),
                  "refusals": sum(1 for r in records if str(r["parse_error"] or "").startswith("refusal")),
                  "chunks": records})
    return graph


def run_documents(docs, task, llm, strategy="cot", chunking="semantic", run_id=0, offline=False,
                  workers=8, on_done=None, label=""):
    """Process a list of documents; returns {doc id: graph}. on_done(doc, graph) is called as soon as a
    document is complete (to write it to disk)."""
    plans = []
    for doc in docs:                                         # chunking first (local, fast)
        chunks = make_chunks(doc["text"], chunking, offline=offline)
        plans.append((doc, chunks, [build_prompt(task, c, i, strategy, doc=doc) for i, c in enumerate(chunks)]))
    total = sum(len(p[1]) for p in plans)
    results = {d["id"]: [None] * len(c) for d, c, _ in plans}
    left = {d["id"]: len(c) for d, c, _ in plans}
    graphs, done, t0 = {}, 0, time.time()
    pool = ThreadPoolExecutor(max_workers=max(1, workers))
    try:
        futures = {pool.submit(_extract, llm, prompt, run_id): (doc, i)
                   for doc, _, prompts in plans for i, prompt in enumerate(prompts)}
        by_id = {d["id"]: (d, c) for d, c, _ in plans}
        for fut in as_completed(futures):
            doc, i = futures[fut]
            results[doc["id"]][i] = fut.result()
            done += 1
            left[doc["id"]] -= 1
            if left[doc["id"]] == 0:
                elapsed = time.time() - t0
                eta = elapsed / done * (total - done)
                print(f"  {label}{doc['id']:10s} done | calls {done}/{total} | elapsed {elapsed / 60:5.1f} min, "
                      f"ETA {eta / 60:5.1f} min", flush=True)
                d, chunks = by_id[doc["id"]]
                graphs[d["id"]] = _finish(d, task, chunks, results[d["id"]])
                if on_done:
                    on_done(d, graphs[d["id"]])
    except BaseException:                    # fatal API error or Ctrl-C: drop the queued calls and stop
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    pool.shutdown()
    return graphs


def run_document(doc, task, llm, strategy="cot", chunking="semantic", run_id=0, offline=False):
    """Single document, sequential (used by the tests)."""
    chunks = make_chunks(doc["text"], chunking, offline=offline)
    results = [_extract(llm, build_prompt(task, c, i, strategy, doc=doc), run_id) for i, c in enumerate(chunks)]
    return _finish(doc, task, chunks, results)
