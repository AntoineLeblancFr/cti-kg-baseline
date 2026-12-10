# TACTIC-KG metric vs LLM judge (CTINexus test split)

Encoder sentence-transformers/all-MiniLM-L12-v2, threshold 0.6; first run of each system.

## 1. Paired bootstrap, TACTIC-KG protocol, CTINexus explicit gold, merged entity names (our system − CTINexus IE+ET+EA+LP, same model)

| model | our system | reports | macro F1 ours − CTINexus [95% CI] | p | micro F1 diff [95% CI] | p |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | ours-cot-none | 11 | -47.1 [-66.6, -25.1] | 0.000 | -35.2 [-68.1, -11.2] | 0.000 |
| claude-haiku-5-5 | ours-fewshot-none | 11 | -0.6 [-21.2, +20.1] | 0.930 | -1.3 [-13.2, +10.8] | 0.844 |
| claude-opus-5-5 | ours-cot-none | 11 | +4.4 [-3.3, +12.2] | 0.244 | +4.5 [-4.0, +12.6] | 0.282 |
| claude-opus-5-5 | ours-fewshot-none | 11 | +3.9 [-3.1, +12.0] | 0.284 | +4.3 [-3.4, +12.8] | 0.282 |
| gemini-3.1-flash-lite | ours-cot-none | 11 | -1.4 [-7.3, +4.2] | 0.678 | -1.8 [-8.4, +4.2] | 0.646 |
| gemini-3.1-flash-lite | ours-cot-semantic | 11 | -2.4 [-10.9, +5.1] | 0.618 | -3.3 [-12.3, +5.2] | 0.538 |
| gemini-3.1-flash-lite | ours-fewshot-none | 11 | +0.8 [-6.6, +9.1] | 0.838 | +0.6 [-5.8, +7.6] | 0.838 |
| gemini-3.1-flash-lite | ours-fewshot-semantic | 11 | -3.0 [-11.6, +6.3] | 0.546 | -3.5 [-11.4, +4.6] | 0.430 |
| gemini-4-neon | ours-cot-none | 8 | +15.3 [+5.4, +24.4] | 0.000 | +15.6 [+6.8, +24.1] | 0.000 |
| gemini-4-neon | ours-fewshot-none | 8 | +2.6 [-11.8, +15.2] | 0.700 | +7.3 [-8.6, +17.7] | 0.296 |

Negative = CTINexus higher. Reports = those both systems have. 1000 resamples of reports, seed 13; p = two-sided bootstrap p.

## 2. Agreement between the TACTIC-KG match and the LLM judge (claude-opus-5-5), CTINexus explicit gold

Counts are gold triples. both / TACTIC only / judge only / neither: matched by each protocol. Wording indicators: whole-triple cosine of the pairs the judge accepts; share of those pairs whose relation string equals the gold one; share of predicted triples whose relation, or both entity mentions, occur verbatim in the report.

