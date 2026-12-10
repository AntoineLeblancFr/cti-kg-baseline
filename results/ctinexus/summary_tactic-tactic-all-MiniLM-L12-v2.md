### TACTIC-KG protocol, TACTIC-KG TEST0 gold, all reports of each system

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 11 | 1 | 61.5 | 78.0 | 68.2 | 55.1 | 72.5 [64, 78] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 11 | 1 | 61.0 | 79.0 | 68.2 | 55.1 | 72.8 [65, 78] |
| ours-cot-none [claude-haiku-5-5] | 11 | 1 | 10.5 | 15.0 | 12.2 | 8.8 | 26.9 [0, 47] |
| ours-fewshot-none [claude-haiku-5-5] | 11 | 1 | 52.5 | 77.0 | 60.9 | 46.0 | 64.1 [56, 71] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 11 | 1 | 66.6 | 86.7 | 74.5 | 62.8 | 75.1 [70, 79] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 11 | 1 | 66.4 | 86.7 | 74.3 | 62.5 | 74.9 [70, 79] |
| ours-cot-none [claude-opus-5-5] | 11 | 1 | 63.9 | 72.7 | 67.7 | 57.5 | 68.2 [59, 76] |
| ours-fewshot-none [claude-opus-5-5] | 11 | 1 | 62.2 | 76.1 | 68.3 | 56.1 | 69.0 [58, 77] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 11 | 1 | 84.8 | 71.7 | 77.5 | 63.0 | 77.9 [71, 85] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 11 | 1 | 84.4 | 72.3 | 77.7 | 63.2 | 78.0 [71, 84] |
| ours-cot-none [gemini-3.1-flash-lite] | 11 | 1 | 68.5 | 69.4 | 68.5 | 59.6 | 67.9 [58, 79] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 66.9 | 73.3 | 69.4 | 59.5 | 68.2 [59, 78] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 11 | 1 | 76.3 | 66.1 | 70.5 | 54.2 | 70.1 [64, 76] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 11 | 1 | 71.5 | 66.4 | 68.0 | 54.1 | 67.5 [55, 76] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 84.5 | 34.7 | 48.9 | 34.5 | 50.3 [41, 59] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 83.1 | 34.7 | 48.7 | 34.3 | 50.0 [41, 59] |
| ours-cot-none [gemini-4-neon] | 11 | 1 | 75.3 | 55.7 | 63.4 | 48.7 | 63.8 [54, 73] |
| ours-fewshot-none [gemini-4-neon] | 11 | 1 | 83.6 | 45.5 | 54.7 | 41.2 | 57.0 [42, 68] |

### TACTIC-KG protocol, TACTIC-KG TEST0 gold, the 8 reports common to all systems

| system | docs | runs | P | R | F1 | GraphSim | micro F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 8 | 1 | 58.6 | 77.7 | 66.4 | 53.2 | 72.7 [61, 79] |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 8 | 1 | 58.3 | 78.3 | 66.4 | 53.2 | 72.9 [61, 79] |
| ours-cot-none [claude-haiku-5-5] | 8 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 [0, 0] |
| ours-fewshot-none [claude-haiku-5-5] | 8 | 1 | 55.4 | 77.0 | 62.6 | 48.9 | 67.9 [57, 76] |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 8 | 1 | 67.0 | 87.4 | 75.3 | 64.3 | 76.3 [69, 81] |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 8 | 1 | 66.6 | 87.4 | 75.0 | 63.9 | 76.0 [69, 81] |
| ours-cot-none [claude-opus-5-5] | 8 | 1 | 66.6 | 74.3 | 69.9 | 60.7 | 71.0 [61, 78] |
| ours-fewshot-none [claude-opus-5-5] | 8 | 1 | 63.9 | 78.0 | 70.1 | 57.6 | 71.3 [59, 80] |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 8 | 1 | 83.1 | 71.7 | 76.8 | 61.7 | 77.6 [70, 86] |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 8 | 1 | 82.5 | 72.6 | 77.1 | 62.0 | 77.8 [70, 85] |
| ours-cot-none [gemini-3.1-flash-lite] | 8 | 1 | 73.6 | 72.6 | 72.8 | 63.6 | 72.6 [62, 83] |
| ours-cot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 70.1 | 76.5 | 72.6 | 62.2 | 71.4 [61, 83] |
| ours-fewshot-none [gemini-3.1-flash-lite] | 8 | 1 | 79.5 | 67.3 | 72.5 | 56.1 | 72.5 [66, 78] |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 8 | 1 | 77.5 | 72.1 | 73.6 | 58.7 | 73.0 [68, 78] |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 1 | 84.5 | 34.7 | 48.9 | 34.5 | 50.3 [41, 59] |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 1 | 83.1 | 34.7 | 48.7 | 34.3 | 50.0 [41, 59] |
| ours-cot-none [gemini-4-neon] | 8 | 1 | 79.3 | 58.5 | 66.6 | 51.1 | 66.7 [60, 73] |
| ours-fewshot-none [gemini-4-neon] | 8 | 1 | 82.4 | 44.2 | 52.4 | 40.2 | 55.7 [36, 71] |

Published on TEST0 (TACTIC-KG, Table 2; F1 / GraphSim, %): CTINexus + DeepSeek-V3.1 (671B) 74 / 56; CTINexus + Devstral-2 (123B) 73 / 60; TACTIC-KG Ministral-3-3B + LoRA 73 / 62; TACTIC-KG Ministral-3-8B + LoRA 77 / 62.
Gold: 11 reports, 164 triples (TACTIC-KG TEST0 gold). Encoder: sentence-transformers/all-MiniLM-L12-v2, threshold 0.6. Predicted entities: surface mentions. P/R/F1/GraphSim are means of per-document scores (their averaging); micro F1 pools the counts over documents.
