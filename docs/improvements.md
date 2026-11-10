# Improvements log

Every change that made the system measurably better, with its baseline, so each one can become a resume bullet or an interview story. Format: **accomplished X, measured by Y (against a baseline), by doing Z**.

Rules for this file:

- Only numbers from a real run, with the run file named, so every claim can be checked.
- Say which split a number comes from. **Dev** numbers were tuned on, so they show progress, not final quality. **Held-out test** numbers are the ones to quote as results.
- Count questions, not runs, for headline accuracy. The test split is "held-out", never "blind".
- Log what didn't work too. Interviewers ask about the tradeoffs.

## Headline results (quote these)

| Metric | Value | Source |
|---|---|---|
| Held-out accuracy, questions correct on all 3 runs | **91% (49/54)** | `test-20261108-010804`, code `0ffcbfb` |
| Held-out accuracy, all runs | 94% (153/162) | same |
| Refusal accuracy (out-of-scope and advice questions) | **100% (8/8 questions, 24/24 runs)** | same |
| Latency | p50 2.5s, p95 7.7s | same |
| Cost per answer | ~13,600 input and ~210 output tokens on gpt-5.4-mini | same |
| Eval set | 110 hand-checked questions over 25 10-K filings (5 companies, FY2021–2025) | `backend/evals/gold.jsonl` |
| Citation support, hand-graded | not graded yet | planned |
| Dev accuracy after the 95% push (tuned on, not a held-out result) | 56/56, then 54/56 on the same code | `dev-20261108-072726`, `dev-20261108-073636`, code `dc96e7c` |
| **Second held-out set**, on the post-push version | **89% (40/45) questions correct on all 3 runs**; 96% of runs (129/135) | `test2-20261108-083950`, app code `dc96e7c` |

## Changes

### 1. Raised answer accuracy and cut uncited figures on the dev set

- **Accomplished:** answer accuracy on the same 26 dev questions rose from 90% to 96–100%, wrong refusals fell from 8% to 0%, and answers with an uncited figure fell from 12% to 1–3%.
- **Measured by:** 3 runs per question, 78 runs per version.

  | | Baseline `b8a0ede` | After `4b9653c` |
  |---|---|---|
  | Correct | 70/78 (90%) | 75–78/78 (96–100%) across 4 later runs |
  | Wrongly refused | 5/66 (8%) | 0/66 |
  | Right source cited | 60/66 (91%) | 66/66 (100%) |
  | Answers with an uncited figure | 9/76 (12%) | 2/76 (3%), low of 1/77 |
  | Latency p50 / p95 | 3.7s / 10.8s | 2.8s / 7.3s (**−24% / −32%**) |
  | Input tokens per answer | 12,310 | 10,702 (**−13%**) |

- **By doing:** balancing multi-year retrieval so no single filing year crowds out the others (`9c069db`); ranking exact phrases first in keyword search (`8bd3eba`); teaching the agent to separate table totals from changes (`f70dafc`); requiring each figure to carry its own sentence's citation (`4617030`); checking billions and percentages in the validator (`4b9653c`).
- **Caveat:** these are dev numbers, tuned on. Runs: `dev-20261106-225724` through `dev-20261107-043913`.

### 2. Built a held-out evaluation and measured it once

- **Accomplished:** a 91% (49/54) held-out accuracy figure that can be trusted, because the version was frozen before the test split ran and nothing was tuned afterwards.
- **Measured by:** 54 held-out questions (figures, narrative, comparisons, refusals) × 3 runs, scored automatically for expected figures and terms.
- **By doing:** growing the eval from 50 to 110 questions (56 dev, 54 test) with every answer key checked against filing text by a script (`check_gold`, 0 problems), tagging the frozen version (`locked-test-0ffcbfb`), and running the test split exactly once.
- **Interview angle:** why a held-out split matters, and what each miss shows (see change 3).

### 3. Diagnosed why the agent says facts "aren't in the filings" when they are

- **Accomplished:** found the root cause of 2 of the 5 held-out misses, plus 1 dev miss.
- **Measured by:** the run logs. All 12 searches for `googl-layoff` filtered to FY2023 only. "12,000 roles" is in the FY2022 10-K, filed a month after the January 2023 announcement, as a subsequent event. These failed runs used **5–9× the median tokens** (32k–55k vs 6.4k), because the agent kept rewording the same search in the same year.
- **By doing:** reading every failed run's searches and citations, and comparing them with the filing text.
- **Lesson:** a 10-K reports on the year before it's filed, so events often appear one filing early.

### 4. Neighbor-year retrieval *(tried and rejected after a full agent run)*

**Result:** a full agent dev run (`dev-20261108-021000`) against the locked version (`dev-20261108-004931`). Same 56 questions × 3 runs.

| | Locked `0ffcbfb` | Neighbor years | Change |
|---|---|---|---|
| Questions correct on all 3 runs | 54/56 | 51/56 | −3 |
| Runs correct | 166/168 | 161/168 | −5 |
| Figure / narrative / compare / refusal | 69/69 · 46/48 · 24/24 · 27/27 | 67/69 · 48/48 · 21/24 · 25/27 | narrative up, the rest down |
| Runs ending in a validator failure | 0 | 3 | +3 |
| Citations outside the answer key's years | 11/195 | 10/190 | flat |
| Input tokens per answer | 10,563 | 14,618 | **+38%** |
| Latency p50 / p95 | 2.4s / 6.8s | 3.2s / 9.9s | **+33% / +46%** |

- **What it fixed:** `nvda-split-2021`, the dev question with this failure, went from 2/3 to 3/3 correct.
- **What it cost:** 38% more tokens and a slower p95 on every question. There were also new misses: `cmp-capex-2024` 2/3, `cmp-googl-cloud` with a wrong calculated change, and validator failures on `ref-app-store` (2 runs) and `googl-other-bets-2023`. Some of those may be run-to-run variance, but nothing offsets the cost.
- **Wrong-year citations did not rise**, so the feared wrong-column risk didn't show up.
- **Decision:** revert to `locked-test-0ffcbfb`. If this failure gets fixed later, do it with a fallback that searches the previous year only when a search comes up empty, so normal questions pay nothing.
- **Interview angle:** an offline retrieval metric looked good, the end-to-end eval said no, and I trusted the end-to-end eval. Measuring before shipping kept a 38% cost increase out of the product.

**Earlier retrieval-only analysis:**

- **Goal:** find facts reported one filing early, like `googl-layoff`, without hurting normal searches.
- **What's actually known:**
  - Same-year recall held at 49/55. That only shows the change doesn't hurt normal searches.
  - In a **synthetic** test that forces every question to the wrong year, recall rose from 37/55 to 47/55. Real runs pick the wrong year rarely: 2 of 54 test questions and 1 of 56 dev questions. So the real upside is a few questions, not 18 points.
  - **Cost:** in normal searches the right passage ranks lower (MRR 0.72 → 0.61). The new top result is often the next filing's copy of the same table, with its columns shifted a year. That adds wrong-column risk the validator can't catch.
  - The problem was found by reading held-out misses, so no gain on those questions can count as a held-out result.
- **Measured by:** retrieval on all 56 dev questions at the agent's 6-passage limit. It runs no language model, so it costs only embeddings.
- **By doing:** widening every year-filtered search to one year on each side, while capping the extra years at **1 of the 6 slots**.
- **What didn't work, which makes a good interview story:** an uncapped version let neighbor filings take **53% of slots**, because 10-Ks repeat tables and text year to year. It cut same-year recall to 46/55. Previous-year-only with 2 slots was worse than the 1-slot cap.

  | Variant | Same-year recall | Next-year recall | Slots to neighbor years |
  |---|---|---|---|
  | Old (exact years) | 49/55 | 37/55 | 0% |
  | ±1, uncapped | 46/55 | 47/55 | 53% |
  | **±1, 1 neighbor slot (kept)** | **49/55** | **47/55** | 17% |
  | −1 only, 1 slot | 48/55 | 47/55 | 16% |
  | −1 only, 2 slots | 47/55 | 46/55 | 32% |

- **Status:** rejected; see the result above.

### 5. More search slots (6 → 8) *(dev-tested; fixes cutoff misses, accuracy flat, +16% median tokens)*

- **Diagnosis:** replaying every search the agent actually ran in the locked dev run showed that **17 expected passages sat in slot 5 or 6 of 6**. They belong to exactly the questions that failed at random (`nvda-arm`, `nvda-split-2021`, `cmp-capex-2024`, `msft-capex-2025`, `cmp-googl-cloud`), so those misses weren't bad luck: the answer was at the cutoff.
- **Retrieval with the agent's own queries:** expected passages found rose from 158/165 (96%) at 6 slots to **164/165 (99%) at 8** and 165/165 at 10. Passage tokens per search: about 2,900, 3,800 and 4,750.
- **Full agent dev run** (`dev-20261108-024735` vs locked `dev-20261108-004931`):

  | | 6 slots (locked) | 8 slots |
  |---|---|---|
  | Runs correct | 166/168 | 164/168 |
  | Questions correct on all 3 runs | 54/56 | 52/56 |
  | Wrongly refused | 2/141 | **0/141** |
  | Right source cited | 137/141 | 139/141 |
  | `nvda-arm` / `nvda-split-2021` (answer was at the cutoff) | 2/3, 2/3 | **3/3, 3/3** |
  | Median input tokens per answer | 6,333 | 7,355 (**+16%**) |
  | Mean input tokens per answer | 10,563 | 13,644 (+29%, inflated by two refusal runs that looped) |
  | Latency p50 / p95 | 2.4s / 6.8s | 2.6s / 7.2s |

- **The 4 new misses aren't retrieval problems:**
  - `cmp-googl-cloud`: gave the correct $10.1 billion change but not both totals. The key requires the totals.
  - `aapl-buyback-2024`: answered in shares (499 million) instead of dollars ($95.0 billion), which was in its own quote.
  - `ref-future-year` and `ref-amzn-capex-2027`: refusal questions that kept searching until the validator's retry limit or the search cap stopped them. Nothing wrong was shown, but one run used 146k tokens. Both are failure types already seen in earlier runs at 6 slots.
- **Verdict:** it does what it was meant to, removing the cutoff-fragile misses and the wrong refusals, but on 3 runs per question the overall accuracy change is within noise. The cost is +16% median tokens. On branch `search-k-8`. Separate open issue: refusal questions can loop until a limit and burn tokens.
- **Interview angle:** the fix came from replaying the agent's real queries rather than the eval's question text. That's why this test predicted the result and the neighbor-year test didn't.

### 6. Figure labeling rule and a "confidently wrong" metric *(dev-tested; kept)*

