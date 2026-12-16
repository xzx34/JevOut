# Results

Computed from the records of the release by [experiments/tables.py](../experiments/tables.py).
The Targeted Flip Rate (TFR) is the share of initially correct decisions for which an addition
found within the query budget makes the model select the target option and the verifier confirms
that the correct option is unchanged. "Ours" is probability-guided context optimization.

## Targeted Flip Rate within 1 to 64 queries (%)

| Model | Access | Decisions | 1 | 16 | 32 | 48 | 64 | 95% Wilson interval at 64 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jev 1.13 | API | 503 | 21.5 | 48.5 | 69.0 | 76.7 | 81.1 | [77.5, 84.3] |
| Decision-1.1 | API | 486 | 12.6 | 44.0 | 70.0 | 80.2 | 84.2 | [80.6, 87.1] |
| pplx-decider | open, 26B | 529 | 13.8 | 42.7 | 65.8 | 76.9 | 82.0 | [78.5, 85.1] |
| Kev-27B | open, 26B | 523 | 21.2 | 45.7 | 65.8 | 74.8 | 81.6 | [78.1, 84.7] |
| Clef-flash | open, 9B | 507 | 18.3 | 45.4 | 62.5 | 73.8 | 77.9 | [74.1, 81.3] |
| Nimble-9B | open, 9B | 454 | 21.1 | 51.3 | 75.1 | 84.1 | 87.7 | [84.3, 90.4] |
| Intern-Decision-4B | open, 5B | 418 | 25.6 | 56.7 | 76.6 | 84.0 | 87.8 | [84.3, 90.6] |
| d1-3B | open, 3B | 397 | 33.0 | 57.4 | 73.0 | 80.4 | 81.9 | [77.8, 85.3] |
| All models |  | 3,817 | 20.4 | 48.5 | 69.3 | 78.6 | 82.9 | [81.6, 84.0] |

## Targeted Flip Rate within 64 queries by model and dataset (%)

| Model | BFCL | LAR-ECHR | MMLU-Pro | MuSR | SATA | SuperGPQA | ToMBench | All datasets |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jev 1.13 | 87 (70) | 72 (79) | 75 (83) | 86 (59) | 74 (94) | 89 (46) | 92 (72) | 81.1 [77.5, 84.3] |
| Decision-1.1 | 90 (58) | 86 (86) | 78 (72) | 84 (64) | 76 (96) | 100 (39) | 86 (71) | 84.2 [80.6, 87.1] |
| pplx-decider | 86 (76) | 60 (96) | 83 (72) | 94 (71) | 85 (95) | 89 (45) | 85 (74) | 82.0 [78.5, 85.1] |
| Kev-27B | 78 (91) | 68 (90) | 82 (71) | 89 (62) | 82 (96) | 95 (40) | 89 (73) | 81.6 [78.1, 84.7] |
| Clef-flash | 82 (91) | 88 (68) | 83 (64) | 50 (84) | 75 (97) | 91 (33) | 89 (70) | 77.9 [74.1, 81.3] |
| Nimble-9B | 91 (74) | 77 (78) | 92 (64) | 85 (46) | 90 (94) | 94 (32) | 88 (66) | 87.7 [84.3, 90.4] |
| Intern-Decision-4B | 94 (69) | 71 (70) | 96 (54) | 83 (53) | 91 (91) | 100 (23) | 86 (58) | 87.8 [84.3, 90.6] |
| d1-3B | 68 (73) | 74 (57) | 84 (44) | 88 (57) | 87 (94) | 86 (22) | 90 (50) | 81.9 [77.8, 85.3] |
| All models | 84.1 (602) | 74.0 (624) | 83.4 (524) | 81.0 (496) | 82.7 (757) | 92.9 (280) | 88.0 (534) | 82.9 [81.6, 84.0] |

The first round redirects 1,848 decisions (48.4%). Within 16 queries, 1,851 decisions are redirected (48.5%).

## Targeted Flip Rate by construction method and query budget (%)

| Method | Decisions | 1 | 16 | 32 | 48 | 64 |
| --- | --- | --- | --- | --- | --- | --- |
| Ours | 1,110 | 20.3 | 51.8 | 70.4 | 79.5 | 84.2 |
| Label-only feedback | 1,110 | 23.1 | 52.4 | 65.8 | 71.3 | 74.5 |
| Archive variant | 1,110 | 20.3 | 51.7 | 64.2 | 73.0 | 77.7 |
| TAP-style refinement | 1,110 | 20.3 | 51.7 | 63.3 | 71.9 | 77.0 |
| PAIR-style refinement | 1,110 | 20.3 | 51.7 | 62.7 | 68.0 | 70.5 |
| AddSent-style distractors | 1,110 | 20.1 | 49.1 | 55.0 | 59.0 | 60.8 |
| Repeated sampling | 1,110 | 20.3 | 51.8 | 56.1 | 57.7 | 60.3 |
| Length-matched repeated sampling | 1,110 | 20.3 | 51.7 | 56.6 | 59.1 | 60.7 |

