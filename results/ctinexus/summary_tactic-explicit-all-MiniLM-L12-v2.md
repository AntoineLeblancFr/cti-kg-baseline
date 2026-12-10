### TACTIC-KG protocol, CTINexus explicit gold, all reports of each system

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 11 | 1 | 59.3 | 80.4 | 67.4 | 54.4 | 72.1 [64, 79] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 11 | 1 | 58.2 | 80.4 | 66.6 | 53.3 | 71.3 [64, 77] |
| ours-cot-none [claude-haiku-5-5] | 11 | 1 | 10.2 | 15.5 | 12.1 | 9.1 | 27.5 [0, 47] |
| ours-fewshot-none [claude-haiku-5-5] | 11 | 1 | 49.4 | 77.7 | 58.6 | 45.1 | 61.4 [54, 68] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 11 | 1 | 63.4 | 88.4 | 72.8 | 59.7 | 73.8 [67, 79] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 11 | 1 | 63.2 | 88.4 | 72.6 | 59.5 | 73.6 [67, 79] |
| ours-cot-none [claude-opus-5-5] | 11 | 1 | 62.3 | 76.7 | 68.4 | 57.7 | 68.8 [60, 77] |
| ours-fewshot-none [claude-opus-5-5] | 11 | 1 | 60.0 | 79.1 | 67.8 | 54.6 | 68.6 [58, 76] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 11 | 1 | 83.7 | 76.5 | 79.7 | 64.3 | 80.4 [73, 87] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 11 | 1 | 82.5 | 76.5 | 79.1 | 64.6 | 79.9 [73, 86] |
| ours-cot-none [gemini-3.1-flash-lite] | 11 | 1 | 67.1 | 73.0 | 69.6 | 60.0 | 69.2 [59, 79] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 64.4 | 75.7 | 68.7 | 58.8 | 67.7 [58, 78] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 11 | 1 | 75.0 | 69.6 | 71.8 | 56.5 | 71.6 [65, 77] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 69.4 | 69.4 | 68.1 | 54.6 | 67.5 [54, 77] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 84.5 | 38.4 | 52.4 | 36.5 | 53.6 [42, 64] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 83.1 | 38.4 | 52.2 | 36.3 | 53.2 [42, 63] |
| ours-cot-none [gemini-4-neon] | 11 | 1 | 70.7 | 56.6 | 62.2 | 48.2 | 62.2 [51, 71] |
| ours-fewshot-none [gemini-4-neon] | 11 | 1 | 80.7 | 46.9 | 55.1 | 42.2 | 58.2 [44, 70] |

### TACTIC-KG protocol, CTINexus explicit gold, the 8 reports common to all systems

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 8 | 1 | 55.7 | 79.7 | 64.8 | 52.3 | 71.5 [59, 80] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 8 | 1 | 54.9 | 79.7 | 64.3 | 51.7 | 71.0 [59, 79] |
| ours-cot-none [claude-haiku-5-5] | 8 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 [0, 0] |
| ours-fewshot-none [claude-haiku-5-5] | 8 | 1 | 51.5 | 77.6 | 59.7 | 47.9 | 64.3 [52, 71] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 8 | 1 | 63.1 | 89.3 | 73.2 | 60.2 | 74.6 [66, 82] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 8 | 1 | 62.8 | 89.3 | 72.9 | 59.9 | 74.3 [66, 81] |
| ours-cot-none [claude-opus-5-5] | 8 | 1 | 64.5 | 78.6 | 70.4 | 61.1 | 71.4 [62, 78] |
| ours-fewshot-none [claude-opus-5-5] | 8 | 1 | 61.5 | 81.5 | 69.7 | 56.7 | 70.9 [59, 79] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 8 | 1 | 82.6 | 78.1 | 80.0 | 63.7 | 81.3 [72, 90] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 8 | 1 | 81.0 | 78.1 | 79.2 | 64.1 | 80.6 [72, 88] |
| ours-cot-none [gemini-3.1-flash-lite] | 8 | 1 | 71.7 | 76.7 | 73.9 | 64.4 | 74.1 [63, 84] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 66.7 | 78.9 | 71.2 | 61.5 | 70.2 [58, 82] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 8 | 1 | 78.5 | 71.9 | 74.5 | 59.5 | 75.0 [70, 80] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 75.4 | 76.0 | 73.9 | 59.6 | 73.5 [68, 80] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 84.5 | 38.4 | 52.4 | 36.5 | 53.6 [42, 64] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 83.1 | 38.4 | 52.2 | 36.3 | 53.2 [42, 63] |
| ours-cot-none [gemini-4-neon] | 8 | 1 | 73.9 | 59.4 | 65.2 | 50.7 | 64.9 [57, 73] |
| ours-fewshot-none [gemini-4-neon] | 8 | 1 | 78.4 | 45.5 | 52.5 | 41.1 | 56.6 [37, 73] |

Published on TEST0 (TACTIC-KG, Table 2; F1 / GraphSim, %): CTINexus + DeepSeek-V3.1 (671B) 74 / 56; CTINexus + Devstral-2 (123B) 73 / 60; TACTIC-KG Ministral-3-3B + LoRA 73 / 62; TACTIC-KG Ministral-3-8B + LoRA 77 / 62.
Gold: 11 reports, 152 triples (CTINexus explicit gold). Encoder: sentence-transformers/all-MiniLM-L12-v2, threshold 0.6. Predicted entities: surface mentions. P/R/F1/GraphSim are means of per-document scores (their averaging); micro F1 pools the counts over documents.