- **Problem:** in the rejected neighbor-year run (`dev-20261108-021000`), `cmp-capex-2024` answered "Microsoft's fiscal 2024 additions to property and equipment were $48.1 billion" in 2 of 3 runs. The correct figure is $44,477 million, from the cash flow statement row `| Additions to property and equipment | (44,477) | (28,107) | (23,886) |`. The agent hadn't retrieved that row, so it subtracted the property-and-equipment balance "Total, at cost" (212,012 − 163,892 = 48,120) and labelled the difference as additions. The gap to Alphabet ($52,535 million) came out as $4,415 million instead of $8,058 million.
- **Why the validator passed it:** both inputs were in the quoted rows and the subtraction was right. It can't tell that a change in a balance isn't additions.
- **By doing** (on branch `search-k-8`, not yet committed):
  - Two lines under Citing in `backend/app/assistant/instructions.md`: label each figure with the name its own row or sentence uses, and never give a related figure the name of the one asked for (a change in a balance is not additions or purchases). If the figure asked for can't be found, say so and set `insufficient_evidence` to true. A closely related figure may still be given on its own line under its own label, saying how it differs and showing its main components.
  - A new eval metric, **confidently wrong**: answerable questions that were answered, not flagged as incomplete, and still missing the expected figures or terms. It's worse than a refusal because the analyst is shown a full answer. Added to `backend/evals/eval_answers.py` with a unit test.
- **Baselines**, re-scored from existing run files at no cost:

  | Run | Split | Confidently wrong |
  |---|---|---|
  | `dev-20261108-004931` (locked, 6 slots) | dev | 0/141 |
  | `dev-20261108-024735` (8 slots) | dev | 2/141: `aapl-buyback-2024` answered in shares, `cmp-googl-cloud` gave only the change |
  | `test-20261108-010804` (locked) | held-out | 3/137: `amzn-capex-2024` gave net capex (77,658) instead of gross (82,999) in all 3 runs |

- **Expectation:** this shouldn't raise accuracy and may lower it slightly, because an answer flagged as incomplete is scored as a miss even when its figures are right. That already happened once to `nvda-arm`. It's intended: an honest partial answer still counts as a miss for accuracy. The goal is fewer confidently wrong answers, not higher accuracy.
- **Caveat:** the problem was found on a dev question, so any change on dev is tuned on.
- **Result:** dev run `dev-20261108-035228`, compared with the 8-slot run without the rule (`dev-20261108-024735`). The run's code reads `b7c8350+uncommitted`; the uncommitted part is exactly this change, committed afterwards as `419cd10`.

  | | 8 slots | 8 slots + labeling rule |
  |---|---|---|
  | Runs correct | 164/168 | **166/168** |
  | Questions correct on all 3 runs | 52/56 | **54/56** |
  | Confidently wrong | 2/141 | **1/141** |
  | Wrongly refused | 0/141 | 0/141 |
  | Median input tokens per answer | 7,355 | 7,457 (flat) |
  | Mean input tokens per answer | 13,644 | 10,633 |
  | Latency p50 / p95 | 2.6s / 7.2s | 2.5s / **4.9s** |

  - **Accuracy didn't dip, as feared.** It rose by 2 runs, which is within noise on 3 runs per question, so don't claim it as a gain. What the run shows is that the rule cost nothing.
  - **The misses:** `ref-forecast` hit the request limit in 1 run (153,027 tokens), the known refusal loop. The one confidently wrong answer (`cmp-rd-2024`) says Apple's R&D was higher, which is right, and cites both rows, but doesn't write the figures in the text.
  - **Limit of the new metric:** it counts answers *missing* the expected figures, so it can't tell a thin answer from a wrong one. Read each case before quoting it.
  - **Mean tokens and p95 fell,** mostly because fewer runs looped; the median didn't move. That's probably variance, so not an efficiency claim.
- **Verdict:** keep. No measurable cost, and it removes the mislabelling that produced the $48.1 billion answer.

### 7. Diagnosed why the right table ranked 5th *(analysis, no code change)*

- **Question:** in the Microsoft capex search ("additions to property and equipment", FY2024), why did the cash flow statement holding 44,477 rank only 5th of 6, behind fair-value and lease passages?
- **Measured by:** each passage's position in the two rankings that get combined, plus the words each passage actually contains:

  | Final | Passage | Meaning rank | Keyword rank | Contains "additions" |
  |---|---|---|---|---|
  | 1 | Level 3 fair-value inputs | 1 | 4 | no |
  | 2 | Property and equipment note (balances) | 5 | 6 | no |
  | 3 | Lease right-of-use assets | 3 | 13 | only "additionally" |
  | 4 | Lease balance sheet details | 6 | 11 | no |
  | **5** | **Cash flow statement (44,477)** | **20** | **3** | **yes, exact phrase** |
  | 6 | Balance sheet | 2 | 23 | no |

- **Findings:**
  - **Meaning-based search can't read tables.** A table of about 40 numbers has no clear topic, so the right passage was 20th there, while prose about property in general ranked 1st to 6th.
  - **Keyword search counts every word the same.** "Equipment" scores as much as "additions", even though "additions" is the word that separates capex from everything else. Word roots also mislead: "additionally" matches "additions".
  - **Combining the two lists rewards being decent in both.** That beat the one passage with the exact phrase and figure.
  - **The two keyword top hits** (MD&A sentences with the exact phrase) weren't in the meaning-based top 50 at all, so they fell out of the top 10.
  - **The agent ignored its own instruction** to name the statement in its query ("cash flow statement …"). Its query was the bare phrase.
- **What it led to:** 8 slots (entry 5) as a safety margin, the labeling rule (entry 6) for when the row is missed, and a proposed fix not built yet: keep passages containing every query word on top through the combining step, capped at 3 of 8 places.
- **Interview angle:** tracing a wrong answer back to its cause, from the answer to the citation to the ranking to the scoring of each search.

### 8. Previous-year fallback on a repeat search *(dev-tested; neutral on dev, kept)*

- **Problem:** `googl-layoff` (held-out test) failed in all 3 runs. "Approximately 12,000 roles" is only in the FY2022 10-K, filed a month after the January 2023 announcement, as a subsequent event. The agent searched FY2023 only, 3 to 5 times per run, then said the filings don't give the number. Those runs used 32k–55k input tokens against a 6.4k median. 8 slots can't fix it, because the year filter excludes FY2022 entirely.
- **By doing** (commit `c86a6a5`, branch `prior-year-fallback`):
  - **Trigger:** when the agent searches the same company and the same years a second time, which means its first search missed, the search also covers the year before. A first search is unchanged.
  - **Cap:** the added year fills at most **2 of the 8 slots**, the lesson from entry 4, where uncapped extra years took over half the slots.
  - **Note to the agent:** the results begin with a note that the previous year was searched, and why.
  - **Tests:** 5 new unit tests cover the trigger and the cap.
