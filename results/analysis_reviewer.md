# Offline analyses for the AINA 2027 review

## 1. ChronoCTI: refusals and CoT vs few-shot without refusals

| model | chunking | CoT chunks refused | reports with a refusal | reports kept | metric | CoT | few-shot | CoT − few-shot [95% CI] | p |
|---|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | semantic | 20/265 (8%) | 13 | all: 21 | labelled | 0.245 | 0.235 | +0.010 [-0.015, +0.035] | 0.476 |
| claude-opus-5-5 | semantic | 20/265 (8%) | 13 | all: 21 | macro3 | 0.214 | 0.217 | -0.003 [-0.042, +0.033] | 0.900 |
| claude-opus-5-5 | semantic | 20/265 (8%) | 13 | no refusal: 8 | labelled | 0.261 | 0.280 | -0.019 [-0.058, +0.023] | 0.418 |
| claude-opus-5-5 | semantic | 20/265 (8%) | 13 | no refusal: 8 | macro3 | 0.211 | 0.243 | -0.032 [-0.099, +0.040] | 0.466 |
| claude-opus-5-5 | none | 7/21 (33%) | 7 | all: 21 | labelled | 0.148 | 0.189 | -0.041 [-0.087, -0.009] | 0.012 |
| claude-opus-5-5 | none | 7/21 (33%) | 7 | all: 21 | macro3 | 0.106 | 0.143 | -0.037 [-0.071, -0.010] | 0.004 |
| claude-opus-5-5 | none | 7/21 (33%) | 7 | no refusal: 14 | labelled | 0.178 | 0.178 | +0.000 [-0.019, +0.024] | 0.950 |
| claude-opus-5-5 | none | 7/21 (33%) | 7 | no refusal: 14 | macro3 | 0.127 | 0.142 | -0.015 [-0.038, +0.014] | 0.350 |
| claude-haiku-5-5 | semantic | 242/265 (91%) | 21 | all: 21 | labelled | 0.063 | 0.200 | -0.137 [-0.166, -0.106] | 0.000 |
| claude-haiku-5-5 | semantic | 242/265 (91%) | 21 | all: 21 | macro3 | 0.044 | 0.177 | -0.133 [-0.158, -0.103] | 0.000 |
| claude-haiku-5-5 | none | 19/21 (90%) | 19 | all: 21 | labelled | 0.037 | 0.154 | -0.116 [-0.167, -0.070] | 0.000 |
| claude-haiku-5-5 | none | 19/21 (90%) | 19 | all: 21 | macro3 | 0.024 | 0.117 | -0.093 [-0.130, -0.060] | 0.000 |
| claude-haiku-5-5 | none | 19/21 (90%) | 19 | no refusal: 2 | labelled | 0.133 | 0.186 | -0.053 [-0.073, -0.034] | 0.000 |
| claude-haiku-5-5 | none | 19/21 (90%) | 19 | no refusal: 2 | macro3 | 0.086 | 0.167 | -0.080 [-0.090, -0.061] | 0.000 |
| gemini-3.1-flash-lite | semantic | 0/265 (0%) | 0 | all: 21 | labelled | 0.182 | 0.203 | -0.021 [-0.047, +0.011] | 0.188 |
| gemini-3.1-flash-lite | semantic | 0/265 (0%) | 0 | all: 21 | macro3 | 0.147 | 0.188 | -0.041 [-0.065, -0.006] | 0.022 |
| gemini-3.1-flash-lite | semantic | 0/265 (0%) | 0 | no refusal: 21 | labelled | 0.182 | 0.203 | -0.021 [-0.047, +0.011] | 0.188 |
| gemini-3.1-flash-lite | semantic | 0/265 (0%) | 0 | no refusal: 21 | macro3 | 0.147 | 0.188 | -0.041 [-0.065, -0.006] | 0.022 |
| gemini-3.1-flash-lite | none | 0/21 (0%) | 0 | all: 21 | labelled | 0.096 | 0.127 | -0.030 [-0.060, -0.003] | 0.034 |
| gemini-3.1-flash-lite | none | 0/21 (0%) | 0 | all: 21 | macro3 | 0.049 | 0.065 | -0.016 [-0.030, -0.003] | 0.010 |
| gemini-3.1-flash-lite | none | 0/21 (0%) | 0 | no refusal: 21 | labelled | 0.096 | 0.127 | -0.030 [-0.060, -0.003] | 0.034 |
| gemini-3.1-flash-lite | none | 0/21 (0%) | 0 | no refusal: 21 | macro3 | 0.049 | 0.065 | -0.016 [-0.030, -0.003] | 0.010 |
| gemini-3.1-flash-lite | fixed | 0/281 (0%) | 0 | all: 21 | labelled | 0.169 | 0.198 | -0.030 [-0.061, -0.000] | 0.048 |
| gemini-3.1-flash-lite | fixed | 0/281 (0%) | 0 | all: 21 | macro3 | 0.141 | 0.183 | -0.041 [-0.084, -0.009] | 0.006 |
| gemini-3.1-flash-lite | fixed | 0/281 (0%) | 0 | no refusal: 21 | labelled | 0.169 | 0.198 | -0.030 [-0.061, -0.000] | 0.048 |
| gemini-3.1-flash-lite | fixed | 0/281 (0%) | 0 | no refusal: 21 | macro3 | 0.141 | 0.183 | -0.041 [-0.084, -0.009] | 0.006 |
| gemini-4-neon | semantic | 0/265 (0%) | 0 | all: 21 | labelled | 0.195 | 0.199 | -0.004 [-0.025, +0.020] | 0.794 |
| gemini-4-neon | semantic | 0/265 (0%) | 0 | all: 21 | macro3 | 0.137 | 0.141 | -0.004 [-0.021, +0.015] | 0.738 |
| gemini-4-neon | semantic | 0/265 (0%) | 0 | no refusal: 21 | labelled | 0.195 | 0.199 | -0.004 [-0.025, +0.020] | 0.794 |
| gemini-4-neon | semantic | 0/265 (0%) | 0 | no refusal: 21 | macro3 | 0.137 | 0.141 | -0.004 [-0.021, +0.015] | 0.738 |
| gemini-4-neon | none | 0/21 (0%) | 0 | all: 21 | labelled | 0.011 | 0.018 | -0.007 [-0.029, +0.008] | 0.514 |
| gemini-4-neon | none | 0/21 (0%) | 0 | all: 21 | macro3 | 0.005 | 0.009 | -0.004 [-0.015, +0.004] | 0.514 |
| gemini-4-neon | none | 0/21 (0%) | 0 | no refusal: 21 | labelled | 0.011 | 0.018 | -0.007 [-0.029, +0.008] | 0.514 |
| gemini-4-neon | none | 0/21 (0%) | 0 | no refusal: 21 | macro3 | 0.005 | 0.009 | -0.004 [-0.015, +0.004] | 0.514 |

