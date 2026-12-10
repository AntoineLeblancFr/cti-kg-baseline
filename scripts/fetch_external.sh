#!/usr/bin/env bash
# Clones the third-party code and data used by the harness into external/, at the commits we used.
#   CTINexus  (MIT)  : test and demonstration reports, gold triples, and the code of the baseline
#   TACTIC-KG        : its TEST0 gold and training splits (only for the TACTIC-KG checks of Section 5.4)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p external

fetch() {  # url dir commit
  if [ ! -d "external/$2/.git" ]; then
    git clone --quiet "$1" "external/$2"
  fi
  git -C "external/$2" fetch --quiet origin
  git -C "external/$2" checkout --quiet "$3"
  echo "external/$2 at $(git -C "external/$2" rev-parse --short HEAD)"
}

fetch https://github.com/peng-gao-lab/ctinexus.git ctinexus 0c688536d85eae72f6055723492b573b0a1ff865
fetch https://github.com/mohaminemed/TACTIC-KG.git TACTIC-KG d7b0b62a61f39ef1cfcf45204ab636117eb14a48
