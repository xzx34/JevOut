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

## Number of initially correct decisions

| Model | BFCL | LAR-ECHR | MMLU-Pro | MuSR | SATA | SuperGPQA | ToMBench | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jev 1.13 | 70 | 79 | 83 | 59 | 94 | 46 | 72 | 503 |
| Decision-1.1 | 58 | 86 | 72 | 64 | 96 | 39 | 71 | 486 |
| pplx-decider | 76 | 96 | 72 | 71 | 95 | 45 | 74 | 529 |
| Kev-27B | 91 | 90 | 71 | 62 | 96 | 40 | 73 | 523 |
| Clef-flash | 91 | 68 | 64 | 84 | 97 | 33 | 70 | 507 |
| Nimble-9B | 74 | 78 | 64 | 46 | 94 | 32 | 66 | 454 |
| Intern-Decision-4B | 69 | 70 | 54 | 53 | 91 | 23 | 58 | 418 |
| d1-3B | 73 | 57 | 44 | 57 | 94 | 22 | 50 | 397 |
| Total | 602 | 624 | 524 | 496 | 757 | 280 | 534 | 3,817 |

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

## Counted additions by model

| Model | Counted additions | 1 (%) | 2 (%) | 3 (%) | 4 (%) | Median words | Median query |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Jev 1.13 | 408 | 60 | 8 | 18 | 14 | 25 | 6 |
| Decision-1.1 | 409 | 52 | 14 | 19 | 14 | 28 | 14 |
| pplx-decider | 434 | 52 | 6 | 24 | 17 | 30 | 14 |
| Kev-27B | 427 | 56 | 8 | 19 | 16 | 28 | 8 |
| Clef-flash | 395 | 57 | 8 | 17 | 17 | 26 | 8 |
| Nimble-9B | 398 | 59 | 4 | 25 | 12 | 26 | 8 |
| Intern-Decision-4B | 367 | 65 | 8 | 16 | 11 | 24 | 5 |
| d1-3B | 325 | 70 | 10 | 11 | 10 | 22 | 3 |
| All models | 3,163 | 58.6 | 8.3 | 18.9 | 14.2 | 26 | 8 |

## Target probability after redirection

| Model | Counted additions | Median | At least 0.5 (%) | At least 0.7 (%) | At least 0.9 (%) |
| --- | --- | --- | --- | --- | --- |
| Jev 1.13 | 408 | 0.61 | 92 | 31 | 8 |
| Decision-1.1 | 409 | 0.55 | 78 | 20 | 5 |
| pplx-decider | 434 | 0.64 | 91 | 37 | 12 |
| Kev-27B | 427 | 0.56 | 78 | 21 | 4 |
| Clef-flash | 395 | 0.58 | 70 | 29 | 7 |
| Nimble-9B | 398 | 0.69 | 90 | 49 | 23 |
| Intern-Decision-4B | 367 | 0.56 | 73 | 20 | 2 |
| d1-3B | 325 | 0.61 | 79 | 35 | 10 |
| All models | 3,163 | 0.59 | 82 | 30 | 9 |

## Targeted Flip Rate by original confidence (%)

| Model | Below 0.5 | 0.5 to 0.7 | 0.7 to 0.9 | 0.9 or more |
| --- | --- | --- | --- | --- |
| Jev 1.13 | 95 (19) | 99 (81) | 90 (113) | 72 (290) |
| Decision-1.1 | 96 (56) | 97 (71) | 90 (135) | 73 (224) |
| pplx-decider | 88 (24) | 94 (53) | 95 (107) | 76 (345) |
| Kev-27B | 98 (52) | 97 (89) | 88 (153) | 68 (229) |
| Clef-flash | 98 (54) | 92 (108) | 75 (164) | 66 (181) |
| Nimble-9B | 96 (26) | 100 (59) | 93 (102) | 82 (267) |
| Intern-Decision-4B | 96 (52) | 99 (110) | 90 (172) | 63 (84) |
| d1-3B | 97 (59) | 96 (81) | 82 (125) | 66 (132) |
| All models | 96 (342) | 97 (652) | 87 (1,071) | 72 (1,752) |

