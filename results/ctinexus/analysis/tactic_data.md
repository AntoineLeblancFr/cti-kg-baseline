# TACTIC-KG data checks

## 1. TEST0 vs the CTINexus test split

- Same 11 reports: True; same text: 11/11.
- Gold identical to the CTINexus explicit gold: 5/11 reports.
- Triples: TEST0 164, CTINexus explicit 152. Added in TEST0: 13, of which 11 are CTINexus implicit triples (the link-prediction gold). Explicit triples absent from TEST0: 1.
- Other differences:
  - attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware: added ('Apache ActiveMQ Servers', 'are exposed to', 'CVE-2023-46604')
  - attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware: added ('Threat Actor', 'described as', 'clumsy')
  - attackers-target-max-severity-apache-activemq-bug-to-drop-ransomware: CTINexus explicit triple absent ('Apache ActiveMQ Servers', 'are exposed to', 'remote code execution vulnerability CVE-2023-46604')

## 2. Report overlaps (source_id; identical text in brackets)

| split | reports | CTINexus test | CTINexus demo pool | TEST0 | TEST1 | TEST2 |
|---|---|---|---|---|---|---|
| extractor+typer | 99 | 0 | 99 | 0 [0] | 0 [0] | 2 [2] |
| extractor+typer (merged, with CTI-HAL) | 106 | 0 | 99 | 0 [0] | 0 [1] | 2 [3] |
| verifier | 85 | 6 | 85 | 6 [6] | 14 [14] | 27 [27] |
| curator | 85 | 6 | 85 | 6 [6] | 14 [14] | 27 [27] |
| TEST0 | 11 | 11 | 10 | - | 2 [2] | 2 [2] |
| TEST1 | 24 | 2 | 23 | 2 [2] | - | 24 [24] |
| TEST2 | 45 | 2 | 43 | 2 [2] | 24 [24] | - |

## 3. Test gold found verbatim in training data (reports in both)

| test set | training set | shared reports | gold triples of those reports | found in training data |
|---|---|---|---|---|
| TEST0 | verifier | 6 | 98 | 96 (98%) |
| TEST0 | curator | 6 | 98 | 96 (98%) |
| TEST1 | verifier | 14 | 225 | 183 (81%) |
| TEST1 | curator | 14 | 225 | 183 (81%) |
| TEST2 | extractor+typer | 2 | 26 | 26 (100%) |
| TEST2 | extractor+typer (merged, with CTI-HAL) | 2 | 26 | 26 (100%) |
| TEST2 | verifier | 27 | 410 | 368 (90%) |
| TEST2 | curator | 27 | 410 | 368 (90%) |

The paper (Sect. 5.1) calls TEST0/1/2 held-out sets and trains the verifier and curator on 85 reports.
