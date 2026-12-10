### TACTIC-KG protocol, CTINexus explicit gold, all reports of each system

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 11 | 1 | 52.4 | 72.1 | 60.0 | 46.0 | 63.4 [54, 72] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 11 | 1 | 51.3 | 72.1 | 59.2 | 45.0 | 62.6 [54, 70] |
| ours-cot-none [claude-haiku-5-5] | 11 | 1 | 10.2 | 15.5 | 12.1 | 9.1 | 27.5 [0, 47] |
| ours-fewshot-none [claude-haiku-5-5] | 11 | 1 | 49.4 | 77.7 | 58.6 | 45.1 | 61.4 [54, 68] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 11 | 1 | 55.6 | 78.2 | 64.1 | 51.8 | 64.5 [57, 72] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 11 | 1 | 55.4 | 78.2 | 63.9 | 51.7 | 64.3 [57, 72] |
| ours-cot-none [claude-opus-5-5] | 11 | 1 | 62.3 | 76.7 | 68.4 | 57.7 | 68.8 [60, 77] |
| ours-fewshot-none [claude-opus-5-5] | 11 | 1 | 60.0 | 79.1 | 67.8 | 54.6 | 68.6 [58, 76] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 11 | 1 | 75.0 | 68.9 | 71.6 | 56.3 | 71.5 [62, 80] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 11 | 1 | 74.0 | 68.9 | 71.1 | 56.7 | 71.0 [62, 79] |
| ours-cot-none [gemini-3.1-flash-lite] | 11 | 1 | 67.1 | 73.0 | 69.6 | 60.0 | 69.2 [59, 79] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 64.4 | 75.7 | 68.7 | 58.8 | 67.7 [58, 78] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 11 | 1 | 75.0 | 69.6 | 71.8 | 56.5 | 71.6 [65, 77] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 69.4 | 69.4 | 68.1 | 54.6 | 67.5 [54, 77] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 82.9 | 36.4 | 50.1 | 35.1 | 49.7 [42, 58] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 81.7 | 36.4 | 49.9 | 34.9 | 49.4 [42, 58] |
| ours-cot-none [gemini-4-neon] | 11 | 1 | 70.7 | 56.6 | 62.2 | 48.2 | 62.2 [51, 71] |
| ours-fewshot-none [gemini-4-neon] | 11 | 1 | 80.7 | 46.9 | 55.1 | 42.2 | 58.2 [44, 70] |

### TACTIC-KG protocol, CTINexus explicit gold, the 8 reports common to all systems

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 8 | 1 | 49.7 | 72.2 | 58.3 | 44.6 | 63.4 [51, 73] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 8 | 1 | 49.0 | 72.2 | 57.8 | 44.0 | 62.9 [51, 72] |
| ours-cot-none [claude-haiku-5-5] | 8 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 [0, 0] |
| ours-fewshot-none [claude-haiku-5-5] | 8 | 1 | 51.5 | 77.6 | 59.7 | 47.9 | 64.3 [52, 71] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 8 | 1 | 56.9 | 80.6 | 66.0 | 53.4 | 66.9 [57, 76] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 8 | 1 | 56.7 | 80.6 | 65.8 | 53.2 | 66.7 [57, 76] |
| ours-cot-none [claude-opus-5-5] | 8 | 1 | 64.5 | 78.6 | 70.4 | 61.1 | 71.4 [62, 78] |
| ours-fewshot-none [claude-opus-5-5] | 8 | 1 | 61.5 | 81.5 | 69.7 | 56.7 | 70.9 [59, 79] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 8 | 1 | 77.4 | 72.9 | 74.8 | 59.0 | 75.6 [67, 82] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 8 | 1 | 75.9 | 72.9 | 74.1 | 59.7 | 74.9 [67, 81] |
| ours-cot-none [gemini-3.1-flash-lite] | 8 | 1 | 71.7 | 76.7 | 73.9 | 64.4 | 74.1 [63, 84] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 66.7 | 78.9 | 71.2 | 61.5 | 70.2 [58, 82] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 8 | 1 | 78.5 | 71.9 | 74.5 | 59.5 | 75.0 [70, 80] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 75.4 | 76.0 | 73.9 | 59.6 | 73.5 [68, 80] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 82.9 | 36.4 | 50.1 | 35.1 | 49.7 [42, 58] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 81.7 | 36.4 | 49.9 | 34.9 | 49.4 [42, 58] |
| ours-cot-none [gemini-4-neon] | 8 | 1 | 73.9 | 59.4 | 65.2 | 50.7 | 64.9 [57, 73] |
| ours-fewshot-none [gemini-4-neon] | 8 | 1 | 78.4 | 45.5 | 52.5 | 41.1 | 56.6 [37, 73] |

Published on TEST0 (TACTIC-KG, Table 2; F1 / GraphSim, %): CTINexus + DeepSeek-V3.1 (671B) 74 / 56; CTINexus + Devstral-2 (123B) 73 / 60; TACTIC-KG Ministral-3-3B + LoRA 73 / 62; TACTIC-KG Ministral-3-8B + LoRA 77 / 62.
Gold: 11 reports, 152 triples (CTINexus explicit gold). Encoder: sentence-transformers/all-MiniLM-L12-v2, threshold 0.6. Predicted entities: merged entity names. P/R/F1/GraphSim are means of per-document scores (their averaging); micro F1 pools the counts over documents.
