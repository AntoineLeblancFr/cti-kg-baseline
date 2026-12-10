#!/usr/bin/env bash
# Prompt v2 for ChronoCTI = v1 + MITRE ATT&CK technique descriptions + ChronoCTI's own relation definitions
# and temporal cue words. Run from the repository root:  bash ctikg/run_prompt_v2.sh   (resumable)
set -e
RUN="poetry run python -m ctikg.run_benchmark --benchmark chronocti"
EVAL="poetry run python -m ctikg.evaluate --benchmark chronocti"

echo "=== A. Dev check (12 train reports, ~170 calls): v1 vs v2, few-shot, semantic chunking"
$RUN --split dev --prompt-version 1 --strategy fewshot --chunking semantic
$RUN --split dev --prompt-version 2 --strategy fewshot --chunking semantic
$EVAL --split dev

echo "=== B. Eval reports (~1,000 calls): v2, few-shot and CoT, semantic chunking, end-to-end and oracle"
$RUN --prompt-version 2 --strategy fewshot,cot --chunking semantic --with-oracle --runs 1
$EVAL