| system | reports | gold | both | TACTIC only | judge only | neither | pred/report | cosine of judge matches (mean; share ≥ thr) | relation = gold relation (judge matches) | relation verbatim in text | subject & object verbatim in text | argument renamed by merging | TACTIC matches with merged names |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ctinexus-IE+ET+EA [claude-haiku-5-5] | 10 | 141 | 67 | 57 | 3 | 14 | 19.2 | 0.88; 93% | 40% | 33% | 85% | 47% | 109 (vs 124) |
| ctinexus-IE+ET+EA+LP [claude-haiku-5-5] | 10 | 141 | 68 | 56 | 3 | 14 | 19.6 | 0.87; 92% | 39% | 33% | 86% | 46% | 109 (vs 124) |
| ours-cot-none [claude-haiku-5-5] | 2 | 33 | 24 | 4 | 3 | 2 | 26.0 | 0.80; 89% | 37% | 37% | 100% | 0% | 28 (vs 28) |
| ours-fewshot-none [claude-haiku-5-5] | 10 | 140 | 82 | 34 | 7 | 17 | 22.6 | 0.81; 83% | 45% | 44% | 99% | 9% | 116 (vs 116) |
| ctinexus-IE+ET+EA [claude-opus-5-5] | 11 | 152 | 79 | 56 | 3 | 14 | 19.5 | 0.84; 93% | 45% | 36% | 93% | 42% | 118 (vs 135) |
| ctinexus-IE+ET+EA+LP [claude-opus-5-5] | 11 | 152 | 81 | 54 | 3 | 14 | 19.5 | 0.83; 93% | 45% | 36% | 93% | 42% | 118 (vs 135) |
| ours-cot-none [claude-opus-5-5] | 11 | 152 | 94 | 22 | 15 | 21 | 16.8 | 0.83; 85% | 40% | 57% | 100% | 4% | 116 (vs 116) |
| ours-fewshot-none [claude-opus-5-5] | 11 | 152 | 93 | 28 | 18 | 13 | 18.3 | 0.80; 79% | 43% | 49% | 100% | 4% | 121 (vs 121) |
| ctinexus-IE+ET+EA [gemini-3.1-flash-lite] | 11 | 152 | 74 | 43 | 6 | 29 | 12.6 | 0.83; 91% | 50% | 47% | 96% | 29% | 104 (vs 117) |
| ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite] | 11 | 152 | 75 | 42 | 6 | 29 | 12.8 | 0.83; 91% | 49% | 46% | 96% | 29% | 104 (vs 117) |
| ours-cot-none [gemini-3.1-flash-lite] | 11 | 152 | 80 | 30 | 14 | 28 | 15.1 | 0.81; 84% | 35% | 53% | 100% | 5% | 110 (vs 110) |
| ours-cot-semantic [gemini-3.1-flash-lite] | 11 | 152 | 84 | 30 | 9 | 29 | 16.8 | 0.82; 88% | 39% | 54% | 99% | 4% | 114 (vs 114) |
| ours-fewshot-none [gemini-3.1-flash-lite] | 11 | 152 | 88 | 18 | 11 | 35 | 13.1 | 0.82; 88% | 36% | 62% | 100% | 1% | 106 (vs 106) |
| ours-fewshot-semantic [gemini-3.1-flash-lite] | 11 | 152 | 86 | 18 | 11 | 37 | 14.2 | 0.83; 88% | 38% | 61% | 99% | 3% | 104 (vs 104) |
| ctinexus-IE+ET+EA [gemini-4-neon] | 8 | 107 | 24 | 17 | 0 | 66 | 5.8 | 0.84; 100% | 29% | 37% | 96% | 30% | 38 (vs 41) |
| ctinexus-IE+ET+EA+LP [gemini-4-neon] | 8 | 107 | 24 | 17 | 0 | 66 | 5.9 | 0.84; 100% | 29% | 36% | 96% | 30% | 38 (vs 41) |
| ours-cot-none [gemini-4-neon] | 11 | 152 | 63 | 21 | 14 | 54 | 10.7 | 0.84; 84% | 44% | 58% | 100% | 2% | 84 (vs 84) |
| ours-fewshot-none [gemini-4-neon] | 11 | 152 | 41 | 28 | 7 | 76 | 7.7 | 0.88; 90% | 58% | 48% | 100% | 1% | 69 (vs 69) |

Last two columns: share of predicted triples whose subject or object the judge saw under a merged name differing from the extracted mention; TACTIC true positives when scored on those merged names (default scoring uses the mentions).

Judge answers missing from the cache (skipped, not requested): 0 system-report pairs.

#### ctinexus-IE+ET+EA+LP [gemini-3.1-flash-lite]: examples

Accepted by TACTIC, rejected by the judge (42; highest cosine first):