## 2. CTINexus, LLM judge (Claude Opus 5.5), run0 of each system

| model | system | reports | triples/report | judge P | judge R | judge F1 |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | ctinexus-IE+ET+EA | 11 | 17.5 | 0.365 | 0.461 | 0.407 |
| claude-opus-5-5 | ctinexus-IE+ET+EA | 11 | 19.5 | 0.383 | 0.539 | 0.448 |
| gemini-3.1-flash-lite | ctinexus-IE+ET+EA | 11 | 12.6 | 0.576 | 0.526 | 0.550 |
| gemini-4-neon | ctinexus-IE+ET+EA | 8 | 5.8 | 0.522 | 0.224 | 0.314 |
| claude-haiku-5-5 | ctinexus-IE+ET+EA+LP | 11 | 17.8 | 0.362 | 0.467 | 0.408 |
| claude-opus-5-5 | ctinexus-IE+ET+EA+LP | 11 | 19.5 | 0.391 | 0.553 | 0.458 |
| gemini-3.1-flash-lite | ctinexus-IE+ET+EA+LP | 11 | 12.8 | 0.574 | 0.533 | 0.553 |
| gemini-4-neon | ctinexus-IE+ET+EA+LP | 8 | 5.9 | 0.511 | 0.224 | 0.312 |
| claude-haiku-5-5 | ours-cot-none | 11 | 4.7 | 0.519 | 0.178 | 0.265 |
| claude-opus-5-5 | ours-cot-none | 11 | 16.8 | 0.589 | 0.717 | 0.647 |
| gemini-3.1-flash-lite | ours-cot-none | 11 | 15.1 | 0.566 | 0.618 | 0.591 |
| gemini-4-neon | ours-cot-none | 11 | 10.7 | 0.653 | 0.507 | 0.570 |
| gemini-3.1-flash-lite | ours-cot-semantic | 11 | 16.8 | 0.503 | 0.612 | 0.552 |
| claude-haiku-5-5 | ours-fewshot-none | 11 | 20.5 | 0.394 | 0.586 | 0.471 |
| claude-opus-5-5 | ours-fewshot-none | 11 | 18.3 | 0.552 | 0.730 | 0.629 |
| gemini-3.1-flash-lite | ours-fewshot-none | 11 | 13.1 | 0.688 | 0.651 | 0.669 |
| gemini-4-neon | ours-fewshot-none | 11 | 7.7 | 0.565 | 0.316 | 0.405 |
| gemini-3.1-flash-lite | ours-fewshot-semantic | 11 | 14.2 | 0.622 | 0.638 | 0.630 |

