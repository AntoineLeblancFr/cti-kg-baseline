# Does Building CTI Knowledge Graphs Require Complex LLM Pipelines?

Code, prompts, cached model outputs and analysis scripts of the AINA 2027 paper
*Does Building Cyber Threat Intelligence Knowledge Graphs Require Complex LLM Pipelines?
A Baseline on Static and Temporal Benchmarks* (A. Leblanc, C. Sauvonnet, N. Ben Rabah, B. Le Grand).

The pipeline is training-free: it splits a report into chunks, extracts entities and relations from each
chunk with one LLM call and a single worked example, and merges the chunk graphs. Its target vocabulary is
a parameter, which lets the same code run on two public benchmarks against the systems that introduced them:

| benchmark | task | baseline | gold |
|---|---|---|---|
| CTINexus | static triples, open relations | CTINexus, run with the same LLM | 11 test reports, 152 explicit triples |
| ChronoCTI | temporal relations (NEXT, OVERLAP, CONCURRENT) between 120 ATT&CK techniques | ChronoCTI's published graphs | 21 eval reports, 525 labelled pairs |

Every LLM answer used in the paper is in `cache/`, and every prediction in `results/`, so **all tables can be
recomputed without an API key**.

## Layout

```
ctikg/                 the pipeline and the evaluation harness (Python package)
  pipeline.py          chunking -> one stateless LLM call per chunk -> parsing -> merging
  tasks.py             the two vocabularies, guidelines, worked examples and merge rules
  prompts.py           the prompt skeleton (few-shot and CoT) and the answer parser
  text_utils.py        sentence splitting, semantic / fixed chunking, string similarity
  llm.py               Gemini and Claude clients with a disk cache (cache/<model>/<hash>.json)
  metrics.py           ChronoCTI scores, CTINexus soft match, LLM judge, TACTIC-KG metric
  evaluate.py          scores every system in results/ and writes the summary tables
  run_benchmark.py     runs our pipeline (needs an API key unless the answers are cached)
  run_ctinexus_baseline.py   runs the released CTINexus code with our model (own environment)
  analysis_*.py, refusals.py, check_tactic_data.py, blind_next_check.py   analyses of the paper
  reference/           the original chunker, kept to test that ctikg reproduces it
data/chronocti/        ChronoCTI gold, texts and published graphs (Apache-2.0, see its README)
cache/                 all LLM answers (pipeline runs and judges)
results/               all predictions, summary tables and analyses
ctinexus_env/          separate Poetry environment for the CTINexus baseline
scripts/fetch_external.sh  clones CTINexus and TACTIC-KG into external/ at the commits we used
```

## Installation

Python 3.10 or later and [Poetry](https://python-poetry.org/):

```bash
poetry install
poetry run python -m nltk.downloader punkt punkt_tab
bash scripts/fetch_external.sh          # CTINexus data and code, TACTIC-KG data -> external/
```

API keys are needed only to call a model again. Put them in a `.env` file at the root (see `.env.example`;
`.env` is git-ignored) or export them as environment variables.

## Checking the installation

```bash
poetry run python -m ctikg.selftest     # data, prompts, parser, end-to-end run with a fake LLM; no API call
```

## Reproducing the paper from the cached outputs

| paper | command | output |
|---|---|---|
| Table 2, Table 3 (ChronoCTI) | `poetry run python -m ctikg.evaluate --benchmark chronocti` | `results/chronocti/summary.md` |
| Table 1, Table 3 (CTINexus judge) | `poetry run python -m ctikg.evaluate --benchmark ctinexus --judge --judge-provider claude --judge-model claude-opus-5-5` | `results/ctinexus/summary_judge-claude-opus-5-5.md` |
| Paired tests, refusals, CoT without refusals, cost, pruning | `poetry run python -m ctikg.analysis_reviewer` | `results/analysis_reviewer.md` |
| Refusal rates | `poetry run python -m ctikg.refusals` | printed |
| Extra NEXT links (Section 5.2) | `poetry run python -m ctikg.analysis_next` | `results/chronocti/analysis/` |
| TACTIC-KG data checks (Section 5.4) | `poetry run python -m ctikg.check_tactic_data` | `results/ctinexus/analysis/tactic_data.md` |
| TACTIC-KG metric, Table 4 (Section 5.4) | `poetry run python -m ctikg.evaluate --benchmark ctinexus --tactic --tactic-gold explicit [--tactic-canonical]` then `poetry run python -m ctikg.analysis_tactic --gold explicit [--canonical]` | `results/ctinexus/summary_tactic-*.md`, `results/ctinexus/analysis/` |
| Prompt v2 on training reports (Section 4) | `poetry run python -m ctikg.evaluate --benchmark chronocti --split dev` | `results/chronocti-dev/summary.md` |

The TACTIC-KG metric and the strict soft match download small sentence encoders from Hugging Face on first
use; add `--offline` to `evaluate` to use difflib instead (the judge scores do not change).

## Running the models again

```bash
# our pipeline (Gemini 3.1 Flash-Lite by default, see ctikg/config.py)
poetry run python -m ctikg.run_benchmark --benchmark chronocti --strategy cot,fewshot --chunking semantic,fixed,none --runs 3
poetry run python -m ctikg.run_benchmark --benchmark ctinexus --strategy cot,fewshot --chunking none
poetry run python -m ctikg.run_benchmark --benchmark chronocti --dry-run      # first prompt and call count, no API

# the CTINexus baseline, with its own environment (CTINexus requires Python 3.13)
poetry -P ctinexus_env install
poetry -P ctinexus_env run python -m ctikg.run_ctinexus_baseline --runs 3
```

Runs resume where they stopped, and cached answers are never paid twice. `--provider claude --model
claude-opus-5-5` selects another model. Our two fixes to CTINexus (no test reports in the demonstration pool,
demonstrations ranked by similarity to the query) are described in `ctikg/run_ctinexus_baseline.py`;
`--as-released` keeps the released behaviour.

## Third-party data and code

- ChronoCTI (Rahman et al., ICDM 2024), Apache-2.0: files in `data/chronocti/`.
- CTINexus (Cheng et al., EuroS&P 2025), MIT: cloned into `external/ctinexus` by `scripts/fetch_external.sh`.
- TACTIC-KG (Bouchiha and Blanc, ESORICS 2026): cloned into `external/TACTIC-KG`, used only for the checks of
  Section 5.4.

## Citation

```bibtex
@inproceedings{leblanc2027ctikg,
  title     = {Does Building Cyber Threat Intelligence Knowledge Graphs Require Complex LLM Pipelines?
               A Baseline on Static and Temporal Benchmarks},
  author    = {Leblanc, Antoine and Sauvonnet, Cl{\'e}ment and Ben Rabah, Nourh{\`e}ne and Le Grand, B{\'e}n{\'e}dicte},
  booktitle = {Advanced Information Networking and Applications (AINA 2027)},
  year      = {2027}
}
```

This work was supported by the French National Research Agency (ANR-23-CE39-0010) and the Luxembourg National
Research Fund (INTER/ANR/23/18034502) under the ANCILE project.