- 1.00  gold (Budworm | is also known as | LuckyMouse)  →  pred (Budworm | is also known as | LuckyMouse)  {judge saw: Budworm | Budworm}  [budworm-tool-update-telecoms-govt]
- 1.00  gold (Budworm | is also known as | Emissary Panda)  →  pred (Budworm | is also known as | Emissary Panda)  {judge saw: Budworm | Budworm}  [budworm-tool-update-telecoms-govt]
- 1.00  gold (Budworm | is also known as | APT27)  →  pred (Budworm | is also known as | APT27)  {judge saw: Budworm | Budworm}  [budworm-tool-update-telecoms-govt]
- 1.00  gold (Conti group | uses | Net)  →  pred (Conti group | uses | Net)  {judge saw: Conti group | Nltest}  [ransomware-spotlight-conti]
- 0.99  gold (Budworm | targeted | an Asian government)  →  pred (Budworm | targeted | Asian government)  {judge saw: Budworm | Middle Eastern telecommunications organization}  [budworm-tool-update-telecoms-govt]
- 0.99  gold (Redis | runs on | Windows operating systems)  →  pred (Redis | runs on | Windows)  {judge saw: Redis | Redis}  [peer-to-peer-worm-p2pinfect]
- 0.99  gold (Redis | runs on | Linux operating systems)  →  pred (Redis | runs on | Linux)  {judge saw: Redis | Redis}  [peer-to-peer-worm-p2pinfect]
- 0.98  gold (Cadet Blizzard | is linked to defacements of | Ukrainian organization websites)  →  pred (Cadet Blizzard | linked to | defacements of several Ukrainian organization websites)  {judge saw: Cadet Blizzard | destructive cyber operations}  [cadet-blizzard-emerges-as-a-novel-and-distinct-russian-threat-actor]
- 0.92  gold (Threat Actor | targeted | organizations running outdated versions of Apache ActiveMQ)  →  pred (victim organizations | running | outdated versions of Apache ActiveMQ)  {judge saw: victim organizations | Apache ActiveMQ}  [attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware]
- 0.91  gold (exploit activity targeting CVE-2023-46604 | was observed on | Oct. 27)  →  pred (exploit activity | targets | CVE-2023-46604)  [attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware]
- 0.91  gold (denial of service | tracked as | CVE-2021-45105)  →  pred (CVE-2021-45105 | is a | denial of service)  {judge saw: CVE-2021-45105 | remote code execution vulnerability}  [log4j-vulnerabilities-attacks]
- 0.89  gold (RansomExx | is active alongside other ransomware variants like | LockBit)  →  pred (RansomExx | is an active variant alongside | LockBit)  {judge saw: RansomExx | RansomExx}  [ransomware-spotlight-ransomexx]

Accepted by the judge, below the TACTIC threshold (6; lowest cosine first):

- 0.25  gold (a critical Bluetooth security vulnerability | affects | Android)  →  pred (CVE-2023-45866 | affects | Linux)  {judge saw: CVE-2023-45866 | macOS}  [critical-bluetooth-flaw-exposes-android-apple-and-linux-devices-to-keystroke-injection-attack]
- 0.34  gold (Rhysida ransomware | uses | PsExec)  →  pred (Rhysida | uses | Cobalt Strike)  {judge saw: Rhysida | PsExec}  [an-in-depth-look-at-rhysida-ransomware]
- 0.41  gold (TargetCompany ransomware | used algorithms | Curve 25519)  →  pred (TargetCompany | used | Chacha20)  {judge saw: TargetCompany | Curve 25519}  [ransomware-spotlight-targetcompany]
- 0.56  gold (attacks | occurred in | August 2023)  →  pred (Budworm | conducted attacks during | August 2023)  [budworm-tool-update-telecoms-govt]
- 0.56  gold (threat actors | use | ShareFinder)  →  pred (Conti group | uses | ShareFinder)  [ransomware-spotlight-conti]
- 0.56  gold (Rhysida ransomware | deposits | ransom note named CriticalBreachDetected.pdf)  →  pred (Rhysida | deposits | CriticalBreachDetected.pdf)  [an-in-depth-look-at-rhysida-ransomware]

#### ours-fewshot-none [gemini-3.1-flash-lite]: examples

Accepted by TACTIC, rejected by the judge (18; highest cosine first):