Paired (pooled judge F1, reports processed by both):

| model | a | b | reports | a | b | a − b [95% CI] | p |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | ours-fewshot-none | ctinexus-IE+ET+EA+LP | 11 | 0.471 | 0.408 | +0.063 [-0.078, +0.199] | 0.422 |
| claude-haiku-5-5 | ours-cot-none | ctinexus-IE+ET+EA+LP | 11 | 0.265 | 0.408 | -0.143 [-0.430, +0.055] | 0.182 |
| claude-haiku-5-5 | ours-cot-none | ours-fewshot-none | 11 | 0.265 | 0.471 | -0.206 [-0.488, -0.035] | 0.016 |
| claude-opus-5-5 | ours-fewshot-none | ctinexus-IE+ET+EA+LP | 11 | 0.629 | 0.458 | +0.171 [+0.033, +0.309] | 0.016 |
| claude-opus-5-5 | ours-cot-none | ctinexus-IE+ET+EA+LP | 11 | 0.647 | 0.458 | +0.189 [+0.101, +0.284] | 0.000 |
| claude-opus-5-5 | ours-cot-none | ours-fewshot-none | 11 | 0.647 | 0.629 | +0.018 [-0.063, +0.095] | 0.662 |
| gemini-3.1-flash-lite | ours-fewshot-none | ctinexus-IE+ET+EA+LP | 11 | 0.669 | 0.553 | +0.116 [+0.011, +0.208] | 0.032 |
| gemini-3.1-flash-lite | ours-cot-none | ctinexus-IE+ET+EA+LP | 11 | 0.591 | 0.553 | +0.038 [-0.084, +0.150] | 0.490 |
| gemini-3.1-flash-lite | ours-cot-none | ours-fewshot-none | 11 | 0.591 | 0.669 | -0.078 [-0.221, +0.026] | 0.232 |
| gemini-4-neon | ours-fewshot-none | ctinexus-IE+ET+EA+LP | 8 | 0.410 | 0.312 | +0.098 [-0.045, +0.194] | 0.120 |
| gemini-4-neon | ours-cot-none | ctinexus-IE+ET+EA+LP | 8 | 0.577 | 0.312 | +0.266 [+0.183, +0.356] | 0.000 |
| gemini-4-neon | ours-cot-none | ours-fewshot-none | 11 | 0.570 | 0.405 | +0.165 [+0.063, +0.301] | 0.002 |

Paired, CTINexus counts pooled over all its runs (Table 1):

| model | runs | reports | ours | CTINexus | ours − CTINexus [95% CI] | p |
|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 3 | 11 | 0.669 | 0.561 | +0.108 [+0.029, +0.184] | 0.008 |

Second judge (Gemini 3.1 Flash-Lite), Flash-Lite runs, first run of each system:

| reports | ours | CTINexus | ours − CTINexus [95% CI] | p |
|---|---|---|---|---|
| 11 | 0.649 | 0.519 | +0.130 [+0.029, +0.227] | 0.004 |

Judge answers missing from the cache (skipped): 0 system-report pairs.

## 3. Our pipeline: LLM calls per report and prompt size (run0, few-shot)