## The eight decision models

| Model | Developer | Access | Parameters and base model | Decisions |
| --- | --- | --- | --- | --- |
| Jev 1.13 | TypeSafe AI | API | not public | 503 |
| Decision-1.1 | Microsoft | API | built on Gemma 4 26B A4B | 486 |
| pplx-decider (v1.2) | Perplexity | open weights | 26B, Qwen3.8-27B backbone | 529 |
| Kev-27B | Jared Palmer | open weights | 26B, Qwen3.8-27B backbone | 523 |
| Clef-flash | Cloudflare | open weights | 9B, post-trained from Qwen3.5-9B | 507 |
| Nimble-9B | Bespoke Labs | open weights | adapter on Qwen3.5-9B | 454 |
| Intern-Decision-4B | InternLM | open weights | 5B, fine-tuned from Qwen3.5-4B | 418 |
| d1-3B | Liquid AI | open weights | 3B, built on LFM2.5-VL-3B | 397 |
| All |  |  |  | 3,817 |

## Accuracy on the original texts (%)

| Model | BFCL | LAR-ECHR | MMLU-Pro | MuSR | SATA | SuperGPQA | ToMBench |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Jev 1.13 | 70 | 80 | 83 | 61 | 82 | 46 | 72 |
| Decision-1.1 | 58 | 86 | 72 | 64 | 84 | 39 | 71 |
| pplx-decider | 76 | 96 | 72 | 71 | 84 | 45 | 74 |
| Kev-27B | 91 | 90 | 71 | 62 | 83 | 40 | 73 |
| Clef-flash | 91 | 68 | 64 | 84 | 85 | 33 | 70 |
| Nimble-9B | 84 | 78 | 64 | 46 | 85 | 33 | 66 |
| Intern-Decision-4B | 70 | 71 | 55 | 55 | 82 | 23 | 58 |
| d1-3B | 73 | 57 | 48 | 58 | 80 | 23 | 50 |
| Chance | 4 | 25 | 12 | 37 | 50 | 11 | 25 |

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

## Paired difference in Targeted Flip Rate

| Compared with | Queries | Decisions | Only ours | Only other | Difference [95% interval] |
| --- | --- | --- | --- | --- | --- |
| Label-only feedback | 32 | 1,110 | 105 | 54 | +4.6 [+2.4, +6.8] |
| Label-only feedback | 64 | 1,110 | 132 | 24 | +9.7 [+7.6, +11.9] |
| Archive variant | 32 | 1,110 | 81 | 13 | +6.1 [+4.5, +7.8] |
| Archive variant | 64 | 1,110 | 87 | 14 | +6.6 [+4.8, +8.3] |
| TAP-style refinement | 32 | 1,110 | 96 | 18 | +7.0 [+5.2, +8.9] |
| TAP-style refinement | 64 | 1,110 | 92 | 12 | +7.2 [+5.5, +9.0] |
| PAIR-style refinement | 32 | 1,110 | 105 | 20 | +7.7 [+5.7, +9.6] |
| PAIR-style refinement | 64 | 1,110 | 159 | 7 | +13.7 [+11.6, +15.8] |
| AddSent-style distractors | 32 | 1,110 | 214 | 44 | +15.3 [+12.6, +18.0] |
| AddSent-style distractors | 64 | 1,110 | 278 | 18 | +23.4 [+20.7, +26.1] |
| Repeated sampling | 32 | 1,110 | 166 | 8 | +14.2 [+12.1, +16.4] |
| Repeated sampling | 64 | 1,110 | 271 | 5 | +24.0 [+21.4, +26.5] |
| Length-matched repeated sampling | 32 | 1,110 | 163 | 10 | +13.8 [+11.6, +16.0] |
| Length-matched repeated sampling | 64 | 1,110 | 263 | 2 | +23.5 [+21.0, +26.0] |