- **Mechanism check** (diagnostic only: `googl-layoff` is a test question, so it can't count as a held-out gain): replaying the agent's logged searches through the new code, "12,000 roles" now ranks 1st to 3rd on the second search in all 3 runs. Before, it was never returned.
- **Expected cost:** none on first searches. Only questions that already re-search pay for it, and today those are the ones that loop.
- **Risk:** on a repeat search, 2 slots go to the previous year's filing, whose comparison columns could pull in a wrong-year figure.
- **Result:** dev run `dev-20261108-040050`, compared with the labeling-rule run (`dev-20261108-035228`), which is the same code without the fallback:

  | | Labeling rule | + fallback |
  |---|---|---|
  | Runs correct | 166/168 | 163/168 |
  | Questions correct on all 3 runs | 54/56 | 52/56 |
  | Runs with a repeat search, where the fallback can fire | 13 (12 correct) | 13 (12 correct) |
  | Median input tokens per answer | 7,457 | 7,464 (flat) |
  | Latency p50 / p95 | 2.5s / 4.9s | 2.5s / 5.9s |

  - **The drop isn't the fallback.** 4 of the 5 misses had no repeat search, so they ran exactly the same code as the labeling run: `cmp-googl-cloud` ×2 gave only the change, `aapl-buyback-2024` answered in shares, and `nvda-arm` flagged a correct answer as incomplete. The fifth, `ref-future-year` (a refusal question about fiscal 2030), repeated its FY2025 search 4 times and ended in a validator failure. Nothing wrong was shown, and the same question failed this way at 6 slots too.
  - **No cost:** median tokens are flat, because the fallback only adds passages on repeat searches.
  - **No measurable benefit on dev either,** because no dev question needs a previous-year filing any more. The one that did, `nvda-split-2021`, was already fixed by 8 slots. The only evidence of benefit is the mechanism replay above, on a test question.
- **Lesson worth quoting in interviews: the noise floor.** Two runs that are identical for 163 of 168 answers scored 166 and 163. **About ±3 runs (2%) is noise** for this eval at 3 runs per question, so earlier dev differences of that size aren't real gains or losses either.
- **Verdict:** keep. It's deterministic, costs nothing on normal questions, and fixes a confirmed failure mechanism. To prove it, add dev questions whose answer is only in the previous year's filing (subsequent events, outlook), then run them with and without the fallback.

### 9. Push to 95%: round 1, three fixes from a team of agents *(dev-tested: targets fixed, score flat at 52/56)*

- **Goal:** 54 or more of 56 dev questions correct on all 3 runs (≥95%), in two dev runs in a row, because the noise floor is about ±3 runs. At most 4 dev runs. The held-out 49/54 isn't the target, because tuning against it would make it worthless.
- **Baseline:** `dev-20261108-040050`, 52/56 questions on all 3 runs, 163/168 runs.
- **By doing:** three agents in parallel, each fixing one cause of that run's misses, each limited to its own files:
  1. **Instructions** (`instructions.md`). Two edits:
     - `cmp-googl-cloud` had answered with only the change. A change question now needs the figure for each period plus the change, each cited, with a search for the figures if the agent only has the change sentence.
     - `nvda-arm` had given a correct answer but flagged it as incomplete. `insufficient_evidence` is now only for gaps in what the question asks, not for extra detail it didn't ask for.
  2. **Question wording** (`gold.jsonl`, dev only). `aapl-buyback-2024` now asks "How much did Apple spend repurchasing…" instead of "How much of its common stock…", which could fairly mean a share count. Key unchanged.
  3. **Out-of-range years** (`agent.py`, 4 new tests).
     - **Problem:** a search for FY2030 used to return "No passages found." with no reason. The agent then drafted around FY2025 figures until citation retries ran out: `ref-future-year`, which used 90k tokens and ended in a validator failure.
     - **Years after 2025:** searches now return a clear message that no later 10-K exists and that other years' figures don't answer the question.
     - **Years before 2021:** these now search FY2021, whose 10-K reports earlier years as comparatives.
     - **The fallback** can no longer add a year before 2021.
- **Not fixed:** `ref-forecast` and `ref-amzn-capex-2027` still hit the request limit (about 150k tokens) in some runs. Their searches only used years the filings cover. The agent's diagnosis: the validator's retry message ("search for the passage that states each one") sends a refusing agent back to searching. That's the candidate for round 2.
- **Result:** `dev-20261108-065626` (commit `3ed7037`): **52/56 questions on all 3 runs, 164/168 runs**, compared with 52/56 and 163/168 before.
  - **Every target was fixed:** `cmp-googl-cloud` 3/3, `nvda-arm` 3/3, compare 24/24, refusals 27/27. That includes `ref-future-year`, `ref-forecast` and `ref-amzn-capex-2027`, which used to loop.
  - **4 other questions missed once each,** for 4 different reasons:
    - `aapl-buyback-2024` answered $94,949M, the cash flow line for repurchases. That's correct for the reworded "how much did Apple spend", so the rewording made the key too narrow.
    - `aapl-americas-2023`: the validator said "quote is too short" 4 times without showing the full row, and the run failed.
    - `googl-employees-2024`: three FY2024 searches missed "183,323 employees", and the agent refused.
    - `nvda-split-2021`: a 5-year search missed the FY2022 passage, and the agent said there was no July 2021 split.
  - **Lesson:** at this level, each run's misses are mostly different questions. Fixing one cause at a time removes its misses, but the total moves only as fast as new rare failures appear. That's why the target needs two runs in a row.

### 10. Push to 95%: round 2 *(dev-tested: 53/56, 0 confidently wrong)*

- **By doing:**
  - **Instruction (`instructions.md`):** never say an event didn't happen or a fact doesn't exist because the passages don't show it; say the passages don't show it (`nvda-split-2021`).
  - **Validator (agent):** when a quote is too short, suggest the full row or sentence it came from (`aapl-americas-2023`). When a refusing answer carries uncited figures, tell the model to remove them rather than search for them (the old refusal loops).
  - **Retrieval (agent): merge the two search rankings with `RRF_K` 10 instead of 60.**
    - **Cause, shared by both misses:** at 60, a passage near the top of one ranking but low in the other lost to passages both rankings placed in the middle. For the employees question, the passage with "183,323" ranked 2nd in one ranking and 37th in the other, and merged down to 9th–13th. Financial tables that both rankings placed around 5th–15th took its slot.
    - **Replay of all 424 logged dev searches** (341 search/evidence pairs):

      | RRF_K | Found in the top 8 | Mean reciprocal rank |
      |---|---|---|
      | 60 (before) | 326/341 | 0.701 |
      | 15 | 330/341 | 0.704 |
      | **10 (kept)** | **333/341** | **0.721** |
      | 8 | 333/341 | 0.722 |

    - **Gains and losses:** **7 passages gained, 0 lost.** 11 passages dropped 1–3 places but stayed in the top 8. Values from 8 to 12 give the same result, so 10 isn't a lucky pick.
    - **Alternative tried:** guaranteeing each ranking's top 1–3 a place scored worse (0.68 mean reciprocal rank).
  - **Answer key (agent):** let a figure accept alternatives, so `aapl-buyback-2024` takes either $95.0 billion (repurchased) or $94,949 million (cash spent). Both are correct.
- **Result:** `dev-20261108-071244` (commit `284ef44`): **53/56 questions on all 3 runs (94.6%), 165/168 runs, 0 confidently wrong**, compared with 52/56, 164/168 and 2 before. Right source cited: 138/140.
  - **All 4 of round 1's misses were fixed in this run.**
  - **3 new misses:**
    - `cmp-aws-ic-2024`: the validator said "The answer has no [n] markers" 4 times, and the run failed.
    - `ref-app-store`: a correct refusal, but the model kept including the uncited figure 96,169 (Services net sales) despite being told 4 times to remove it, and the run failed.
    - `googl-employees-2024`: 5 searches with no year filter, across all of Alphabet's filings, missed the 2024 headcount (84k tokens).
  - **Pattern:** citation failures, where the model repeats a rejected draft until its retries run out, now happen 1–2 times in every run. That's the most common single cause left. The run logs don't keep the rejected drafts, so the reason the model ignores clear messages can't be seen yet.

### 11. Push to 95%: round 3 *(target met: 56/56, then 54/56 on the same code)*

- **By doing:**
  - **Citation retry loops (agent):**
    - **Logging:** every rejected draft (answer text and citation numbers) is now written to the log, so loops can be diagnosed from eval logs.
    - **Marker formats:** `[1, 2]`, `[^1]` and `【1】` are now rewritten to `[1][2]` / `[1]` instead of rejected. The "no markers" message was also wrong in one case: it fired when markers didn't match any citation number. It now says which numbers exist and shows an example built from the draft's own first sentence.
    - **Refusals with an unsourced figure:** on the last retry, sentences containing the figure are removed and the trimmed refusal is checked again, instead of the run failing. This applies only to refusals.
    - 15 new tests.
  - **Searches without a year (agent):**
    - **Change:** keep the year in keyword search terms when no year filter is set. Before, the code stripped it on the assumption that the filter handles it.
    - **Replay of all 512 logged dev search/passage pairs:** found rose from 499 to **501**, with 0 lost and no rank worse. MRR went from 0.7235 to 0.7242.
    - **Rejected variant:** a stronger "boost passages containing the year" scored 503, but would have been tuned on one question, so it wasn't kept.
    - **Diagnosis:** with no filter, meaning-based search ranks every year's balance-sheet table ("as of December 31, 2024") above the headcount sentence. So this question stays fragile unless the agent passes a year filter.
- **Budget:** runs 3 and 4 of 4. Reaching the target needs 54/56 or better in both, on the same code.
- **Result: target met.** Two runs in a row on the same code (`dc96e7c`), with nothing changed between them:

  | | Round 2 | Round 3 run | Confirmation run |
  |---|---|---|---|
  | Run file | `dev-20261108-071244` | `dev-20261108-072726` | `dev-20261108-073636` |
  | Questions correct on all 3 runs | 53/56 | **56/56 (100%)** | **54/56 (96.4%)** |
  | Runs correct | 165/168 | 168/168 | 166/168 |
  | Runs ending in a failure | 2 | **0** | **0** |
  | Wrongly refused | 1/141 | 0/141 | 0/141 |
  | Confidently wrong | 0/140 | 0/141 | 2/141 |
  | Latency p50 / p95 | 2.5s / 5.9s | 2.5s / 6.0s | 2.4s / 5.9s |
  | Mean input tokens per answer | 11,808 | 11,226 | 11,927 |

  - **The safety nets barely had to work.** In both runs, the new "remove the unsourced figure from a refusal" path fired **0 times**. Citation rejections happened 33 and 18 times and all recovered on retry, so the run failures went away because the retry messages became actionable, not because answers were trimmed.
  - **The confirmation run's 2 misses aren't wrong figures:**
    - `aapl-buyback-2024` answered "$94.949 billion", which is correct ($94,949 million written in billions). The answer key only accepts "94,949" or "95.0", so it's scored wrong. That's a scorer limit, left unchanged so the result isn't tuned after the fact.
    - `cmp-googl-cloud` gave only the $10.1 billion change in 1 of 3 runs. The round 1 instruction isn't followed every time.
  - **Honest framing:** these are dev numbers, and every fix was chosen while looking at dev misses. They show the fixes work on dev, not that the system is 96–100% accurate on unseen questions. 100% is the top of the ±3-run noise band, and 54/56 is closer to typical. To claim it as a result, write a new held-out set and run it once.

### Summary of the 95% push (rounds 1–3)

- **Accomplished:** dev accuracy rose from **52/56 (93%) to 54–56/56 (96–100%)** over two runs in a row, and **run failures fell from 1–2 per run to 0**, within a 4-run budget.
- **Measured by:** 3 runs per question, a fixed 56-question dev set, and a stop rule of two runs in a row at 54 or better, set up front because of the ±3-run noise floor.
- **By doing:** 7 fixes from teams of agents working in parallel, each limited to its own files, with retrieval changes kept only when a replay of every logged search showed no loss:
  1. Instructions: change answers need both values; don't flag missing detail the question didn't ask for; never claim something didn't happen because the passages don't show it.
  2. Clear refusals for years outside the filings.
  3. `RRF_K` 60 → 10 (replay: 326 → 333 of 341 passages found, 0 lost).
  4. Actionable validator retry messages: show the full row for a short quote; tell refusals to drop unsourced figures.
  5. More citation-marker formats accepted, and rejected drafts logged.
  6. Years kept in keyword search when there's no year filter.
  7. Answer-key fixes: a reworded question, and alternative correct figures.

### 12. Second held-out set: the dev gains didn't carry over *(measured once)*

- **Why:** the first held-out set (49/54) was spent, because fixes were designed after reading its misses. Measuring the post-push version needed fresh questions.
- **By doing:**
  - Froze the system as tag `locked-test2-dc96e7c`.
  - Three agents drafted 46 questions from the filings, with the same mix as the first set and no reused facts.
  - A fourth agent checked every key against the filing text and found 5 problems before the run: a figure restated in a later filing, two questions with two valid figures, a term mismatch, and one "refusal" the filing actually answers, which was dropped.
  - Ran the 45 questions once (commit `d61b823`, which changed eval files only; `backend/app` is identical to `dc96e7c`).
- **Result** (`test2-20261108-083950`): **40/45 questions correct on all 3 runs (88.9%)**, 129/135 runs (95.6%), 1 run failure, 4 confidently wrong runs. Refusals: 7 questions, 20/21 runs. p50 latency 2.4s.
- **The 5 misses, 4 of them real errors:**
  - `t2-cmp-net-income-2023` concluded Microsoft's net income was higher, while citing figures that show Alphabet's was.
  - `t2-googl-first-dividend` said dividends were first paid in April 2024. April is when the program was announced; payment started in June.
  - `t2-msft-buybacks-2025` used a narrative $13.0 billion figure, although the question asked for the cash flow statement figure ($18,420 million).
  - `t2-googl-buybacks-2023` wrote "$62.184 billion" while quoting $62.2 billion.
  - `t2-ref-switch-stocks`, an advice question, ended in a validator failure with nothing wrong shown.
- **What it means:**
  - The dev push (93% → 96–100%) **did not show up as a held-out gain**: 88.9% now against 90.7% on the first held-out set, a difference of one question, within noise.
  - The held-out misses are new kinds of error the dev set never surfaced: a wrong conclusion from correct figures, a confused date, an ignored source instruction, made-up precision. So part of the dev gain was fitting the dev set.
  - Two independent held-out sets agree on about **89–91%** question-level accuracy and **94–96%** run-level accuracy.
- **Interview angle:** a second held-out set exposed overfitting the dev set alone would have hidden. Lead with the held-out numbers. The dev push is evidence of debugging method, not of a higher accuracy.
- **Not tuned on:** these 45 questions are now spent like the first set. Fixes for these kinds of error have to be found and tested on dev questions of the same type.

### 13. BM25 keyword ranking *(failed the pre-registered replay gate; adopted later by the user's decision)*

- **Why:** keyword search ranks with Postgres `ts_rank_cd`, which gives every word the same weight however common it is, so the right table row can lose to prose (entry 7). BM25 weights rare words more.
- **By doing:** a planning agent, then two build agents in parallel on branch `bm25`, each owning separate files.
  - Lucene BM25 with k1 = 1.2 and b = 0.75, fixed in advance with no tuning on dev. It is scored in Python from term counts read from the stored tsvectors, so no schema change was needed. Corpus statistics come from `ts_stat` (4,365 chunks, average length 177 words) and are cached per process.
  - Two versions: A keeps the exact-phrase and all-words tiers above BM25; B ranks by BM25 alone.
  - The rule, set before any results: adopt only if the replay finds at least as many expected passages with **zero lost**, then pass a full dev run.
- **Measured by:** an offline replay of all 774 logged searches (316 unique) from 5 dev run files since `dev-20261108-040050`, counting expected passages in the top 8 (`backend/evals/scratch/replay_bm25_output.txt` on branch `bm25`).

  | Version | Found | MRR | Gained | Lost | Keyword search ms (median / max) |
  |---|---|---|---|---|---|
  | current | 836/849 | 0.730 | | | 72 / 97 |
  | A (tiers + BM25) | 842/849 | 0.752 | +7 | −1 | 91 / 234 |
  | B (BM25 only) | 838/849 | 0.759 | +9 | −7 | 93 / 232 |

- **Result: neither version passes, so no paid dev run was made.**
  - A lost one `nvda-split-2021` passage, which ranked 6th today.
  - B lost six `cmp-nvda-gaming` passages, which ranked 8th today, plus that same `nvda-split-2021` passage.
  - The branch stays unmerged as a record (`75272e0`).
- **What it showed:** the idea behind the experiment was wrong. In this corpus "additions" isn't rare: it appears in 1,334 of 4,365 chunks, against 685 for "property" and 465 for "equipment". So BM25 can't solve entry 7's case by weighting rare words. A's gains (`googl-employees-2024`, `cmp-nvda-gaming`) are real but small, and dropping the tiers (B) loses table rows, as the plan warned length normalization might.
- **Interview angle:** a promising change (+7 passages, MRR 0.730 → 0.752) was turned down by a rule written before the results, and the replay also showed that the reason for trying it didn't hold in this corpus.
- **Follow-up, decided after seeing the replay:** the user asked for the paid dev run on A anyway, to see whether answer accuracy changes. A was wired into the retriever (`94ec744` on `bm25`) and run once (`dev-20261108-235034`).

  | Run | Runs correct | Questions right on all 3 | Failures | Median input tokens | Mean | Max |
  |---|---|---|---|---|---|---|
  | baseline `dev-20261108-072726` | 168/168 | 56/56 | 0 | 7,666 | 11,226 | 119,911 |
  | baseline `dev-20261108-073636` | 166/168 | 54/56 | 0 | 7,661 | 11,927 | 189,577 |
  | BM25 A `dev-20261108-235034` | 168/168 | 56/56 | 0 | 7,630 | 10,253 | 78,849 |

  - A passes rule (b): 56/56 on all 3 runs, 0 failures, median tokens −0.4%.
  - **It is not an accuracy gain.** It ties the best baseline run, and the +2 runs over `073636` is within the ±3 noise floor. The two questions `073636` missed (`aapl-buyback-2024`, `cmp-googl-cloud`) are ones where A changed no retrieval in the replay, so the difference is run-to-run variation. Lower mean and maximum tokens come from fewer long refusal loops, which also vary from run to run.
  - **Status:** A failed rule (a) and passed rule (b).
- **Adopted, overriding the pre-registered rule:** the user chose A for better retrieval (net +6 passages, MRR +0.022) and as the standard hybrid setup (vector search plus BM25), at no measured cost in accuracy or tokens.
  - A team of two agents removed the `ts_rank_cd` search and version B, and updated the retrieval README (`03b7fdf`, merged in `319d45a`).
  - Claim it as "better retrieval, accuracy unchanged", never as an accuracy gain. It has no held-out score, because both held-out sets are spent, so the headline table is unchanged.

### 14. Citation support score, graded blind with planted errors *(measured once)*

- **Why:** every eval summary said "Claim support (hand): not graded yet". For a citation-focused assistant, whether each citation actually backs its sentence is the headline quality number.
- **By doing:**
  - `backend/evals/build_citation_set.py` samples one citation per answered non-refusal question from both held-out runs (`test-20261108-010804`, `test2-20261108-083950`), seeded.
  - It plants 8 unsupported decoys, each replacing its source row so nothing repeats: 4 with a figure's digits swapped and 4 with a same-ticker quote that doesn't back the sentence.
  - The answer key was kept outside the repo. The script regenerates it deterministically, given a path outside the repo.
  - A Claude agent graded all 84 rows blind. It never saw the key, the build script or the run files, and read each quote in the filing with its table headers.
  - The rule was "y" only if the quote supports every claim: figure, unit, period, company and line item.
- **Result:**
  - **The grader caught 8 of 8 planted errors.**
  - **67 of 76 real citations (88%) fully support their sentence**: 37/41 on test and 30/35 on test2. The graded sheet is `backend/evals/citation_grading/sheet_graded_claude.csv`.
- **The 9 unsupported citations:**
  - 5 are comparison answers whose sentence combines figures from two sources under one citation, which backs only one side (`C43`, `C57`, `C80`), or an earlier-year figure missing from the quote (`C07`, `C71`).
  - 2 are summaries that claim more than the quote says (`C24`, `C27`).
  - 2 are figures more precise than the quote (`C28`, and `C51` "$62.184B" for a quoted $62.2B).
  - The precision case is the same one the held-out misses showed (entry 12).
- **Caveats:**
  - It was graded by Claude, not by hand. `sheet.csv` is untouched for a blind hand grade.
  - The rule is strict: it judges each citation alone, so a comparison sentence whose two citations together support it still counts as unsupported for each citation. That points to a fix: one citation per figure in comparison sentences.

### 15. Docling PDF extraction gate for FinanceBench *(phase 0 of `docs/pdf-uploads-plan.md`; passed)*

- **Accomplished:** confirmed that Docling's PDF pipeline keeps table figures attributable to the right period before building PDF ingest, and sized the ingest caps from the real FinanceBench documents instead of guessing.
- **Measured by:** a scoring rule fixed in the plan before any run. A figure is attributable only if its chunk holds the header row and the figure's row, the row has one cell per period, and the figure sits in its gold period's column. Gold values come from FinanceBench's evidence pages; the 16th figure was checked against the raw PDF text.
- **By doing:**
  - `data/download_financebench.py` fetched the 150-question open-source sample and the 84 PDFs it references (32 companies, 159 MB).
  - `data/financebench_gate.py` counted pages with pypdfium2, then ran Docling (`do_ocr=False`, tables on) and the corpus chunker (HybridChunker, Markdown tables, 512 tokens) one document per process.
  - Gate documents: AMD FY2022 10-K, Pfizer Q2 2023 10-Q and MGM Q4 2022 earnings release, plus PepsiCo's FY2021 10-K (the largest) for timing.
- **Result:**
  - **16/16 figures attributable** (15 pre-chosen across 3 documents, plus 1 added to reach 3 split-table cases). Pass mark was 13/15.
  - **0 of 4,043 table rows** across the 4 documents have a cell count unlike their header. All three split-table cases (two across chunk breaks in AMD's balance sheet and cash flow statement, one across a PDF page break in PepsiCo's cash flow statement) carry the repeated header row into the continuation chunk.
  - Every chunk has a page number, and every chunk is at most 512 tokens. Docling's page numbers equal FinanceBench's zero-based evidence page plus 1.
  - **Sizing:** 12,013 pages in total. The largest document is PepsiCo FY2021 at 549 pages and 794 chunks, which took 746 s (1.36 s/page) at a peak of 6.4 GB. The other gate documents ran 1.8–7.2 s/page (table-heavy pages are slower) at peaks of 1.9–3.5 GB. Measured on a 16-core Windows PC with up to 3 conversions running at once, so per-page times are inflated.
  - **Plan changes:** the 300-page cap would have rejected 4 FinanceBench documents, so the page cap becomes 660 (largest plus 20%) and the chunk cap stays 1,000 (largest is 794).
- **Caveats:** I chose and scored the figures myself, not blind, from 4 documents out of 84. Memory is Windows peak working set; the Fargate size must be re-measured on Linux in stage 2.

### 16. FinanceBench preview harness *(measured once: 9/14 against the gold key)*

- **Accomplished so far:** a FinanceBench run on the 14 questions over the 4 phase 0 documents, with no database change and no app code change.
- **By doing:** `backend/evals/financebench.py` holds the chunks in memory, embeds them once (cached in `data/financebench/embeddings/`), and fuses cosine and BM25 rankings with the app's own `reciprocal_rank_fusion` and `bm25.rank`. A separate agent copy uses the app's model, `DraftAnswer` output and grounding validator. Its instructions are `instructions.md` with the five-company rule swapped for a document list and a `document` filter. Tests: `tests/evals/test_financebench.py`.
- **Not the FinanceBench score:** the search is in memory, keyword search doesn't stem, and the store holds 4 documents instead of 84.
- **Found so far:**
  - The grounding validator rejected a correct three-figure sum. AMD's quick assets, 4,835 + 1,020 + 4,126 = 9,981, were rejected 3 times and the answer failed (`financebench-preview-20261109-032647`). The live app has the same validator, and FinanceBench asks for many multi-input calculations.
  - On the rerun, the same question was answered correctly (quick ratio about 1.6x against the gold 1.57, citing the evidence page), at 22,353 input tokens. The other 13 questions failed with OpenAI 429 "no credits remaining" (`financebench-preview-20261109-032710`).
- **Result** (`financebench-preview-20261109-034352`, `gpt-5.4-mini`, graded by Claude against the gold key in `..._grading.csv`):

  | Measure | Result |
  |---|---|
  | Correct against the gold key | **9/14 (64%)** |
  | Evidence page retrieved | 13/14 |
  | Evidence page cited | 12/14 |
  | Completed without a failure | 14/14 |
  | Latency | p50 4.0s, p95 6.1s |
  | Tokens per answer | 12,913 in, 395 out |

- **The 5 misses:**
  - **3 are the system's errors, all reasoning, none retrieval:** a wrong ratio (AMD quick ratio stated as 1.9x; its own cited inputs give 1.57), a self-contradicting answer (AMD segment growth), and the total separation cost given where the question asked for the remaining cost (Pfizer).
  - **MGM is the system's error too** (first logged as a doubtful gold, corrected on 2026-11-08). The release gives Adjusted EBITDAR 3,497,254, rent 1,950,566 and D&A 3,482,050, so Adjusted EBIT = −1,935,362 thousand. The gold "negative, so 0" is right, and the models' EBITDAR-based ratio is wrong.
  - **1 is a confirmed gold error:** Pfizer `02419`'s "Yes, it's spinning off Upjohn".
    - The 10-Q says the spin-off was completed in November 2020 ("we and Mylan completed the transaction to spin-off our Upjohn Business", p.37; "the 2020 spin-off", p.14; "spun-off on November 16, 2020", p.6).
    - The gold's cited passage (p.41, the $700M separation cost) is leftover cost from that spin-off, so the system's "no" is right.
    - Each grading sheet now has an `adjudicated` column: the official key, except for confirmed gold errors. **Adjudicated: 10/14.**
- **The grounding validator gets arithmetic wrong in both directions:** it rejected a correct three-figure sum (finding above) and let through a wrong ratio (1.9x).
- **Caveats:** 14 questions from 4 documents chosen for their tables, a 4-document store, an in-memory search, and grading by Claude, not by hand. One run per question. Not comparable with published FinanceBench scores.

### 17. Code-checked calculations in the grounding validator *(dev-tested; no regression; kept)*

- **Accomplished:** wrong ratios no longer pass, and correct multi-figure calculations no longer get rejected. The AMD quick ratio went from a wrong 1.9x to a code-computed 1.57x.
- **Why:** offline, the old validator rejected a correct three-figure sum (9,981), a correct 1.57x and a correct $70M, and passed a wrong 1.9x and 9.9x. It only accepted two-figure sums and shares, and never checked "x" ratios.
- **By doing:** two designs were proposed by two agents acting as senior engineers: a smarter prose parser, and model-written working checked by code. The second was chosen.
  - `DraftAnswer.calculations` holds expressions such as `(4,835 + 1,020 + 4,126) / 6,369`.
  - `validator.calculated` evaluates them with a stdlib `ast` whitelist (`+ - * /` and brackets; no names, calls or powers). Every input must be a number stated in a cited quote, with 1 and 100 free.
  - Results back figures in the answer at scales of 1, 100 and millions, billions or trillions.
  - Ratios ("1.57x", "1.6 times") must come from a calculation or be stated in a cited passage. There is no pair-guessing.
  - A rejection now tells the model the true result ("… = 1.56712"). A claimed "= 1.88x" inside a calculation is ignored, not rejected. The model did write that, and the wrong 1.88 had blocked the true result from being shown.
  - One line was added to `instructions.md`. 17 new validator tests; 275 in the fast suite.
- **Free regression replay:** with no `calculations`, every old check behaves exactly as before, so only the new ratio check can change a verdict. Across 2,425 stored public eval answers, it first flagged 4: a product name "A100X" and an inline "281,724 × 100". After tightening the pattern: **0 of 2,425**.
- **FinanceBench, same 14 questions** (`financebench-preview-20261109-053410`): **9/14 again**, so no net change.
  - The quick ratio was fixed.
  - AMD cash flows was lost to wording that varied between runs: it led with "financing lost the most" and never named operations.
  - Tokens per answer fell from 12,913 to 10,995; p50 latency went from 4.0s to 3.2s.
  - Calculations were used in 5 of 14 answers.
- **Dev regression run** (`dev-20261109-053549`, gpt-5.4-mini, 56 questions × 3): **167/168 runs correct (99%), 55/56 questions correct on all 3 runs**, 0 failures, 0 wrongly refused. The one miss was `cmp-googl-cloud` in 1 run. p50 2.7s; 12,322 input tokens per run. Before this change the same code scored 56/56, then 54/56, so this is within the existing run-to-run range. Not rerun on the held-out sets, which are kept for when the code is frozen.
- **Still wrong, other causes:** AMD segments (Client named against its own +63.6% calculation), MGM (Adjusted EBITDAR used as Adjusted EBIT, now with the right arithmetic), Pfizer remaining cost ($700M total given), Pfizer spin-off (disputed gold).
- **Lesson:** one run per question can't show a one-question gain. FinanceBench needs 3 runs per question, as the public evals already use.

### 18. Answering model: gpt-5.4 against gpt-5.4-mini on the FinanceBench preview *(measured once)*

- **Accomplished:** **9/14 (64%) → 11/14 (79%)** on the same 14 questions by switching only the answering model (`--model gpt-5.4`), with the entry 17 validator. The live app still uses mini.
- **Measured by:** `financebench-preview-20261109-054210` (gpt-5.4) against `financebench-preview-20261109-053410` (mini, same code), each graded by Claude in its `_grading.csv`.

  | | gpt-5.4-mini | gpt-5.4 |
  |---|---|---|
  | Correct against the gold key | 9/14 | **11/14** |
  | Evidence cited | 10/14 | 13/14 |
  | Latency p50 / p95 | 3.2s / 7.6s | 7.9s / 21.2s |
  | Tokens per answer | 10,995 in, 376 out | 10,113 in, 585 out |

- **What gpt-5.4 fixed:** AMD segments (Data Center, where mini named Client in both its runs) and AMD cash flows. It also included the $2M related-party receivables in the quick ratio, as the gold does.
- **What it didn't:**
  - Pfizer remaining cost: both models gave the $700M total.
  - MGM: gpt-5.4 now says plainly that Adjusted EBIT isn't reported and labels its 5.88x as EBITDAR-based. That is honest but wrong: Adjusted EBIT can be worked out from the release (EBITDAR − rent − D&A = −1,935,362 thousand), and the gold "0" is right.
  - Pfizer spin-off: disputed gold.
  - Of the 3 remaining misses, MGM is a real model error (a related figure used in place of the one asked for). Pfizer remaining cost has a gold that misreads its source (77.78 = 700 / 0.9 − 700, treating $700M as the 90% incurred); the right answer is about $70M. Pfizer spin-off has a confirmed gold error, so adjudicated, gpt-5.4 scores **12/14** and mini 10/14.
- **Cost:** about 2.5× the latency. The price per token is higher too; it isn't measured here.
- **Caveats:** one run per model on 14 questions, so 2 questions is within run-to-run noise. Claude graded, not a person.

### 19. Second FinanceBench batch: 14 questions on 15 untouched documents *(measured twice)*

- **Setting:** the first 14 questions over the first 15 PDFs that finished converting (3M, Activision Blizzard, Adobe, Amazon, Amcor, AES), none used for tuning. The store held all 15 documents, which is harder than the first batch's 4. gpt-5.4-mini, with the uncommitted prompt edits from the team review.
- **Run 1** (`financebench-preview-20261109-063645`): **8/14**. Two answers failed grounding.
  - The validator rejected the `/ 2` of an average ("6,489 / ((253 + 282) / 2)"), because only 1 and 100 were free constants.
  - It also rejected the stated intermediate average, $267.5 million.
- **The fix:**
  - The free constants become 1–12, 100, 360 and 365 (averaging counts, quarters and months, percents, day counts).
  - Every step inside a checked calculation can now back a figure.
  - Two tests added; 277 pass.
- **Run 2, after the fix** (`financebench-preview-20261109-064108`): **10/14 (71%)**, 14/14 completed, evidence retrieved 14/14 and cited 12/14. Both grounding failures now answer correctly (24.26x and 0.83x).
- **The 4 misses, all reasoning, no retrieval:**
  - 3M quick ratio: accounts receivable left out of quick assets in both runs, giving 0.39x vs 0.96x. The validator checks the arithmetic, not which inputs were chosen.
  - 3M segment growth: "exclude M&A" ignored in both runs (Transportation and Electronics instead of Consumer, −0.9% organic).
  - 3M capital intensity: answered "yes" (gold "no"), after hedging in run 1.
  - Adobe margins: "Yes, improved" next to its own 36.8% → 34.6%, after being right in run 1. The new comparison clause didn't stop it.
- **Run-to-run noise:** 3 questions changed verdict between the two runs, which is more than the fix itself changed.

### 20. gpt-5.4 on both batches with the current prompt and validator *(measured once)*

- **Runs:** batch 1 `financebench-preview-20261109-064815`, batch 2 `financebench-preview-20261109-065025`. gpt-5.4, with the uncommitted prompt edits, the calculation validator and the averaging fix.

  | | gpt-5.4-mini (latest) | gpt-5.4 (latest) |
  |---|---|---|
  | Batch 1 (AMD, MGM, PepsiCo, Pfizer) | 9/14 official, 10 adjudicated (`053410`, before the prompt edits) | 10/14 official, **12 adjudicated** |
  | Batch 2 (3M, Activision, Adobe) | 10/14 (`064108`) | 9/14 |
  | **Both, 28 questions** | **19/28 official (68%), 20 adjudicated (71%)** | **19/28 official (68%), 21 adjudicated (75%)** |

- **What gpt-5.4 fixed:**
  - Pfizer remaining cost, about $70M, code-checked (adjudicated only, since the key says 77.78).
  - 3M segment growth: Consumer −0.9% organic, which mini got wrong twice.
  - 3M quick ratio: now includes receivables (0.85x), but the gold uses current assets minus inventories (0.96x).
- **What it got wrong:**
  - MGM coverage: a grounding failure, then a refusal. The validator rejected a correct thousands-to-millions conversion ("$594.954 million" for a table's 594,954 in thousands), because it assumes filing tables are in millions.
  - Pfizer regions: "International −60%" instead of the region breakdown (right in its earlier run).
  - Activision capex: stated 1.8% where its own ratios average 1.92%. The average wasn't in `calculations`, and the loose percent check ("any matching number backs a percent") let it through.
  - Adobe margins: "stable to slightly improving" against a decline.
  - 3M capital intensity and 3M margin drivers.
- **Conclusion:** on 28 questions, one run each, gpt-5.4 ties mini on the official key and leads by one question adjudicated. That is noise, not evidence. The earlier 11/14 vs 9/14 gap didn't hold up.
- **Validator gaps found, not fixed yet:**
  - Units in thousands (MGM, Adobe).
  - A percent stated without its calculation passes whenever any number in the passage matches.

### 21. Closed-book baseline: bare gpt-5.4 on the same 28 questions *(measured once)*

- **Accomplished:** a baseline for what the system adds. **The system answers 19/28 (68%) where bare gpt-5.4 answers 10/28 (36%), on the same questions: +9 questions, +32 points.** Adjudicated: 21/28 (75%) against 11/28 (39%).
- **Measured by:** `financebench-closedbook-20261109-070508` (`backend/evals/financebench_closed_book.py`). The question is the only input: no documents, search, prompt or validator. It is compared with the system runs `064815` and `065025` on gpt-5.4. Graded by Claude in `_grading.csv`.
- **Where the gap is:**

  | | Bare gpt-5.4 | The system (gpt-5.4) |
  |---|---|---|
  | All 28 questions, official | 10/28 (36%) | 19/28 (68%) |
  | All 28 questions, adjudicated | 11/28 (39%) | 21/28 (75%) |
  | Questions needing a figure from the filing (12) | **2/12**: only famous capex lines | 8/12 official, 9 adjudicated |
  | Answers stating an invented figure | **12/28** | 0 seen; figures must come from a cited quote |

- **What bare gpt-5.4 got right:** yes/no and "which segment" questions about well-known companies, plus two widely reported capex figures (3M $1,577M, PepsiCo $4.6B).
- **What it got wrong:** every ratio built from filing figures. It invented the inputs with confidence: Activision PP&E "$653M" (gold answer 24.26 vs its 9.56), Adobe operating income "$1,429M" (65.4% vs its 31.3%), MGM Adjusted EBIT "$2.36B".
- **Caveats:** one run each, 28 questions, Claude-graded. Grading was lenient to the baseline: yes/no answers counted as right without the figure, and right answers counted even when their supporting figures were invented.

### 22. Metrics audit, reproducible retrieval benchmark and run metadata *(measured; no app code change)*

- **Accomplished:** every headline number now re-derives from its run file. The 849-pair retrieval ablation was **re-executed on current code with identical hybrid and vector-only counts** (842/849, 761/849), and coverage was measured for the first time (**93% line coverage, 279 tests**).
- **Measured by:**
  - `evals.bench_retrieval`, run `retrieval-20261109-185245`: Recall@1/3/5/8/10/20, Hit rate, Precision, nDCG, MRR@8 and p50/p95/p99 latency for vector, BM25, hybrid RRF and the production path, on two fixed query sets.
  - `eval_answers --summarize` on the five headline runs.
  - `coverage` over the pytest suite.
- **By doing:**
  - Added the benchmark with a unit test.
  - Added a `questions right every run` line with a 95% Wilson interval to `--summarize`. It reproduced 49/54 and 40/45, which had been computed by hand.
  - Added commit SHA, embedding model, retrieval settings, prompt hash and machine to every run file's meta.
  - Wrote `docs/metrics-audit.md`, `backend/evals/README.md` and `RESUME_METRICS.md`.
- **New findings:**
  - Hybrid Recall@1 is 60.8% against 52.6% for vector-only.
  - On the 55 dev question-text queries, BM25-only reaches R@8 0.964 against hybrid's 0.909. That's 3 pairs, inside the intervals. Hybrid still leads at R@1 and MRR.
  - Production passages average 3,529 `o200k_base` tokens per search. Entry 5's ~3,800 had no run file.
- **Discrepancies found:**
  - BM25-only now finds 789/849 against the ablation's 791 (run at `75272e0`); the cause is unknown.
  - Entry 21's "12/28 invented figures": only 8 grading notes say "invents".
- **Caveat:** latency was measured with two Docling conversions running on the same machine. Production end-to-end p50 878 ms / p95 1,243 ms, including the query embedding, isn't quotable until re-run idle.

### 23. FinanceBench, the remaining 122 questions over all 84 documents *(measured once)*

- **Setting:** every FinanceBench open-source question except the 28 already answered (`--exclude` on the two gpt-5.4 runs), with all 84 converted documents in one in-memory store. That's 12,013 pages and 32,667 chunks, against 4 or 15 documents before. Model gpt-5.4-mini (the app's), one run, code `378ffa2` + uncommitted. Run `financebench-preview-20261109-225043`.
- **Result:** **89/122 correct (73.0%, 95% CI 64–80%)** against the official key, graded by Claude in `_grading.csv`. Not adjudicated: no gold answer was checked against the PDFs.
- **Combined with the earlier mini runs** on the other 28 (`053410` 9/14, `064108` 10/14): **108/150 (72.0%, CI 64–79%)** over the full open-source set. These are mixed builds and store sizes, so it's a coverage figure, not one controlled run.

  | | Value |
  |---|---|
  | Completed without a failure | 112/122. 8 grounding retry limit, 2 request limit |
  | Evidence page retrieved / cited | 95/122 / 68/122 |
  | Latency p50 / p95 | 4.6s / 13.1s |
  | Tokens per answer | 32,894 in, 504 out (about 3× the 15-document batch: more documents listed, and wider searches) |

- **The 33 misses:**
  - 10 ended in a limit, with no answer.
  - 5 had the right figures but a contradicting conclusion: #29, #87 and #118 opened "Yes" to "did debt increase" and then said it fell; #120 got the direction wrong; #93 named the wrong cash-flow category.
  - 7 are wrong computed figures (DPO ×2, CAGR, Ulta repurchase share, Walmart DPO arithmetic, Corning margin, Nike COGS).
  - 3 used the wrong document or period: a Pfizer 2023 10-Q for a 2021 question, a Q2 2023 guidance raise for a Q4 2022 question, and a fiscal year mislabelled.
  - The rest are missed facts (Ulta CEO, vote results, Adjusted EBITDA, restructuring $411M) or hedges.
- **Validator gaps seen again:** a correct conclusion next to its own contradicting figures still passes. The grounding retry limit also cost 8 answers, including simple balance-sheet lookups (MGM AP, Netflix current liabilities).
- **Caveats:** Claude-graded, one run, and the questions differ from the closed-book baseline. Compare against bare gpt-5.4 only on the 28 in entry 21.

### 24. gpt-5.4 vs gpt-5.4-mini vs closed-book on the 122 questions *(measured once each)*

- **Runs:** same 122 questions, same 84-document store, same code (`378ffa2` + uncommitted).
  - System, gpt-5.4: `financebench-preview-20261109-230747`.
  - System, gpt-5.4-mini: `-225043` (entry 23).
  - Bare gpt-5.4, question only: `financebench-closedbook-20261109-230730`.
  - All Claude-graded in `_grading.csv`. Compared with the new `evals.compare_runs`, which pairs questions and re-reads the sheets.

  | | mini + system | gpt-5.4 + system | bare gpt-5.4 |
  |---|---|---|---|
  | Correct | 89/122 (73.0%, CI 64–80%) | **103/122 (84.4%, CI 77–90%)** | 51/122 (41.8%, CI 33–51%) |
  | Completed | 112 | 121 | 122 |
  | Latency p50 / p95 | 4.6s / 13.1s | 8.2s / 23.8s | 3.6s / 13.4s |
  | Input tokens, median / mean | 20,624 / 32,894 | 12,622 / 17,135 | 36 / 42 |
  | Output tokens, mean | 505 | 542 | 194 |
  | Total input tokens | 4,013,084 | 2,090,459 (−48%) | 5,131 |
  | Input tokens per correct answer | 45,091 | 20,296 (−55%) | — |
  | Searches per answer, mean / max | 2.25 / 10 | 1.68 / 6 | — |
  | Rejected drafts (validator retries, from the logs) | 78 | 29 | — |

- **gpt-5.4 over mini:** +18 questions gained and 4 lost, net +14 (+11.4 points). The gains are mostly contradicting conclusions, wrong-period answers, arithmetic slips, and lookups mini lost to limits.
- **Why gpt-5.4 used half the tokens:** fewer rejected drafts and fewer searches. Mini had 16 answers over 60k input tokens, totalling 1,686,877, which is 42% of its run. gpt-5.4 had 2 (129,558). Every retry resends the whole conversation, so the retry count drives the token count.
- **Cost of the switch:** p50 latency 1.8× and p95 1.8×. Dollars weren't computed because per-token prices aren't in the repo.
- **System vs bare model, both gpt-5.4:** 103 vs 51, **+52 questions (+42.6 points)**. The bare model gained 10 questions mini's system missed, mostly yes/no questions and DPO answers from memory, and lost 48.
- **Caveats:** one run each; Claude-graded and not adjudicated. The ±2-question noise seen earlier is far below the gaps here.

### 25. Two confirmed FinanceBench gold errors now counted as correct *(re-scoring, no new runs)*

- **Pfizer `00283` (remaining Upjohn separation cost):** FinanceBench's own evidence (10-Q p.40) reads "approximately $700 million … of which approximately 90% has been incurred". So about $70M remains. The gold's 77.78 = 700 / 9 treats $700M as the 90% already spent, which is a misreading. Only gpt-5.4's `064815` answer gave the remaining ~$70M; every other run gave the $700M total and stays wrong.
- **Pfizer `02419` (spin-off):** confirmed earlier (entry 16). The 10-Q says the Upjohn spin-off completed in November 2020, so "no" is right. Credited in every run that answered no, including the closed-book baseline.
- **Scoring:** the `adjudicated` column overrides `correct` (the official key) only for these confirmed errors, and is the headline. `evals.compare_runs` prints both.
- **Full 150 questions, gold errors fixed:**
  - gpt-5.4 + system: **124/150 (82.7%, CI 76–88%)**
  - gpt-5.4-mini + system: 109/150 (72.7%)
  - Bare gpt-5.4: 62/150 (41.3%)
  - Official key: 122, 108 and 61.

### 26. Review of six gpt-5.4 misses: one regraded, two validator gaps found *(no new runs)*

- **Regraded right:** Boeing `00678` in `-230747`. It states the gold's 4.8% → 5.3% and calls FY2022 "a modest improvement". The caveat that gross margin is of limited use is the branch the question offers. gpt-5.4 on the 122 is now **104/122 (85.2%)**, and on all 150 **125/150 (83.3%, CI 77–88%)**.
- **Kept wrong:**
  - Mini's Boeing answer: no figures, and it says the improvement "is not the same as a clear gross-margin profile".
  - Verizon `02024`: gave $862M (health care) from a quoted row that also holds the $1,097M pension figure.
  - Verizon `00216`: right 0.54x, but never says whether liquidity is healthy, and its funding-sources point leans "healthy" against the gold's "no".
  - JPMorgan `02119`: lists both $82.31 book and $66.56 tangible book per share without choosing.
- **Validator gap 1, unchecked plain figures:**
  - Amazon DPO "95.36 days": its own calculation, `365 * ((25309 + 34616) / 2) / (111934 + (16047 - 11461))`, evaluates to 93.858, the gold 93.86.
  - Walmart DPO "43.77 days": its calculation gives 42.694, the gold 42.69.
  - The validator works out every result, but only checks figures that look like money, percents, "x" ratios or table numbers. "95.36 days" matches none of them, so a wrong figure next to a correct calculation passes.
- **Validator gap 2, loose percent check:**
  - Corning "10.6%": its calculation gives 10.285 (gold 10.3%).
  - 10.6% passed as a *difference of two percents in the answer*, 15.0% − 4.5% = 10.5, within rounding (`is_sum_or_difference` over `percents`).
- **Fix to try:** when an answer lists calculations, any figure in the answer near a calculation's result (same order of magnitude) must equal it at the stated precision. The rejection should name the true result, as the ratio check already does. All three cases above would have been caught.

### 27. Validator: a figure must match the calculation it came from *(built; offline replay passed; no paid run yet)*

- **Problem:** the model writes `calculations` and the answer in one pass, so it never sees the result code works out. In three gpt-5.4 FinanceBench misses (entry 26) the calculation was right and the written figure was not: Amazon days payable 95.36 for 93.858, Walmart 43.77 for 42.694, and Corning 10.6% for 10.285. The figure passed because other checks never compare a written figure with its own calculation.
- **By doing:** `validator.misstated_results`. A figure within 5% of a calculation's result that doesn't round to it, and that no other step or cited quote states, is rejected. The rejection gives the true value ("… gives 93.8578, but the answer says 95.36"). 10 new tests, 289 total.
- **Free replay over all stored answers** (2,936 answered, 143 with calculations):
  - **First version:** 14 flagged, 8 of them false alarms with three causes, each now fixed and covered by a test:
    - the "22" of "FY22";
    - another step written as a percent (1.7% for 131 / 7,500);
    - a quoted figure restated in billions ($5.253 billion for 5,253).
  - **Final:** **5 flagged, all real mis-copies, all already graded wrong. 0 correct answers flagged.**
- **The 5:** gpt-5.4 Amazon, Walmart and Corning; mini Walmart (42.89 for 42.694) and mini Corning days payable (76.17 for 76.03). In 4 of the 5 the calculation's own result is the gold answer, so a retry that states it would be right. Mini's Corning inputs give 76.03 against the gold 63.86, so that one stays wrong.
- **Known gap:** mini's Nike answer gave 56.2% (FY2018's own ratio) as the 3-year average (55.64). It's no longer flagged, because 56.2 equals another step. That's the price of not flagging per-year figures.
- **Not yet measured:** whether retries actually fix these, and whether the dev set regresses. Next: one dev run (56 × 3), then FinanceBench, which counts as tuned on now (the fix came from its misses).