| benchmark | model | system | reports | calls/report (mean, min–max) | prompt chars/call (mean) | ≈ input tokens/report | answer chars/call (mean) |
|---|---|---|---|---|---|---|---|
| chronocti | gemini-3.1-flash-lite | ours-cot-fixed | 21 | 13.4 (3–35) | 11,141 | 37,269 | 2,705 |
| chronocti | claude-opus-5-5 | ours-cot-none | 21 | 1.0 (1–1) | 21,218 | 5,304 | 4,166 |
| chronocti | gemini-3.1-flash-lite | ours-cot-none | 21 | 1.0 (1–1) | 21,218 | 5,304 | 4,265 |
| chronocti | claude-opus-5-5 | ours-cot-semantic | 21 | 12.6 (2–34) | 11,192 | 35,307 | 2,161 |
| chronocti | gemini-3.1-flash-lite | ours-cot-semantic | 21 | 12.6 (2–34) | 11,192 | 35,307 | 2,710 |
| chronocti | gemini-3.1-flash-lite | ours-fewshot-fixed | 21 | 13.4 (3–35) | 9,584 | 32,062 | 1,117 |
| chronocti | claude-opus-5-5 | ours-fewshot-none | 21 | 1.0 (1–1) | 19,666 | 4,916 | 3,857 |
| chronocti | gemini-3.1-flash-lite | ours-fewshot-none | 21 | 1.0 (1–1) | 19,666 | 4,916 | 2,400 |
| chronocti | claude-opus-5-5 | ours-fewshot-semantic | 21 | 12.6 (2–34) | 9,635 | 30,397 | 1,007 |
| chronocti | gemini-3.1-flash-lite | ours-fewshot-semantic | 21 | 12.6 (2–34) | 9,635 | 30,397 | 1,131 |
| ctinexus | claude-opus-5-5 | ours-cot-none | 11 | 1.0 (1–1) | 7,496 | 1,874 | 3,959 |
| ctinexus | gemini-3.1-flash-lite | ours-cot-none | 11 | 1.0 (1–1) | 7,496 | 1,874 | 4,249 |
| ctinexus | gemini-3.1-flash-lite | ours-cot-semantic | 11 | 1.2 (1–2) | 7,333 | 2,167 | 4,002 |
| ctinexus | claude-opus-5-5 | ours-fewshot-none | 11 | 1.0 (1–1) | 6,455 | 1,614 | 2,505 |
| ctinexus | gemini-3.1-flash-lite | ours-fewshot-none | 11 | 1.0 (1–1) | 6,455 | 1,614 | 2,901 |
| ctinexus | gemini-3.1-flash-lite | ours-fewshot-semantic | 11 | 1.2 (1–2) | 6,292 | 1,859 | 2,707 |

## 4. CTINexus: can the degree-15 pruning fire? (relations returned per report before merging)

| model | system | reports | relations/report (mean) | max | reports with ≥ 16 relations | max node degree, exact-name merge | removed by cleaner (degree > 15 or isolated) |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | ours-cot-none | 11 | 4.7 | 32 | 2 | 9 | 0 |
| claude-opus-5-5 | ours-cot-none | 11 | 16.9 | 23 | 7 | 15 | 2 |
| gemini-3.1-flash-lite | ours-cot-none | 11 | 15.1 | 23 | 4 | 13 | 0 |
| gemini-4-neon | ours-cot-none | 11 | 10.7 | 18 | 1 | 14 | 3 |
| gemini-3.1-flash-lite | ours-cot-semantic | 11 | 16.8 | 27 | 5 | 10 | 1 |
| claude-haiku-5-5 | ours-fewshot-none | 11 | 22.2 | 41 | 9 | 17 | 3 |
| claude-opus-5-5 | ours-fewshot-none | 11 | 18.4 | 27 | 7 | 15 | 2 |
| gemini-3.1-flash-lite | ours-fewshot-none | 11 | 13.1 | 20 | 3 | 12 | 8 |
| gemini-4-neon | ours-fewshot-none | 11 | 9.2 | 17 | 1 | 16 | 3 |
| gemini-3.1-flash-lite | ours-fewshot-semantic | 11 | 14.2 | 23 | 4 | 10 | 9 |

### 4b. Which nodes the cleaner removed (merge re-run without the cleaner, difflib similarity in place of ATT&CK-BERT)

| system | nodes with degree > 15 | isolated nodes | recorded removed |
|---|---|---|---|
| ours-cot-none [claude-haiku-5-5] | 0 | 0 | 0 |
| ours-cot-none [claude-opus-5-5] | 0 | 2 | 2 |
| ours-cot-none [gemini-3.1-flash-lite] | 0 | 0 | 0 |
| ours-cot-none [gemini-4-neon] | 0 | 3 | 3 |
| ours-cot-semantic [gemini-3.1-flash-lite] | 0 | 1 | 1 |
| ours-fewshot-none [claude-haiku-5-5] | 1 | 2 | 3 |
| ours-fewshot-none [claude-opus-5-5] | 0 | 2 | 2 |
| ours-fewshot-none [gemini-3.1-flash-lite] | 0 | 8 | 8 |
| ours-fewshot-none [gemini-4-neon] | 1 | 2 | 3 |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 0 | 9 | 9 |