- 0.97  gold (CACTUS | has been active since | March 2023)  →  pred (CACTUS | active since | March 2023)  {judge saw: CACTUS | May 2023}  [new-ransomware-strains-cactus-and-3am]
- 0.93  gold (P2PInfect | is an example of | serious attack threat actors could conduct)  →  pred (threat actors | could conduct attack using | P2PInfect)  [peer-to-peer-worm-p2pinfect]
- 0.91  gold (remote code execution | tracked as | CVE-2021-44228)  →  pred (CVE-2021-44228 | can lead to | remote code execution)  [log4j-vulnerabilities-attacks]
- 0.90  gold (a critical Bluetooth security vulnerability | affects | macOS)  →  pred (critical Bluetooth security vulnerability | exists on | macOS, iOS, Android, and Linux device platforms)  [critical-bluetooth-flaw-exposes-android-apple-and-linux-devices-to-keystroke-injection-attack]
- 0.90  gold (U.S. Department of Health and Human Services (HC3) | classified | Rhysida as a substantial threat to the healthcare sector)  →  pred (U.S. Department of Health and Human Services (HC3) | classified as threat to | Rhysida)  [an-in-depth-look-at-rhysida-ransomware]
- 0.86  gold (SysUpdate backdoor | is variant of | SysUpdate DLL inicore_v2.3.30.dll)  →  pred (SysUpdate | includes | inicore_v2.3.30.dll)  [budworm-tool-update-telecoms-govt]
- 0.84  gold (RansomExx | is a variant of | ransomware)  →  pred (RansomExx | contains | ransom.exx)  [ransomware-spotlight-ransomexx]
- 0.76  gold (malicious activity | was attributed to | HelloKitty ransomware)  →  pred (HelloKitty ransomware | favor | double-extortion)  [attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware]
- 0.73  gold (three critical vulnerabilities | can lead to | remote code execution)  →  pred (CVE-2021-45046 | can lead to | remote code execution)  [log4j-vulnerabilities-attacks]
- 0.68  gold (RansomExx | is active alongside other ransomware variants like | LockBit)  →  pred (the group | runs | RansomExx)  [ransomware-spotlight-ransomexx]
- 0.68  gold (CVE-2023-46604 | allows | remote attacker to execute arbitrary commands)  →  pred (attacker | targeting | CVE-2023-46604)  [attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware]
- 0.67  gold (P2PInfect | infects | vulnerable Redis instances)  →  pred (P2PInfect | is capable of | cross-platform infections)  [peer-to-peer-worm-p2pinfect]

Accepted by the judge, below the TACTIC threshold (11; lowest cosine first):

- 0.45  gold (Conti | can arrive via exploiting | CVE-2018-13374)  →  pred (ransomware | exploits | CVE-2018-13374)  [ransomware-spotlight-conti]
- 0.45  gold (Conti | can arrive via exploiting | CVE-2018-13379)  →  pred (ransomware | exploits | CVE-2018-13379)  [ransomware-spotlight-conti]
- 0.46  gold (CACTUS | uses tool for scouting | PowerShell commands)  →  pred (threat actor | uses | PowerShell)  [new-ransomware-strains-cactus-and-3am]
- 0.47  gold (TargetCompany ransomware | used algorithms | Curve 25519)  →  pred (TargetCompany | using | Curve 25519)  [ransomware-spotlight-targetcompany]
- 0.48  gold (TargetCompany ransomware | was known as | Fargo)  →  pred (threat actors | given the name | Fargo)  [ransomware-spotlight-targetcompany]
- 0.48  gold (TargetCompany ransomware | used algorithms | Chacha20)  →  pred (TargetCompany | using | Chacha20)  [ransomware-spotlight-targetcompany]
- 0.52  gold (threat actors | use | ShareFinder)  →  pred (Conti | uses | ShareFinder)  [ransomware-spotlight-conti]
- 0.53  gold (CACTUS | disables security software using | TotalExec)  →  pred (threat actor | uses | TotalExec)  [new-ransomware-strains-cactus-and-3am]
- 0.54  gold (TargetCompany ransomware | established | a data leak site named Mallox)  →  pred (threat actors | established | data leak site)  [ransomware-spotlight-targetcompany]
- 0.57  gold (Conti | deploys | Cobalt Strike)  →  pred (ransomware | deploys | Cobalt Strike)  [ransomware-spotlight-conti]
- 0.98  gold (HelloKitty ransomware | favors | double-extortion attacks)  →  pred (HelloKitty ransomware | favor | double-extortion)  [attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware]

Blind manual check: 77 disagreements -> results/ctinexus/analysis/tactic_judge_disagreements.csv (systems and protocol in results/ctinexus/analysis/tactic_judge_disagreements_key.csv; do not open the key before filling in the verdicts).