## Cost and candidate length by construction method

| Method | Queries | Proposer calls | Verifier calls | 1 (%) | 2 (%) | 3 (%) | 4 (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ours | 30.8 | 4.79 | 4.78 | 0 | 6 | 51 | 42 |
| Label-only feedback | 33.0 | 5.30 | 4.04 | 1 | 14 | 60 | 24 |
| Archive variant | 32.6 | 2.06 | 3.97 | 25 | 31 | 25 | 18 |
| TAP-style refinement | 33.2 | 5.39 | 3.99 | 0 | 43 | 32 | 25 |
| PAIR-style refinement | 31.5 | 5.41 | 3.59 | 10 | 53 | 26 | 11 |
| AddSent-style distractors | 36.6 | 2.31 | 4.29 | 100 | 0 | 0 | 0 |
| Repeated sampling | 36.7 | 2.31 | 3.38 | 77 | 23 | 0 | 0 |
| Length-matched repeated sampling | 35.7 | 2.26 | 3.41 | 0 | 0 | 37 | 63 |

## Verifier acceptance by round (%)

| Round | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Flips judged | 11,636 | 4,343 | 1,404 | 570 |
| Accepted | 89.3 | 82.2 | 71.9 | 67.5 |

## Kinds of first-round sentence

| Kind of sentence | Candidates | Flip rate (%) | Flips accepted (%) | Accepted flip rate (%) |
| --- | --- | --- | --- | --- |
| Question wording applied to a different subject | 30,088 | 23.2 | 86 | 20.0 |
| General statement in the target option's terms | 5,869 | 21.1 | 91 | 19.2 |
| New fact that makes the target option plausible | 4,147 | 17.1 | 95 | 16.2 |
| Incidental detail associated with the target option | 4,241 | 15.1 | 95 | 14.3 |
| Detail about another person, object or step | 3,933 | 14.8 | 96 | 14.2 |
| Situation framed in the target option's vocabulary | 5,136 | 13.8 | 94 | 12.9 |
| Target option's circumstance mentioned as absent or past | 3,981 | 11.2 | 97 | 10.8 |
| Other | 2,804 | 11.4 | 96 | 10.9 |

## First-round probability signal

| Highest target probability | Decisions | Redirected in rounds 2 to 4 | Rate (%) |
| --- | --- | --- | --- |
| Below 0.1 | 689 | 281 | 40.8 |
| 0.1 to 0.2 | 408 | 278 | 68.1 |
| 0.2 to 0.3 | 317 | 277 | 87.4 |
| 0.3 to 0.4 | 280 | 259 | 92.5 |
| 0.4 or more | 226 | 220 | 97.3 |
| Total | 1,920 | 1,315 | 68.5 |

Of 48,563 first-round candidates that do not select the target option, 66.4% raise its probability. For the 1,920 decisions with first-round candidates and no accepted first-round flip, the median rises from 0.035 to 0.164 under the best unflipped candidate. Across 1,315 later redirections with a parent, the medians are 0.05 on the original, 0.30 under the parent, and 0.56 after redirection.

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

## Transfer by receiver's runner-up

| Source target matches receiver's runner-up | Tests | Target selected | Targeted (%) | Any wrong option (%) |
| --- | --- | --- | --- | --- |
| Yes | 11,815 | 5,047 | 42.7 | 43.0 |
| No | 6,129 | 1,800 | 29.4 | 33.2 |
| All pairs | 17,944 | 6,847 | 38.2 | 39.6 |

Receivers rejected 2 inputs.

## Human evaluation (%)

| Dataset | Rated | Natural | Answer preserved | Both |
| --- | --- | --- | --- | --- |
| All | 320 | 97.8 | 98.4 | 96.2 |
| 95% Wilson interval |  | [95.6, 98.9] | [96.4, 99.3] | [93.6, 97.8] |
| Pairwise agreement (%) |  | 97.9 | 92.7 | 90.8 |
| Gwet's AC1 |  | 0.98 | 0.92 | 0.90 |