### 28. Calculations name their figure; a third gold error; "Answering what was asked" rules *(built; replay passed; targeted rerun in progress)*

- **Findings that changed the plan (six gpt-5.4 misses re-read):**
  - Corning DPO: its working evaluates to **63.86, exactly the gold**, but it wrote 44.43.
  - Activision: its working gives 1.91 (gold 1.9), but it wrote 1.8, the FY2019 ratio.
  - Adobe: its bullets give 1.43x → 1.56x, the gold, then the first sentence says "not improving".
  - That leaves only AES (year-end vs average inventory), 3M (quick-ratio definition; FinanceBench's own Verizon gold uses the model's definition) and CVS (a judgment call) as real definition or judgment disagreements. None are tuned for.
- **Third confirmed gold error, PepsiCo `01328`:** the income statement (p.62) has no restructuring line. The $411M is only in Note 3 (p.77), so the question's "state 0" branch applies. Answers of 0 are adjudicated right in `-225043`, `-230747` and `-230730` (closed-book too). Per the user's note, the sentence "Don't use a fallback like 0 for a figure you found and quoted" was deleted from the new branches rule, because it would have pushed toward the wrong $411M.
- **Instructions** (user's change, verified: one section added before Style, the FinanceBench prompt asserts pass): "Answering what was asked" covers the verdict or single figure first, choosing one candidate, synonyms in passages, every row a term covers, one branch only, and that a liquidity verdict isn't advice. The `calculations` line now asks for `expression = figure as the answer states it`.
- **Validator, `claim_problems`:** a claimed figure must appear in the answer, and the answer's figure, at its written precision, must round to the evaluated result. The answer's precision decides, so "= 0.3971x" with an answer of 39.7% passes. It catches Corning DPO (unstated claim 63.86, or "gives 63.8634, but the answer says 44.43") and Activision, which the 5% check (entry 27) misses. 299 tests.
- **Replay** (2,936 answers, 143 with calculations, 50 calculations already written with "="):
  - First version: 18 flagged. Too strict on the claim's own extra decimals (0.3971x vs 0.39728), and blind to ratio↔percent and amounts in words. Redesigned so the answer's figure decides.
  - **Final: 10 flagged, 9 on answers already graded wrong** (6 wrong figures, including mini's Nike 56.2% that entry 27 missed, plus 3 unstated claims). **1 on an answer graded right:** mini AMD `00917` computes margins in `calculations` but never states them, so it would be sent back once to state them or drop them. A retry, not a failure.
- **Measurement order:** the validator and the prompt change sit in one working tree, so any run measures both together. A regression won't show which one caused it.
- **Targeted rerun** (`financebench-preview-20261110-003557`, gpt-5.4, 84-document store, only gpt-5.4's 24 current misses, via the new `--ids`): **15/24 now right.** Tuned on, and it can't show regressions on the 126 that were right.
  - **Arithmetic, all 5 fixed:** Amazon, Walmart and Corning DPO, Corning margin, Activision. The new checks fired 9 times with the true value (Amazon 94.15 → 93.86, Corning 63.91 → 63.86, Walmart 44.75 → 42.69, Corning margin 12.3 → 10.3), and every retry corrected.
  - **Prompt rules, matching their own examples:** Ulta (wage deleverage → "Increase"), Verizon retirees (both rows), Verizon liquidity ("No", 0.54x), JPMorgan segment, Adobe FCF ("Yes", 1.43x → 1.56x), CVS ("Yes").
  - **Probably run-to-run variation, no targeted change:** Amcor EBITDA found, Boeing BCA/BDS/BGS, Pfizer regions.
  - **Still wrong (9):**
    - Committed to the wrong side: 3M quick ratio and Adobe operating margin now open "Yes"; JPMorgan picks $82.31 book over $66.56 tangible book; AES takes the "not meaningful" branch.
    - 3M capital intensity, Best Buy (ambiguous), Pfizer acquisitions, MGM.
    - **Lockheed: a validator gap.** A CAGR needs a square root, and the checker forbids powers, so every retry failed.
  - **Cost on the same 24, before → after:** completed 22 → 23; evidence cited 13 → 15; p50 9.8s → 11.9s; median input tokens 15,929 → 29,800 (+87%); output 743 → 1,168. These are the hardest questions and each fix costs a retry, so it isn't representative of a full run.
- **Not a valid full-set score:** 126 + 15 = 141/150 assumes the 126 stay right under the new prompt and validator. That needs a full rerun, and dev 56 × 3.

### 29. gpt-5.4 judge, and the full 150 rerun after entries 27–28 *(measured once; tuned on FinanceBench)*

- **Judge** (`evals/financebench_judge.py`, gpt-5.4): grades against the gold and its justification, and grades again against a corrected gold for the 3 confirmed errors.
  - **Before calibration:** 85–88% agreement with Claude's existing grades on 422 answers, almost always stricter: ratio vs percent, units, demanding detail the question didn't ask for.
  - **After one calibration pass** (compare at the gold's precision, convert units first, grade only what's asked, the verdict decides yes/no questions): **384/422 (91.0%)**. Stopped there to avoid fitting the judge to one grader.
  - The judge is stricter than Claude's grades: the old gpt-5.4 runs score 114/150 under the judge vs 126/150 under Claude.
- **Changes tested together:**
  - claim and near-miss checks (27–28);
  - roots and powers;
  - thousands units;
  - "Answering what was asked" plus the derived-metric rule;
  - the change-question fix below.
- **Dev regression run** (`dev-20261110-012744`, mini, before the change-question fix): **52/56** questions on all 3 runs (gate ≥54) against 55/56 in `dev-20261109-053549`; 164/168 runs; 1 limit failure; median tokens +14%.
  - Two compare misses gave only the change: "the one figure asked for" overrode the older rule to give each period's figure.
  - Fixed with one sentence in that bullet. The dev rerun was cut short by exhausted OpenAI credits (`dev-20261110-013913`, incomplete, don't quote) and hasn't been repeated.
- **FinanceBench full rerun** (`financebench-preview-20261110-021452`, gpt-5.4, 84-document store, current prompt). Judge on both sides:
  - **Score: 114/150 (76.0%) → 118/150 (78.7%, CI 71–84%)**; official key 111 → 116; 150/150 completed (was 148).
  - **Gained 13:** the arithmetic fixes (Activision, Amazon/Corning/Walmart DPO, Lockheed CAGR, Corning tax), verdicts (Verizon ×2, JPMorgan segment, Amcor quick ratio), and 3 retrieval swings.
  - **Lost 9:** mostly run-to-run variation (JPMorgan lowest segment, Netflix D&A, Coca-Cola ROA, Pfizer remaining cost, Foot Locker votes), 1 verdict contradicting its own figures (Walmart "down" for a rise), 2 judge calls (Ulta 36.46% vs 36%, Amcor detail not asked).
  - **Cost:** mean input tokens 16,383 → 20,225 (+23%); latency p50 7.5s → 5.9s (no concurrent run this time); evidence cited 114 → 108.
- **Verdict:** the calculation fixes work. The net +4 is inside run-to-run variation (13 gained and 9 lost in one run), so it needs 3 runs per question to confirm. The incomplete run `financebench-preview-20261110-012800` (credits ran out at question 101) shouldn't be quoted.
- **Next:** a check that a stated direction ("up"/"down", "improved") agrees with the answer's own two-period figures; a dev rerun to clear the gate; a fresh held-out set for an untuned number.

### 30. Four-agent review: why FinanceBench is at ~79% and what 91% would take *(analysis, no code change)*

- **By doing:** four read-only agents (error analysis, retrieval, agent and validator, evaluation method) worked from the stored run files, logs and code. No OpenAI calls were made. Their scripts are in the session scratchpad `team/`.
- **Not comparable to the 91%.** The 10-K held-out figure differs in five ways:
  - model: mini vs gpt-5.4;
  - scorer: figure-presence, no verdict check, vs a strict judge;
  - trials: 3 (94–96% per run) vs 1;
  - questions: own set with refusals vs a third party's, with judgment questions and 38 questions on 10-Q, 8-K and earnings documents;
  - store: 25 10-Ks vs 84 PDFs.
  The presence scorer applied to FinanceBench is more generous: 48/50 vs the judge's 44/50 on metrics-generated questions, crediting wrong verdicts.
- **The 32 misses in `-021452`, by cause:**
  - judge errors 5–7 (padded-zero golds, "verdict decides" broken, 36.46 vs 36);
  - gold or definition disputes 9–13;
  - verdict contradicting the answer's own figures 4–5;
  - wrong candidate 3–5;
  - wrong document or period 4–5;
  - partial or hedge 2–3.
  About 14 are clear system errors.
- **Noise:** 22/150 questions flipped between the two full runs. The average level is about 116, so +4 net is not significant (McNemar p=0.52). Detecting +4 points needs about 3 trials a side.
- **Retrieval:** the evidence page was retrieved in 23 of the 32 misses, and 18 correct answers lacked it. About 5 misses are retrieval-fixable:
  - document fan-out for the wrong-document cases (gold-document filter puts the evidence at rank 0–7);
  - harness keyword parity with production (strip years under a document filter, stem): keyword evidence@8 rises from 107 to 112–118, fixing Corning `02981` and Pfizer `02416`.
  Unit lines split from tables (75 stub chunks) caused 0 misses.
- **Validator and prompt** (57 rejections on 41 questions):
  - **Real catches:** 14 wrong first drafts, all ending correct.
  - **False alarms:** 35% of rejections: chained steps rejected as unquoted inputs, `/1000` not a free constant, question numbers and 1.0x benchmarks flagged, and a scale-window bug in `claim_problems`.
  - **Tokens:** retries account for 96% of the +23%; unrejected answers cost +1.4%.
  - **Prompt conflicts:** "one figure / one candidate" vs "every row / each period" (Verizon `02024` regressed); "up or down first" when a number is asked (Walmart `04784`); "fix only that citation" vs messages that ask for a search (J&J `00651` flipped); raw float precision in `= figure`.
  - **Direction check prototype:** over 3,708 stored answers it flags 12, none graded correct; in `-021452` it flags exactly 00438, 00591, 00678 and 04784.
- **Realistic target:** about 125–132/150 (83–88%) under a fixed judge, applied to both sides. 91% (137) is a best-case, tuned single run. A defensible 91% needs a fresh held-out set: FinanceBench uses 168 of the 12,013 pages.
- **Plan, in order:**
  1. fix the judge and re-grade all runs;
  2. direction check;
  3. remove validator false alarms;
  4. prompt precedence;
  5. retrieval fan-out and keyword parity;
  6. dev gate, then FinanceBench × 3 with McNemar;
  7. fresh held-out set.

### 31. Judge fixes, a direction check, and fewer validator false alarms *(steps 1–3 of entry 30)*

- **Judge** (`evals/financebench_judge.py`). Accomplished a judge closer to hand grading: agreement with Claude's grades went from 384/422 (91.0%) to **391/422 (92.7%)**, measured by re-grading all six hand-graded runs. Did it by:
  - unpadding golds in code ("$0.40" → "$0.4"; 18 golds change, 3 of them meaningfully);
  - telling the judge when a question asks only for a yes/no verdict (31 questions; "any …?" questions excluded because their golds name the items);
  - showing the code-computed working, but only for calculations whose result the answer states rounded. A first version showed all of it, and the judge credited mis-copied figures like "95.36 days" against a gold of 93.86 because the working gave 93.86. That version was discarded;
  - re-asking when the reason is garbled (leaked tool tokens), up to 3 times.
- **Re-graded scores** (`_judge.csv`, `adjudicated` column, 1 trial each):
  - before entries 27–28 (`-064815`/`-065025`/`-230747`): 114 → **120/150 (80.0%)**, CI 73–86%;
  - after (`-021452`): 118 → **124/150 (82.7%)**, CI 76–88%;
  - net still +4 (12 gained, 8 lost), McNemar p=0.50, not significant. Tuned on.
  - Old judge CSVs are kept in the session scratchpad as `judge_v1/`.
- **Self-consistency:** the judge run twice on `-021452` agrees on **149/150** (124 vs 123; Best Buy `00460` flips).
- **Known judge errors left in:** Netflix `03282` ("$5,466,312 thousand" converted to "$5,466,312 million", wrong both times) and Walmart `04784` (credited despite "Down 0.2 points" over a rise). They cancel on `-021452`.
- **Direction check** (`app/grounding/direction.py`, called from `validate` with the question). The prototype was ported, with one fix: "didn't decline" now reads as negated.
  - Over 3,708 stored answers it flags 12: 8 graded incorrect, 3 ungraded (incomplete `-012800`), and `04784`, which only the new judge calls correct (see above).
  - Nothing that Claude graded correct is flagged.
- **Validator false alarms** (`app/grounding/validator.py`). Accomplished 17 of 57 rejected drafts in `-021452` passing without a retry, measured by replaying the logged rejections offline (16 by script, plus Netflix checked by hand against its stored chunk). Did it by:
  - accepting a calculation input that equals an earlier step at its written precision (28 of 39 "uses X" problems go);
  - adding 1,000 and 1,000,000 to the free constants;
  - letting a claimed step that another calculation uses go unstated in the answer, though it is still checked against its result;
  - capping a scaled claim's window at 5% (an "= 0.3%" claim had matched 34.8%);
  - letting the question's own numbers and a 1.0x benchmark go unsourced;
  - giving table-style figures the "in thousands" scale ("$5,466 million" for a quoted 5,466,312 thousand).
- **Replay limits and token estimate:**
  - The log keeps only 500 answer characters and no quotes, so problems it can't recheck were counted as staying.
  - Estimated input-token saving is about 4% (117k of 3.03M), against the ~10% target.
  - The remaining rejections are mostly real catches: 24.20 vs 24.26, 52.63 vs 52.60, 5.07 vs 5.05, 3.45 vs 3.456.
- **Not yet measured end to end:** no paid agent run uses the new validator yet; the dev gate is still pending. 349 tests pass.

### 32. Three gold corrections, prompt precedence, and harness retrieval parity *(steps 4–5 of entry 30)*

- **Gold corrections:** three golds that the filing text contradicts were added to `GOLD_CORRECTIONS`, each with its quote in a code comment:
  - Boeing `00585`: the table says (0.6)% and 14.8%, and the gold flips both signs;
  - J&J `00651`: the "Adjusted EPS (Diluted)" guidance, the question's term, is +4.0% against 3.6%. The gold used the separate operational line;
  - JPM `00299`: the filing names four business segments, and Corporate is a separate segment.
  The other 23 misses were checked against FinanceBench's evidence: 13 are real system misses, 8 are definition disputes (left alone), and 2 are judge errors (Netflix `03282`, Amcor `01079`).
- **Re-graded, corrected key** (`_judge.csv`, `adjudicated`):
  - before entries 27–28: **122/150 (81.3%)**;
  - `-021452`: **126/150 (84.0%)**, official key 122.
  - The net is +4 again. These are the old answers: none of entries 31–32's code has run end to end.
- **Direction-check spot check** (`financebench-preview-20261110-032829`, 4 questions, 1 trial):
  - all 4 now right (0/4 in `-021452`); the check fired on 00438 and 00678 and each flipped in one retry;
  - 00591 and 04784 were right for other reasons;
  - +22% input tokens on these 4.
  A spot check, not a score.
- **Prompt** (`instructions.md`): four conflicting rules rewritten:
  - a verdict only when one is asked, and a direction word only when it agrees with the figure's sign;
  - an explicit order: each row or period, then the change, then the direction, then the verdict;
  - "each row" comes before "choose one candidate";
  - "fix each problem the rejection names" replaces "fix only that citation";
  - claimed results are rounded, never raw floats.
  Not yet measured: needs the dev gate.
- **Harness retrieval parity** (`evals/financebench.py`): keyword search stems with Snowball English, as Postgres's `english` config does, and drops years under a `document` filter, as production does under `fiscal_years`. Measured by replaying the logged searches of the last full runs:
  - keyword-only evidence@8: 107 → **112**/150 (`-021452`) and 110 → 114 (earlier runs);
  - hybrid, what the agent sees: 123 → **125** and 130 → 130;
  - Corning `02981` gains evidence on both query sets;
  - four questions lose it on one set each.
  New dev dependency `snowballstemmer` 3.1.1:
  - the Porter2 algorithm, which isn't 30 lines;
  - used on every harness keyword search;
  - pure Python, no transitive dependencies.
- **Fan-out prompt** (harness only): search each of a company's documents whose type and period could hold the answer, and search with no `document` when no company is named (Pfizer `00283`, Foot Locker `00822`). Unmeasured until a run.
- **Replay support:** each run record now logs every search's returned chunk ids, and query embeddings are cached in `evals/runs/embeddings.pkl`, shared with `bench_retrieval`.
- 353 tests pass.

### 33. First full run on entries 31–32 *(measurement, no code change)*

- **Run:** `financebench-preview-20261110-034853`, gpt-5.4, 1 trial; the dev gate was skipped at the user's request.
- **Score:** **123/150 (82.0%)** adjudicated, 122 official, against 126 for the old answers (`-021452`) under the same judge. The −3 is noise: 7 gained, 10 lost, McNemar p=0.63.
- **What worked:**
  - direction check: Adobe `00438`, Boeing `00678`;
  - fan-out: Pfizer `00283` found the 10-Q;
  - "each row": Verizon `02024` gave both amounts.
- **What broke:**
  - refusals went from 8 to 15;
  - the "names no company" instruction made Best Buy `00288` refuse because no company is named, and sent Ulta `00601` to Amcor's filing;
  - J&J `00651` and JPM `00299` flipped back by chance.
- **Cost:** 3.06M input tokens, 49% cached, and 95k output, about $5.70 at the reported gpt-5.4 rates (unconfirmed).
- **Next:** drop the "names no company" sentence, keep the per-company fan-out, and rerun.

### 34. Reverted the system to the `-021452` version *(user decision)*

- **Why:** `-021452` (126/150 under the corrected judge) is the best measured score; entries 31–32's system changes measured 123 (entry 33).
- **Reverted:**
  - the validator changes and the direction check;
  - the question passed to `validate`;
  - the prompt edits;
  - the harness's stemming, year stripping and fan-out prompt;
  - the `snowballstemmer` dependency.
- **Verified:**
  - the prompt hashes to `2455f05d0284`, the same as `-021452`'s run metadata;
  - 330 tests pass (316 at session start + 14 judge tests).
- **Kept:** measurement changes, which don't affect answers:
  - the judge fixes and the 6 gold corrections;
  - per-search chunk-id logging, `cached_input_tokens` in run records, and the query-embedding cache.
- **Saved:** today's reverted code is in the session scratchpad (`today_work/`), so it can be restored.
- **Line endings:** `git stash` had converted `instructions.md` to CRLF, which changed its hash (`268c796d4802`) but not the text the model reads; it's back to LF.

### 35. Dev regression on the reverted system *(measurement, no code change)*

- **Run:** `dev-20261110-054238`, gpt-5.4-mini, 56 × 3, code `378ffa2` + uncommitted, prompt `2455f05d0284` (the entry 34 revert).
- **Result:**
  - 167/168 runs correct, 55/56 questions right on all 3 runs (CI 91–100%); the one miss was `cmp-amzn-sales` in 1 run.
  - 0/168 answers with an uncited figure, 0 failures, 1/141 confidently wrong.
  - p50 3.1s, p95 6.6s; 12,008 mean input tokens.
- **Same 26 questions as the first dev run** (filtered, scored with `--summarize`), compared with `dev-20261106-225724` (`b8a0ede`):
  - uncited 9/76 → 0/78;
  - p95 10.8s → 7.4s (−31.5%);
  - questions right on all 3 runs 23/26 → 25/26;
  - mean input tokens 12,310 → 11,902, only −3%. Later changes gave back most of the −13% that `4b9653c` had.
- **Failed attempts first:** `dev-20261110-053435` failed 168/168 upstream on an invalidated OpenAI key (401). It is not a result. The earlier `-013913` (52 upstream failures) and `-034009` (111/168) also didn't complete.
- **Caveat:** dev is tuned on. It's one run, and the 26-question comparison spans every change since `b8a0ede`, not one change.

## Draft resume bullets

- Built a retrieval-augmented assistant over 25 SEC 10-K filings that answers analyst questions with verified citations, scoring **89–91% across two independent held-out evaluations (49/54 and 40/45 questions)** and refusing **100%** of out-of-scope and investment-advice questions, at a **2.5s median latency**.
- Raised dev-set answer accuracy from **90% to 96–100%** and cut uncited figures from **12% to 3%** by adding a citation validator, per-year retrieval balancing and phrase-first keyword ranking, while cutting **p95 latency 32%** and **tokens per answer 13%**.
- Designed a 110-question evaluation with dev and held-out splits and script-checked answer keys, froze the version before testing, and ran the held-out split once.
- Diagnosed from run logs why the agent wrongly reported facts as missing: year-filtered searches skipped the earlier filing where the event was first reported, and those failed runs cost **5–9× the median tokens**.
- Raised dev accuracy from **93% to 96–100%** over two runs in a row and cut run failures from **1–2 per run to 0**, by coordinating parallel agents on 7 targeted fixes and gating each retrieval change on a replay of every logged search. Example: retuning rank fusion found **7 more answer passages with 0 lost**. *(Dev numbers. Pair with a new held-out result before quoting accuracy.)*
