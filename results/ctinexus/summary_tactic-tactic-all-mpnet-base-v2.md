### TACTIC-KG protocol, TACTIC-KG TEST0 gold, all reports of each system

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 11 | 1 | 61.7 | 78.1 | 68.3 | 56.3 | 72.5 [65, 78] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 11 | 1 | 61.2 | 79.1 | 68.4 | 56.3 | 72.8 [66, 78] |
| ours-cot-none [claude-haiku-5-5] | 11 | 1 | 9.7 | 14.0 | 11.4 | 8.3 | 25.0 [0, 44] |
| ours-fewshot-none [claude-haiku-5-5] | 11 | 1 | 50.7 | 77.2 | 60.2 | 45.7 | 63.6 [53, 72] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 11 | 1 | 65.4 | 84.8 | 73.0 | 61.7 | 73.0 [70, 76] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 11 | 1 | 65.1 | 84.8 | 72.8 | 62.1 | 72.8 [70, 76] |
| ours-cot-none [claude-opus-5-5] | 11 | 1 | 63.2 | 71.6 | 66.8 | 57.4 | 67.0 [61, 73] |
| ours-fewshot-none [claude-opus-5-5] | 11 | 1 | 62.1 | 75.4 | 68.0 | 54.5 | 67.4 [61, 75] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 11 | 1 | 82.2 | 69.5 | 75.1 | 61.1 | 75.2 [68, 83] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 11 | 1 | 82.4 | 70.5 | 75.8 | 62.0 | 76.1 [69, 83] |
| ours-cot-none [gemini-3.1-flash-lite] | 11 | 1 | 64.9 | 65.9 | 65.0 | 55.0 | 64.8 [56, 75] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 64.1 | 70.2 | 66.4 | 55.2 | 65.3 [56, 75] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 11 | 1 | 72.9 | 62.8 | 67.2 | 50.9 | 66.9 [61, 73] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 71.1 | 66.1 | 67.6 | 52.1 | 68.1 [60, 74] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 77.3 | 32.1 | 45.1 | 32.6 | 45.4 [35, 57] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 76.4 | 32.1 | 44.9 | 32.5 | 45.1 [34, 57] |
| ours-cot-none [gemini-4-neon] | 11 | 1 | 75.0 | 54.6 | 62.4 | 47.0 | 62.4 [53, 71] |
| ours-fewshot-none [gemini-4-neon] | 11 | 1 | 71.5 | 42.3 | 51.0 | 36.7 | 53.0 [37, 64] |

### TACTIC-KG protocol, TACTIC-KG TEST0 gold, the 8 reports common to all systems

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 8 | 1 | 58.1 | 77.0 | 65.7 | 55.5 | 71.9 [60, 78] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 8 | 1 | 57.8 | 77.7 | 65.7 | 55.5 | 72.1 [60, 78] |
| ours-cot-none [claude-haiku-5-5] | 8 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 [0, 0] |
| ours-fewshot-none [claude-haiku-5-5] | 8 | 1 | 52.3 | 76.5 | 61.1 | 48.5 | 66.4 [49, 77] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 8 | 1 | 65.3 | 84.9 | 73.3 | 62.8 | 73.3 [69, 77] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 8 | 1 | 64.9 | 84.9 | 73.0 | 63.3 | 73.1 [69, 77] |
| ours-cot-none [claude-opus-5-5] | 8 | 1 | 65.6 | 73.5 | 69.0 | 60.5 | 69.4 [62, 76] |
| ours-fewshot-none [claude-opus-5-5] | 8 | 1 | 65.2 | 79.4 | 71.5 | 58.1 | 70.5 [65, 78] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 8 | 1 | 79.5 | 68.7 | 73.6 | 60.7 | 74.0 [66, 83] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 8 | 1 | 79.8 | 70.2 | 74.5 | 62.0 | 75.1 [66, 84] |
| ours-cot-none [gemini-3.1-flash-lite] | 8 | 1 | 69.8 | 68.8 | 69.0 | 59.2 | 69.2 [60, 80] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 66.4 | 72.6 | 68.7 | 57.7 | 67.5 [55, 80] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 8 | 1 | 77.1 | 65.2 | 70.2 | 53.1 | 69.7 [63, 76] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 76.9 | 72.7 | 73.6 | 57.1 | 73.8 [71, 77] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 77.3 | 32.1 | 45.1 | 32.6 | 45.4 [35, 57] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 76.4 | 32.1 | 44.9 | 32.5 | 45.1 [34, 57] |
| ours-cot-none [gemini-4-neon] | 8 | 1 | 76.5 | 56.6 | 64.4 | 48.8 | 63.7 [54, 73] |
| ours-fewshot-none [gemini-4-neon] | 8 | 1 | 69.2 | 42.9 | 50.7 | 36.3 | 53.4 [33, 68] |

Published on TEST0 (TACTIC-KG, Table 2; F1 / GraphSim, %): CTINexus + DeepSeek-V3.1 (671B) 74 / 56; CTINexus + Devstral-2 (123B) 73 / 60; TACTIC-KG Ministral-3-3B + LoRA 73 / 62; TACTIC-KG Ministral-3-8B + LoRA 77 / 62.
Gold: 11 reports, 164 triples (TACTIC-KG TEST0 gold). Encoder: sentence-transformers/all-mpnet-base-v2, threshold 0.6. Predicted entities: surface mentions. P/R/F1/GraphSim are means of per-document scores (their averaging); micro F1 pools the counts over documents.