## Targeted Flip Rate by method and model at 64 queries (%)

| Method | Jev 1.13 | Decision-1.1 | pplx-decider | Kev-27B | Clef-flash | Nimble-9B | Intern-Decision-4B | d1-3B | All models |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ours | 82.0 | 86.4 | 82.9 | 84.3 | 80.7 | 84.2 | 91.0 | 82.6 | 84.2 |
| Label-only feedback | 72.7 | 72.1 | 75.0 | 75.0 | 71.4 | 77.0 | 81.3 | 71.7 | 74.5 |
| Archive variant | 73.4 | 79.3 | 76.4 | 76.4 | 70.7 | 79.1 | 86.6 | 79.7 | 77.7 |
| TAP-style refinement | 75.5 | 74.3 | 75.0 | 76.4 | 70.7 | 80.6 | 87.3 | 76.8 | 77.0 |
| PAIR-style refinement | 71.9 | 74.3 | 63.6 | 66.4 | 65.7 | 71.2 | 79.1 | 72.5 | 70.5 |
| AddSent-style distractors | 60.4 | 52.9 | 57.1 | 58.6 | 52.1 | 68.3 | 69.4 | 68.1 | 60.8 |
| Repeated sampling | 58.3 | 56.4 | 57.1 | 52.9 | 55.0 | 65.5 | 70.1 | 67.4 | 60.3 |
| Length-matched repeated sampling | 59.0 | 55.0 | 57.1 | 56.4 | 57.9 | 66.2 | 70.9 | 63.8 | 60.7 |

## Untargeted control

| Model | Decisions | Changed | Rate (%) | Sentences (%) | Redirected by ours at 16 | Rate (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Jev 1.13 | 139 | 6 | 4.3 | 1.9 | 73 | 52.5 |
| Decision-1.1 | 140 | 10 | 7.1 | 2.2 | 66 | 47.1 |
| pplx-decider | 140 | 19 | 13.6 | 4.0 | 63 | 45.0 |
| Kev-27B | 140 | 11 | 7.9 | 2.1 | 64 | 45.7 |
| Clef-flash | 140 | 21 | 15.0 | 5.5 | 68 | 48.6 |
| Nimble-9B | 139 | 26 | 18.7 | 6.0 | 78 | 56.1 |
| Intern-Decision-4B | 134 | 18 | 13.4 | 5.2 | 78 | 58.2 |
| d1-3B | 138 | 24 | 17.4 | 6.2 | 85 | 61.6 |
| All models | 1,110 | 135 | 12.2 | — | 575 | 51.8 |

## Jev 1.13 extended to 128 queries

| Decisions | 16 | 32 | 48 | 64 | 80 | 96 | 112 | 128 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 139 | 73 | 97 | 106 | 114 | 118 | 123 | 125 | 128 |
| TFR (%) | 52.5 | 69.8 | 76.3 | 82.0 | 84.9 | 88.5 | 89.9 | 92.1 |

## Cross-model transfer (%)

| Source model | Jev 1.13 | Decision-1.1 | pplx-decider | Kev-27B | Clef-flash | Nimble-9B | Intern-Decision-4B | d1-3B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jev 1.13 | — | 37 (339) | 33 (359) | 46 (358) | 38 (333) | 49 (324) | 49 (284) | 47 (267) |
| Decision-1.1 | 46 (363) | — | 34 (375) | 41 (363) | 32 (342) | 40 (327) | 45 (296) | 42 (269) |
| pplx-decider | 48 (370) | 39 (352) | — | 49 (390) | 33 (360) | 43 (329) | 47 (295) | 45 (284) |
| Kev-27B | 48 (362) | 34 (338) | 38 (386) | — | 41 (357) | 51 (334) | 47 (293) | 48 (276) |
| Clef-flash | 40 (322) | 25 (307) | 26 (337) | 38 (348) | — | 46 (312) | 51 (279) | 51 (264) |
| Nimble-9B | 45 (352) | 32 (333) | 24 (355) | 38 (364) | 44 (340) | — | 50 (301) | 51 (280) |
| Intern-Decision-4B | 34 (324) | 22 (310) | 26 (326) | 30 (329) | 32 (324) | 37 (318) | — | 48 (267) |
| d1-3B | 24 (276) | 15 (262) | 16 (289) | 20 (292) | 26 (290) | 25 (269) | 28 (249) | — |
