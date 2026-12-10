#!/usr/bin/env bash
# Same experiments with three more LLMs, the three models running at the same time.
# Run from the repository root:   bash ctikg/run_models.sh
# Needs: ANTHROPIC_API_KEY and GEMINI_API_KEY in .env, and `poetry add google-genai`
# (Gemini 3.1 Pro's thinking level can only be set with that SDK). Resumable: rerun after an interruption.
set -e
WORKERS=${WORKERS:-16}
mkdir -p logs
poetry run python -c "import google.genai" 2>/dev/null || { echo "Run: poetry add google-genai"; exit 1; }

run_model () {   # $1 provider for our pipeline, $2 provider for CTINexus, $3 model
  local P=$1 CP=$2 M=$3
  echo "=== $M: ChronoCTI (few-shot / CoT x semantic / none)"
  poetry run python -m ctikg.run_benchmark --benchmark chronocti --provider $P --model $M \
    --prompt-version 1 --strategy fewshot,cot --chunking semantic,none --workers $WORKERS
  echo "=== $M: CTINexus, our pipeline"
  poetry run python -m ctikg.run_benchmark --benchmark ctinexus --provider $P --model $M \
    --strategy fewshot,cot --chunking none --workers $WORKERS
  echo "=== $M: CTINexus baseline"
  poetry -P ctinexus_env run python -m ctikg.run_ctinexus_baseline --provider $CP --model $M
  echo "=== $M: finished"
}

run_model claude Anthropic claude-haiku-5-5    > logs/claude-haiku-5-5.log 2>&1 & P1=$!
run_model claude Anthropic claude-opus-5-5     > logs/claude-opus-5-5.log 2>&1 & P2=$!
run_model gemini Gemini gemini-3.1-pro-preview > logs/gemini-3.1-pro-preview.log 2>&1 & P3=$!
echo "3 models running in parallel; follow them with:  tail -f logs/*.log"
FAIL=0
for p in $P1 $P2 $P3; do wait $p || FAIL=1; done
[ $FAIL = 0 ] || echo "!! at least one model stopped with an error: see logs/ (rerun to resume)"

echo "=== Scoring"
poetry run python -m ctikg.evaluate --benchmark chronocti
poetry run python -m ctikg.evaluate --benchmark ctinexus --judge --judge-provider gemini --judge-model gemini-3.1-pro-preview
poetry run python -m ctikg.evaluate --benchmark ctinexus --judge --judge-provider claude --judge-model claude-opus-5-5
