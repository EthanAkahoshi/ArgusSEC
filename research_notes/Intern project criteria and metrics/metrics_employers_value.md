# Metrics Employers and Technical Reviewers Value in AI, RAG and Software Projects (as of Nov 2026)

Scope notes for the report writer:

- The project is a student RAG agent over 25 SEC 10-K filings, with a 50-question gold set (26 dev, 24 held-out test).
- "Metric card" entries appear under Inferences because the project-specific measurement advice and proposed targets are my judgement. The sourced facts behind them are under Cited Findings.
- Older material is flagged: RAGAS, ALCE and FinanceBench (all 2023), SRE book (2016), Google coverage post (2020).
- Confidence intervals and test thresholds marked "own calculation" were computed for these notes with standard Wilson, Clopper-Pearson and exact McNemar formulas. They are not quoted from a source.
- I did not read the project's gold set, so the number of questions per category and the size of the refusal class are unknown to me.

## 1. Retrieval metrics: which are respected and when does each make sense?

### Takeaway
Recall@k is the primary retrieval metric when the LLM reads the whole top-k, with MRR as a secondary rank signal. nDCG only earns its place with graded relevance labels. For a 10-K system with comparison questions, the most useful addition is a per-question "all required sources found" rate, plus a clear rule for which of the agent's searches counts.

### Cited Findings
- Hamel Husain and Shreya Shankar's FAQ advises treating retrieval as a search problem first: "debug retrieval first using IR metrics, then tackle generation quality using properly validated LLM judges." It names Recall@k, Precision@k and MRR, and says the choice depends on the use case. nDCG is not mentioned in that section — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- FAQ definitions:
  - Recall@k: "of all relevant documents, how many did you retrieve in the top k?"
  - Precision@k: "of the k documents retrieved, how many were relevant?"
  - MRR: "how high up was the first relevant document?" — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- One vendor explainer defines recall@k as the fraction of *queries* whose relevant document appears in the top-K. That is what is usually called hit rate, and it conflicts with the per-query fraction above. It also calls recall the "silent ceiling on every downstream stage" — [ZeroEntropy](https://www.zeroentropy.dev/concepts/mrr/); contrast [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- nDCG is the natural fit when labels are graded. MRR and Precision@k suit binary data — [Weaviate](https://weaviate.io/blog/retrieval-evaluation-metrics); [ZeroEntropy evaluation concepts](https://www.zeroentropy.dev/concepts/evaluation/)
- A 2026 guide recommends NDCG@10 plus Recall@10 for RAG, and MRR for known-item search or routing. This is vendor content, so treat it as opinion — [FutureAGI](https://futureagi.com/blog/what-is-mrr-map-ndcg-2026/)
- RAGAS Context Precision@K is the rank-weighted mean of precision@k over relevant positions: Σ(Precision@k × v_k) / relevant items in the top K. It has LLM-judged variants and non-LLM variants, including `IDBasedContextPrecision`, which compares document IDs and has no rank weighting — [Ragas docs](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/)
- RAGAS context recall is the share of ground-truth claims attributable to the retrieved context. I read this from secondary summaries, not official pages — [RAGAS paper, 2023](https://arxiv.org/pdf/2309.15217); [summary](https://thecodexandthecompass.substack.com/p/making-sense-of-rag-evaluation-metrics)
- Anthropic's Contextual Retrieval post is a respected reporting template. It uses 1 minus recall@20 as a "failure rate": baseline 5.7%, then 3.7%, 2.9% and 1.9% as techniques stack. Reductions of 35%, 49% and 67% are absolute drops of 2.0, 2.8 and 3.8 points. The vendor reports no confidence intervals and used its own datasets — [Anthropic](https://www.anthropic.com/news/contextual-retrieval)
- Anthropic's agent-eval guidance warns against one-sided problem sets, because they produce one-sided optimization, such as an agent that searches for almost everything. It also says to grade what the agent produced, not the path it took — [Anthropic, 2025](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

### Inferences

**Metric card: Recall@6 (keep, primary)**
- Why valued: every reviewer understands it, and it is a ceiling on answer quality.
- Compute: per question, relevant items in the top 6 divided by all relevant items, then average over questions.
- Target: no universal standard. Anthropic's 94.3% baseline (recall@20, its own corpora) is not comparable at k=6 on 10-Ks.
- Misuse: calling hit rate "recall"; choosing k after seeing results; defining "relevant" loosely, such as the right filing when the right passage is needed.
- Here: state the unit (chunk, section or filing) and report it by category, since comparison questions have several required sources.

**Metric card: all-sources-found rate (add)**
- Meaning: the share of questions where *every* required source is in the top k.
- Why valued: a comparison question with one of two years retrieved cannot be answered correctly, yet still scores recall 0.5.
- Here: cheap to compute from existing gold labels and directly relevant to multi-year retrieval.

**Metric card: MRR@6 (keep, secondary)**
- Meaning: the mean of 1/rank of the first relevant item.
- Misuse: quoting it for multi-source questions, because it ignores everything after the first hit.
- Here: useful for spotting ranker regressions. It is not the headline metric, because the LLM reads all six.

**Metric card: nDCG@6 (optional)**
- With one relevant item and binary labels, nDCG reduces to 1/log2(rank+1), so it tracks MRR and adds little.
- Add it only if a passage is graded, for example primary evidence versus merely supporting.
- It is a recognised name, but quoting it on binary labels shows little thought.

**Metric card: Precision@6 (report lightly)**
- It is low by construction when a question has one relevant chunk: the best possible score is 1/6.
- Quoting it without that note is a common misuse.
- It matters as a proxy for context noise and token cost.
- Prefer RAGAS-style context precision, or the ID-based variant, if a rank-sensitive number is wanted.

**Agent-specific retrieval metrics (add, since every search is recorded)**
- Measure recall on the first search, on the union of all searches, and on the context actually used. The gap between first-search and union recall quantifies what the agent loop buys over plain RAG.
- Also report searches per question by category. Refusal questions show whether the agent searches pointlessly.
- These numbers are diagnostics, not pass criteria, in line with the outcome-over-path guidance.

### Gaps
- I found no authoritative numeric benchmark for recall@6 on 10-K filings.
- I found no direct Eugene Yan statement on recall versus nDCG. One summary of his 2023 talk was all I located.

## 2. Answer and grounding metrics: what do RAGAS, TruLens, DeepEval and academic work define?

### Takeaway
The closest reviewer-grade concepts for this system are the three-way outcome split from FinanceBench (correct, incorrect, refused) and the Stanford distinction between uncited and misgrounded answers. The uncited-figure rate only shows that a citation is present. It says nothing about whether the citation supports the claim, so filling in the claim-support sheet is the highest-value gap. Framework metrics that share a name do not share a definition.

### Cited Findings
- RAGAS Faithfulness = claims in the response supported by the retrieved context ÷ total claims. It is LLM-based by default, with an optional HHEM-2.1-Open classifier for verification — [Ragas docs](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)
- DeepEval Faithfulness = truthful claims ÷ total claims, but a claim is truthful if it "does not contradict" the retrieval context. The default threshold is 0.5. Scores differ by mode, and the docs warn against comparing across modes — [DeepEval docs](https://www.deepeval.com/docs/metrics-faithfulness)
- TruLens's RAG triad is context relevance, groundedness and answer relevance. Groundedness splits a response into claims and seeks evidence for each in the retrieved context — [TruLens](https://www.trulens.org/getting_started/core_concepts/rag_triad)
- Snowflake's benchmarking authors warn not to read answer relevance as a correctness check, since an incorrect answer can score as perfectly relevant — [Snowflake](https://www.snowflake.com/en/engineering-blog/benchmarking-LLM-as-a-judge-RAG-triad-metrics/)
- ALCE (2023, older) defines these terms:
  - Citation recall: the statement is fully supported by the concatenation of its cited documents.
  - Citation precision: flags citations that are irrelevant, meaning removal does not change attribution.
  - Citation F1 is their harmonic mean.
  - Its appendix reports the NLI-based metrics agreed with humans at 85.1% (recall) and 77.6% (precision). I read these figures from search extracts, not the full paper — [ALCE](https://arxiv.org/pdf/2305.14627)
- The Stanford legal RAG study used 202 queries, including 22 false-premise queries. Its typology:
  - Correct, incorrect or refusal, then grounded, ungrounded or misgrounded (cited, but the source does not support the claim or is inapplicable).
  - Hallucination = incorrect or misgrounded. Accurate = correct and grounded. Incomplete = refusal or ungrounded.
  - Reported accurate rates: Lexis+ AI 65%, Westlaw 41 to 42%, Ask Practical Law AI 19 to 20%.
  - Hallucination rates are "over 1 in 6" for Lexis+ AI and Practical Law, and about one-third for Westlaw — [Stanford paper, 2024](https://ar5iv.labs.arxiv.org/html/2405.20362)
- The study explicitly tested vendor claims of "hallucination-free" citations — [Stanford HAI](https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-queries)
- FinanceBench (2023, older) labels outcomes as correct, incorrect or failure to answer. GPT-4-Turbo on n=150:

| Configuration | Correct | Incorrect | Refused |
|---|---|---|---|
| Shared vector store | 19% | 13% | 68% |
| Single-document store | 50% | 11% | 39% |
| Oracle evidence pages | 85% | 15% | 0% |

- FinanceBench grading: one team member labelled each response, with group discussion of hard cases and spot checks. Minor unit or rounding deviations counted as correct. A right answer with reasoning contradicting the evidence counted as incorrect. The authors call hallucinations "particularly concerning as they are harder to catch" — [FinanceBench](https://ar5iv.labs.arxiv.org/html/2311.11944)
- CRAG (NeurIPS 2024) scores answers as perfect 1, acceptable 0.5, missing 0, incorrect −1, and averages them as "truthfulness." "I don't know" counts as missing, so a wrong answer is penalised more than a refusal — [CRAG](https://arxiv.org/html/2406.04744v2)
- A summary reports the KDD Cup 2024 winner at 36.2% truthfulness versus a 9.1% Llama 3 baseline. I did not verify this in the original — [Luna Dong paper list](https://papers.lunadong.com/paper/4383)

### Inferences

**Metric card: answer correctness (keep, headline)**
- Why valued: objective and hand-verified. It matches Anthropic's preference for code graders.
- Target: FinanceBench's oracle result of 85% shows that even with perfect context, 15% wrong was reported for GPT-4-Turbo in 2023. It is context, not a target, because the systems and question sets differ.
- Misuse: comparing against FinanceBench as if the question sets were equal; a term-matching grader passing a wrong answer that happens to contain the term, or failing a correct unit variant such as "$1.2B" and "$1,200 million."
- Here: publish the tolerance rule and give a sampled false-pass or false-fail audit of the expected-terms grader.

**Metric card: three-way outcome table (add, strongest single artefact)**
- Compute: correct, wrong and refused rates, by category and system.
- This replaces a single accuracy number. Reviewers can see that "accuracy" is not being bought through refusal, or vice versa.

**Metric card: claim support and misgrounded rate (fill in the sheet)**
- Compute, per factual claim:
  - supported by its cited passage;
  - cited but unsupported (misgrounded);
  - uncited.
- Report supported ÷ all claims, and misgrounded ÷ cited claims.
- This fills a real hole: uncited-figure rate could be 0% while citations are wrong.
- Keep the Stanford-style question-level view too: the share of answers with zero unsupported claims, because one wrong figure can ruin a filing summary.
- Misuse: averaging over claims so easy narrative answers mask figure errors. Claims within an answer are not independent, so resample by question, not by claim, when computing a CI.

**Metric card: citation precision and citation recall (define before quoting)**
- "Citation recall" in ALCE means statement support. It does not mean "cited every source that was needed." State the definition each time.
- Here: citation precision = citations that support their claim ÷ all citations. Citation recall (ALCE sense) = claims fully supported by their citations ÷ all claims. Right-source rate is a coarser filing-level version; report both levels.

**Metric card: refusal precision, refusal recall, wrong-refusal rate, abstention**
- Confusion cells: should-refuse (unanswerable) versus answerable, and system refused versus answered.
- Refusal recall = correct refusals ÷ should-refuse questions.
- Refusal precision = correct refusals ÷ all refusals.
- Wrong-refusal rate = refusals on answerable questions ÷ answerable questions.
- Why valued: FinanceBench's table shows retrieval weakness can surface as refusals rather than errors, and a system can look safe by refusing everything.
- Misuse: quoting refusal recall alone (a system refusing everything scores 100%), or using a very small refusal class without showing n. See Section 3 for how little a handful of cases proves.
- Add answered-question accuracy alongside coverage (the share answered) so both are visible.

**Metric card: confidently wrong rate (add, planned)**
- Define it up front. A workable definition is: a definite answer, not hedged or refused, that is graded wrong. Use two denominators: all questions and answered questions.
- If the system emits no confidence value, "confidently" is shorthand for "asserted without refusal." Say that.
- Report a CRAG-style score (+1 correct, 0 refused, −1 wrong) as a secondary summary, since it is a published way to penalise wrong answers over refusals. Do not make it the headline, because composites obscure what changed.
- For finance, also report wrong-figure-with-citation as the worst case, because a citation adds false reassurance. That is why Stanford treats misgrounding as a hallucination.

**Framework scores (optional)**
- RAGAS faithfulness and DeepEval faithfulness are not interchangeable. A claim absent from the context can pass DeepEval's no-contradiction test while failing RAGAS's supported test. That is my reading of the two definitions and should be confirmed by running them on the same examples.
- Name the tool, version, judge model and threshold if quoting one.

### Gaps
- I could not read official Ragas pages for context recall.
- The RAGAS paper's human-agreement values of 0.95, 0.78 and 0.70 are secondhand, so I did not treat them as established.
- I did not read the Stanford paper's confidence-interval values, which appear only in its figures.

## 3. Reporting uncertainty honestly: confidence intervals, repeated runs, flakiness, sample size

### Takeaway
At n=24, a score of 22/24 has an interval of about 74% to 98%, and a difference needs at least six one-way flips to reach p<0.05. Report fractions with Wilson intervals, run 3 to 5 repeats to measure flakiness, and do not treat repeats as extra questions. Item count, not run count, limits the claim.

### Cited Findings
- Anthropic says 20 to 50 tasks drawn from real failures is a fine start, because early changes tend to have large effects. Larger suites are needed later to detect smaller effects. It recommends multiple trials per task and defines pass@k (at least one success in k tries) and pass^k (all k succeed); a 75% per-trial rate over three trials gives about 42% for pass^3 — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- In a 2026 preprint, identical prompts at temperature 0.0 gave distinct outputs in about 24% of runs for gpt-4o-mini and about 9% for llama3.1-8b. The authors say a single run "can obscure variability and worst-case performance," and they call their findings "descriptive rather than prescriptive" — [arXiv 2601.19934](https://arxiv.org/html/2601.19934)
- A security-log eval found that most queries were stable, but about 5% oscillated between F1=0 and F1=1 across five runs. I read this as a search extract only — [arXiv 2605.22027](https://arxiv.org/pdf/2605.22027)
- An agentic-testing paper reports that reached verdicts were stable, and variance appeared as runs that ended in ERROR. This argues for separating pipeline errors from verdict flips. Search extract only — [arXiv 2609.04913](https://arxiv.org/pdf/2609.04913)
- A 2026 preprint proposes a measured noise floor, with 3 to 8 runs per arm for an illustrative 0.02 difference under live evaluation. Search extract only; a preprint — [preprints.org](https://www.preprints.org/manuscript/202610.0961/v1)
- A paired minimum detectable effect is (z₁₋α/₂ + z₁₋β)·σ_D/√N. A required-N formula uses within-pair correlation. The paper's smallest calibration is n=500, so it gives no evidence at small n. It is an arXiv preprint — [arXiv 2605.30315](https://arxiv.org/html/2605.30315)
- BCa bootstrap is reported to achieve near-nominal coverage at small n, with percentile bootstrap undercovering on skewed data. Search extract only, from a single framework paper — [Spark-LLM-Eval](https://arxiv.org/pdf/2603.28769)
- FinanceBench was challenged as too small for fine rankings at n=150. This is commentary from a blog, not a formal critique — [beancount.io](https://beancount.io/bean-labs/research-logs/2026/05/12/financebench-open-book-financial-qa-benchmark)
- The Stanford study showed 95% CIs at n=202 per tool — [Stanford paper](https://ar5iv.labs.arxiv.org/html/2405.20362)

### Inferences

**95% intervals for this eval (own calculation; Wilson, with Clopper-Pearson in brackets)**

| Result | Wilson 95% CI | Clopper-Pearson | Half-width |
|---|---|---|---|
| 24/24 | 86 to 100% | 86 to 100% | ±7 |
| 23/24 | 80 to 99% | 79 to 100% | ±10 |
| 22/24 | 74 to 98% | 73 to 99% | ±12 |
| 20/24 | 64 to 93% | 63 to 95% | ±15 |
| 18/24 | 55 to 88% | 53 to 90% | ±17 |
| 12/24 | 31 to 69% | 29 to 71% | ±19 |
| 45/50 | 79 to 96% | 78 to 97% | ±9 |
| 40/50 | 67 to 89% | 66 to 90% | ±11 |
| 90/100 | 83 to 95% | 82 to 95% | ±6 |
| 180/200 | 85 to 93% | 85 to 94% | ±4 |

**What each n can support (own calculation; rough at small n, using the paired formula above with an assumed 20% of questions disagreeing between systems)**

| n | Roughly detectable paired difference (80% power) | Honest claim |
|---|---|---|
| 6 (one category) | Not meaningful: 6/6 has a lower bound near 54% | Descriptive only; show counts |
| 24 | About 25 points | A big effect is real; a ballpark of quality |
| 50 | About 18 points | Ballpark ±10; but pooling dev and test contaminates it |
| 100 | About 12 points | Moderate improvements |
| 200 | About 9 points | Roughly FinanceBench and Stanford scale; still not 2-point claims |

- One question at n=24 is 4.2 points. Any "improved by 3%" claim is meaningless.
- Zero failures is not zero rate. 0/24 gives a one-sided 95% upper bound of about 12%, and 0/50 about 6% (own calculation). A "0% uncited-figure rate" should read "0 of N figures in 24 answers."
- A refusal class with 6 cases that are all correct still only supports a lower bound near 54% (54% Clopper-Pearson, 61% Wilson). With 10 cases it is 69% to 72%; with 12, 74% to 76%.
- Wilson is the sensible default for pass rates, because it behaves near 0 and 1, where normal-approximation intervals fail. Use a paired bootstrap, resampling questions, for MRR and other non-binary metrics.

**Metric card: repeated-run stability (add)**
- Run the full test set 3 to 5 times. This is a judgement call from the sources above, not a standard.
- Report:
  - mean correctness across runs;
  - flakiness rate: questions whose pass or fail outcome flips across runs;
  - pass^k: questions correct in *all* k runs;
  - pipeline error rate, separated from wrong answers.
- Check repeated consistency for refusals specifically, since a refusal that fires 2 of 3 times is a real defect.
- Misuse: treating 24 × 5 runs as n=120. Repeats measure run noise; questions measure generalisation. Average per question first, then compute the interval, or use a bootstrap on questions.
- A 5-run cost estimate should be stated, because token use multiplies directly.

**Metric card: held-out discipline**
- Report dev and test separately. If test results have shaped any change, the set is no longer held out and the report must say so.
- Hamel's guidance to run a judge's test set once at the end is the same logic.

### Gaps
- There is no consensus standard for run count. The cited range comes from preprints.
- I found no study validating BCa on eval sets as small as 24. Wilson is the safer choice for binary outcomes.
- Coverage of paired tests at n<100 in LLM evals is not established by the sources I read.

## 4. LLM-judge versus human-graded metrics, and validating a judge

### Takeaway
Reviewers trust this order: deterministic checks, then human grading, then a validated LLM judge. An unvalidated LLM score carries little weight. Public benchmarks put judges in the moderate-agreement range (kappa about 0.42 to 0.67), so a small project should hand-grade the 50 questions and treat any judge as an experiment reported with its own error rates.

### Cited Findings
- Anthropic's trade-offs: code graders are fast, cheap, objective and reproducible, but brittle to valid variations. Model graders are flexible but non-deterministic and need human calibration. Humans are "gold standard quality" but expensive, and are mainly used to calibrate model graders. It also suggests giving judges an "Unknown" option and isolating each dimension in its own judge — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents); [Anthropic developer docs](https://docs.anthropic.com/en/docs/test-and-evaluate/develop-tests)
- Hamel and Shreya on generic metrics: "Generic evaluations waste time and create false confidence when you use them as quality measures." They can be exploration signals for finding traces to review — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Their validation guidance:
  - Prefer binary labels and measure TPR and TNR on held-out data.
  - Label 100 to 200 examples per failure mode.
  - Split labels about 10 to 20% train, 40 to 45% dev, 40 to 45% test, with 30 to 50 Pass and 30 to 50 Fail examples in dev and test.
  - Never put dev or test examples in the prompt — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/); [validate-evaluator skill](https://github.com/hamelsmu/evals-skills/blob/main/skills/validate-evaluator/SKILL.md)
- The skill's target is TPR and TNR above 90%, with 80% as the minimum. It warns that intervals get wide below about 60 labelled examples. Bias correction: θ̂ = (p_obs + TNR − 1) / (TPR + TNR − 1), invalid when TPR + TNR − 1 is near zero — [validate-evaluator skill](https://github.com/hamelsmu/evals-skills/blob/main/skills/validate-evaluator/SKILL.md)
- Disagreement among sources on kappa: Hamel's material says Cohen's kappa is for agreement between human annotators, not judge versus ground truth, and that raw accuracy misleads under imbalance — [validate-evaluator skill](https://github.com/hamelsmu/evals-skills/blob/main/skills/validate-evaluator/SKILL.md). Snowflake, in contrast, calls kappa against human labels a useful trust check for judges — [Snowflake](https://www.snowflake.com/en/engineering-blog/benchmarking-LLM-as-a-judge-RAG-triad-metrics/)
- Snowflake's public judge results (Cohen's kappa):
  - Groundedness on LLM-AggreFact: 0.42 to 0.55. TruLens groundedness 0.5358.
  - Context relevance on TREC-DL: 0.45 to 0.49.
  - Answer relevance on HotpotQA: 0.61 to 0.67.
  - The authors describe this as "high moderate to substantial." All runs used GPT-4o — [Snowflake](https://www.snowflake.com/en/engineering-blog/benchmarking-LLM-as-a-judge-RAG-triad-metrics/)
- UMBRELA reports "fair" agreement between human assessors and LLM relevance judgments on TREC DL, with higher consistency in binary form, and was slated for use in the TREC 2024 RAG Track — [UMBRELA](https://arxiv.org/pdf/2406.06519)
- Stanford's human-grading validation is a directly relevant precedent. A fourth labeller independently coded a stratified sample of 48 responses, giving Cohen's kappa 0.77 and 85.4% agreement — [Stanford paper](https://ar5iv.labs.arxiv.org/html/2405.20362)
- Ceiling effects can break agreement statistics. One production RAG study found near-zero inter-annotator agreement on faithfulness, attributed to human ratings clustering near the top of the scale. Spearman between judge and humans was 0.59. Search extract only — [arXiv 2605.27220](https://arxiv.org/pdf/2605.27220)
- Independent replication of RAGAS faithfulness is uneven: one paper found only moderate correlation, with context relevancy weaker. Search extract only — [arXiv 2510.02549](https://arxiv.org/pdf/2510.02549)
- Shankar et al. (2024) found that criteria change as people grade outputs ("criteria drift"), and conclude it is impossible to fully determine evaluation criteria before human judging — [Who Validates the Validators?](https://arxiv.org/pdf/2404.12272.pdf)

### Inferences
- **Hand-grade first.** With 50 questions, grading all outputs by hand is feasible, and that is the credible main number. An LLM judge only pays off for repeated runs or the plain-RAG comparison, where hand grading multiplies.
- **Metric card: inter-rater reliability (add)**
  - Meaning: agreement between two human graders.
  - Compute: κ = (p_o − p_e)/(1 − p_e), and also report raw agreement.
  - Here: have a second person independently grade about 20 to 25 claims or answers using the written rubric, following Stanford's stratified-sample approach. If no second person exists, do a delayed self-regrade and call it intra-rater consistency, which is weaker. FinanceBench's single labeller shows that a disclosed single-grader process is acceptable as long as it is stated.
  - Misuse: kappa falls when nearly everything is "supported," as in the ceiling example above. Report a 2×2 table too.
- **Metric card: judge validation (only if a judge is used)**
  - Report TPR and TNR, the confusion matrix, and kappa as a recognised secondary. Reporting both resolves the source conflict above.
  - Count the claim-support sheet as the label source. Claims give more units than answers, but the guidance's 30 to 50 Fail examples each in dev and test is likely out of reach unless unsupported claims are common. Under that limit, say "pilot validation" and give a wide CI. Deliberately pairing claims with wrong passages can add Fail examples, but those are easier than real ones and may flatter TNR. Disclose this.
  - Target: >90% TPR and TNR is Hamel's bar; treat it as a practitioner bar rather than a standard.
- **Freeze the rubric** before grading test outputs, given criteria drift. Edit it on dev, and log any change.

### Gaps
- I did not find a Landis-Koch-style band definition in the sources I read. Those conventional bands (0.41 to 0.60 moderate, 0.61 to 0.80 substantial) are from memory and should be verified or left out. Snowflake's "high moderate to substantial" wording looks generous for 0.42.
- Official OpenAI eval documentation did not surface. The results were all third-party, so no OpenAI position is reported here.
- No study of how recruiters specifically weigh LLM-judged versus human-graded numbers was found. The stated order is inferred from practitioner writing.

## 5. Production and engineering metrics, and what can be measured locally

### Takeaway
Latency percentiles, time to first token, cost per query, error rate and eval runtime can all be measured without deployment. They are credible only if labelled as local single-user measurements. Avoid p99 on small samples and avoid uptime or real-traffic claims. Test coverage percentage is a weak signal, while a regression gate that demonstrably catches a seeded fault is a strong one.

### Cited Findings
- Google's four golden signals are latency, traffic, errors and saturation (2016, older but still standard). Averages can hide a slow tail, histograms are preferred, and latency for successes and failures should be tracked separately because "a slow error is even worse than a fast error!" — [Google SRE book](https://sre.google/sre-book/monitoring-distributed-systems/)
- OpenTelemetry's GenAI conventions define `gen_ai.server.time_to_first_token`, `gen_ai.server.time_per_output_token` and, on the caller side, `gen_ai.client.operation.time_to_first_chunk`. Their status is Development — [Kong OTel reference](https://developer.konghq.com/ai-gateway/ai-otel-metrics/)
- Anthropic's list for offline runs: turns, tool calls, total tokens, time to first token, output tokens per second, time to last token, plus cost per task and error rates on a static task bank — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Code coverage measures execution rather than verification, and hard thresholds invite low-value tests. Mutation testing checks whether tests catch injected faults. These sources are vendor and blog level — [Codecov](https://about.codecov.io/?p=7367); [The Coder Cafe](https://read.thecoder.cafe/p/code-coverage)
- Landed lists cost and latency numbers (p50/p95, $ per 1k tokens) as reviewer expectations, and also expects a live deployment URL. This is a promotional source. The deployment expectation conflicts with this project's explicit no-deployment scope — [Landed](https://github.com/landedjobs/projects-to-land-an-ai-job)

### Inferences

**In scope (measurable locally)**

| Metric | Compute | Target or benchmark | Misuse | Measure here |
|---|---|---|---|---|
| End-to-end p50/p95 | Percentiles over all timed runs | None universal; use your own prior run as baseline | p95 from 24 samples is close to the max; p99 is meaningless under about 100 runs | Pool repeated runs; give count, machine and model; split answered, refused and failed |
| Time to first token | Request start to first streamed token | None universal | Measuring provider latency only and hiding the agent's search time | Record time to first search, first token and last token; this shows where the agent's latency goes |
| Latency breakdown | Per-stage timing (retrieval, each LLM call) | n/a | Summing medians | Use existing search log; high diagnostic value |
| Cost per query | Tokens × dated published prices | Own baseline; plain RAG is the natural comparison | Average only; no price date; ignoring retries | Report mean and p95; add cost per correct answer for the plain-RAG comparison |
| Searches per answer, turns | Counts from log | n/a | Treated as quality | Diagnostic only |
| Completion and error rate | Failed runs ÷ runs, by reason | Near 0 for pipeline errors | Mixing errors with correct refusals | Already measured; keep failure reasons |
| Eval runtime and CI gate | Time to run suite; whether it blocks regressions | Fast subset per commit | Slow or optional gate nobody runs | Shows engineering habit |
| Test coverage | Lines or branches run ÷ total | No universal target; Goodhart risk | Quoting percentage as quality | Mention at most once, focused on validator and citation logic |
| Fault-injection detection | Seed bugs (drop a filing, swap years, disable keyword search) and confirm evals fail | All seeded faults caught | Only seeding faults you know pass | A small RAG-specific form of mutation testing; strong evidence the eval works |
| Local throughput | Requests per second at concurrency 1, 2, 4 | Only as a relative number | Quoting a laptop number as capacity; provider rate limits dominate | Optional; label "local, rate-limit bound" |

**Out of scope (needs real users or deployment; excluded by the user)**
- Uptime, availability and SLO attainment.
- Real-traffic throughput, autoscaling and saturation under production load.
- User satisfaction, thumbs-up rate, retention, engagement, active users, deflection or time saved.
- Online A/B tests and production drift or monitoring dashboards.
- Do not imply any of these in a resume bullet.

**Handling the live-URL expectation**
- If a reviewer expects a live demo, the no-deploy substitutes are a one-command eval reproduction, a recorded demo, and a committed eval report. Whether these fully satisfy reviewers is unverified.

### Gaps
- I could not read the body of [Google's coverage post (2020)](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html). Its often-quoted 60/75/90 percentages are from memory only and should not be cited until verified.
- I found no credible published benchmark for agentic RAG latency or cost per query for a filings corpus.

## 6. Metrics that show a change caused an improvement

### Takeaway
Credibility comes from the design: a named baseline, one change at a time, the same frozen questions, per-question paired outcomes, and absolute differences with a paired test. At n=24 this can support large effects only. Non-significant differences should be labelled directional rather than dropped.

### Cited Findings
- Anthropic's Contextual Retrieval shows the common stacked-ablation format: each technique added in turn with absolute failure rates and relative reductions. It reports no CIs, so even a respected example leaves that gap — [Anthropic](https://www.anthropic.com/news/contextual-retrieval)
- FinanceBench shows oracle context as an upper bound: 85% correct with evidence pages versus 50% and 19% with retrieval — [FinanceBench](https://ar5iv.labs.arxiv.org/html/2311.11944)
- Regression evals should sit near 100%, and a drop signals a break. Capability evals start low. "An eval at 100% tracks regressions but provides no signal for improvement" — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- "If you're passing 100% of your evals, you're likely not challenging your system enough," and roughly 70% may indicate a more meaningful eval — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- McNemar's test on paired binary outcomes uses only disagreeing items, and small counts call for the exact binomial version. A blog source, consistent with the test's construction — [FutureAGI](https://futureagi.com/blog/statistical-significance-llm-evals/); [arXiv 2605.30315](https://arxiv.org/html/2605.30315)
- A simulation found exact and continuity-corrected McNemar variants slightly conservative, and recommends paired bootstrap for graded metrics. Scale was n≥500, so it does not transfer directly — [arXiv 2605.30315](https://arxiv.org/html/2605.30315)
- A non-significant result on a small set does not show equivalence, and many public leaderboard gaps fail a resolution target: 11 of 40 pairwise comparisons — [arXiv 2605.30315](https://arxiv.org/html/2605.30315)
- Hamel and Shreya discourage weighted composite scores that can rise without showing what improved for users — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)

### Inferences

**Design for the plain-RAG comparison**
- Same questions, corpus, chunking, answer model and grader; the agent loop is the single variable. Otherwise the result is not attributable.
- Three to five runs per arm if budget allows, with per-question majority or mean outcome.
- Paired table per question: both right, both wrong, only A right, only B right. Report the discordant counts, which are the evidence.

**Minimum evidence on the exact McNemar test (two-sided, own calculation)**

| One system better on / other better on | p |
|---|---|
| 5 / 0 | 0.063 (not significant) |
| 6 / 0 | 0.031 |
| 7 / 1 | 0.070 (not significant) |
| 8 / 1 | 0.039 |
| 8 / 2 | 0.109 (not significant) |
| 9 / 2 | 0.065 (not significant) |
| 10 / 3 | 0.092 (not significant) |

- At n=24 a clear effect needs a one-sided pattern, such as 6 to 0 or 8 to 1.
- Testing many metrics inflates false positives. Pick one primary metric and one primary comparison in advance. A sensible pair is correct-answer rate as primary, confidently wrong rate as secondary.
- For a safety-style metric, the confidently wrong count is the natural comparison. An illustrative "4 of 24 versus 1 of 24" is honest as a count, and cannot reach significance: the best case is 3 / 0 discordant, giving p=0.25.

**Metric cards**
- **Ablation table (add):** baseline, then each component removed or added: hybrid search, keyword tiers, year balancing, citation validator, agent loop. Columns: recall@6, correct, wrong, refused, cost, p95. Absolute points plus discordant counts.
- **Oracle-context run (add):** feed gold passages directly. Correct-with-oracle versus correct-with-retrieval attributes errors to retrieval or generation, and bounds what better retrieval could deliver.
- **Failure-reason attribution (already have; extend):** count failures by stage (retrieval miss, retrieved but ignored, wrong calculation, unsupported citation, grader error).
- **Regression gate:** frozen capability set, plus all previously-fixed failures as a regression suite. Report: pass rate, and which past failures are now locked by tests.
- **Before/after for a named bug:** a concrete fixed failure with its trace is often more convincing than a small percentage change.

### Gaps
- I found no source showing an accepted minimum number of discordant pairs for LLM eval claims. The table above is arithmetic, not a stated industry bar.

## 7. Phrasing numbers in resume bullets and interviews

### Takeaway
The credible phrasing states the denominator, the held-out status, the baseline and the uncertainty, and describes the method more than the score. A claim that the candidate can defend line by line beats a bigger number. Primary hiring-manager evidence here is thin, so these notes rely on practitioner guidance and prep sources.

### Cited Findings
- Landed says an eval report with named metrics, numbers and a target is a key signal. Red flags are "It works well" with no evals, benchmark claims without numbers, and a copied RAGAS notebook the candidate cannot defend. It warns that being unable to explain your own eval is the fastest way to lose a loop. The source is a promotional job-search company — [Landed](https://github.com/landedjobs/projects-to-land-an-ai-job)
- A career-blog guide advises including objective metrics such as "precision, recall, F1 scores, or latency improvements," and sharing failures and how you adapted — [DataExpert](https://www.dataexpert.io/blog/ultimate-guide-ai-engineering-portfolios)
- Interview-prep sources say strong answers split retrieval from generation, explain how the ground-truth set was built, explain how agreement was checked on a reviewed subset, and show how to trace a wrong answer to a stage from logs — [TechInterview](https://www.techinterview.org/rag-evaluation-interview-questions/); [QASkills](https://qaskills.sh/blog/rag-evaluation-interview-questions)
- "Accuracy" alone assumes one right answer, while RAG fails in structurally different ways. A blog, not a hiring-manager source — [DEV Community](https://dev.to/sapotacorp/how-to-answer-the-cfo-question-is-the-ai-accurate-3fbd)
- "Hallucination-free" was the marketing claim Stanford's study set out to test, and it did not hold for the tools tested — [Stanford HAI](https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-queries)

### Inferences

**Rules**
- All numbers in these rules and scripts are illustrative, not project results.
- Show counts, not percentages, under 100 items: "22/24," not "92%." One question at n=24 is 4.2 points.
- Name the evaluation: "24 held-out, hand-verified questions."
- Use absolute comparisons: "wrong answers fell from 7 to 2 of 24," not "71% fewer."
- Never imply production, users, scale or business impact.
- Do not write "hallucination-free," "accurate," or "production-grade" without qualification.
- Prefer the highest-integrity number, not the best-looking one. If the test set was reused, use the wording "evaluation set" and not "held-out."
- Add CIs in the report and interview. A resume line can carry "n=24" while the linked report carries the interval.

**Bullet templates (fill in with real results; bracketed values are placeholders)**
- Built and evaluated a citation-grounded RAG agent over 25 SEC 10-Ks; on [24] held-out hand-verified questions it answered [X/24] correctly, [Y/24] wrongly and refused [Z/24], with [N/24] plain-RAG correct as baseline.
- Reduced confidently wrong answers from [A] to [B] of 24 versus plain RAG on identical questions ([p or "directional, n=24"]), and published per-question results.
- Hand-graded [N] claims for citation support, finding [X%] supported and [Y%] misgrounded; a second grader agreed on [Z%] of [M] sampled claims (kappa [K]).
- Added an eval regression gate with [N] fixed-failure cases that caught [all/M of N] seeded retrieval and citation faults.
- Traced [N] agent searches to attribute [X] failures to retrieval versus generation, which led to [specific fix] that raised recall@6 from [A] to [B].

**Interview script structure**
1. Lead with the question set and how it was verified.
2. Split retrieval from generation, then give the outcome table.
3. State the uncertainty unprompted: "the interval on 22/24 is roughly 74 to 98%, so I can only claim a large effect."
4. Describe one failure and how the logs located it.
5. Say what you would not claim, and what more data would allow.

**Questions to rehearse**
- How did you split dev and test, and did you ever look at test?
- Who graded it, and how do you know the grader is right?
- What is your recall unit?
- How would the score change if you ran it again?
- Why not use RAGAS?
- What does "confidently wrong" mean here?
- Would your numbers survive a different set of filings? (Only if the 25 are spread across companies and years, and even then the result only generalises to similar questions.)

### Gaps
- No survey or primary data from hiring managers on which AI project metrics they value was found. Sources were promotional or career-blog level.
- Statistics such as resume-callback uplifts were excluded as unverified vendor claims.

## 8. Respected versus vanity or out-of-favour metrics

### Takeaway
Respected metrics are specific, tied to a labelled set, and diagnostic. Vanity metrics are composites, unvalidated LLM scores, or numbers that hide the denominator. The status of a metric depends on how it is measured: faithfulness is respectable when validated, and vanity when it is a default run.

### Cited Findings
- Weighted composite scores can rise without showing what improved, and composite dashboards are "usually performative." Likert scales are inconsistent across annotators, and binary labels are preferred — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- BERTScore, ROUGE and cosine similarity are described as "not useful for evaluating LLM outputs in most AI applications," though they retain use in search and recommendation — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Good generic scores "don't mean your system works" — [Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Answer relevance is not correctness — [Snowflake](https://www.snowflake.com/en/engineering-blog/benchmarking-LLM-as-a-judge-RAG-triad-metrics/)
- Raw accuracy misleads under imbalance — [validate-evaluator skill](https://github.com/hamelsmu/evals-skills/blob/main/skills/validate-evaluator/SKILL.md)
- Mean latency hides the tail — [Google SRE book](https://sre.google/sre-book/monitoring-distributed-systems/)
- Coverage percentage used as a target invites low-value tests — [Codecov](https://about.codecov.io/?p=7367)
- A saturated 100% pass rate gives no improvement signal — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

### Inferences

**Tier summary for this project**

| Tier | Metrics | Status here |
|---|---|---|
| Widely respected | Recall@k with a defined unit; correct/wrong/refused table; held-out test with CI; refusal precision and recall; misgrounded or claim-support rate from human grading; inter-rater agreement; paired baseline comparison; ablation; p50/p95 with sample size; cost per query; flakiness across repeats | Mostly already measured; missing claim support, CIs, flakiness, ablation, inter-rater check |
| Respected with conditions | MRR (single-answer questions); nDCG (graded labels only); context precision; faithfulness or groundedness (validated judge, named version); citation F1 (definition stated); CRAG-style score; TTFT | Optional |
| Diagnostic only, not headlines | Tokens per run; searches per question; precision@6 with one gold chunk; test coverage; turns; failure-reason counts | Keep in the report |
| Vanity or out of favour | One "accuracy" percentage; composite RAG score; default-threshold RAGAS or DeepEval score without validation; 1 to 5 quality scores; BLEU/ROUGE/BERTScore or embedding similarity to a reference as a quality measure; answer relevance alone; 100% pass on easy questions; mean latency; p99 from small n; relative percentage gains on small bases; "hallucination-free"; document or chunk counts as achievement; model or tool counts; lines of code; GitHub stars | Avoid as headlines |
| Out of scope (excluded) | Uptime, SLOs, real-user satisfaction, retention, A/B results, production drift | Do not claim |

**Priority additions, in order**
1. Fill the claim-support sheet and add a misgrounded rate.
2. Add Wilson intervals and the three-way table per system.
3. Run the plain-RAG paired comparison, with confidently wrong defined in advance.
4. Run repeats and report flakiness.
5. Add an ablation with an oracle-context run.
6. Add a second-grader check on a sample.

### Gaps
- "Vanity" and "out of favour" are practitioner judgements, mainly from the Hamel and Shankar FAQ. They are not established through surveys, and vendors of eval frameworks hold different views.
- BLEU was not named in the sources I read; its inclusion is my extension of the ROUGE and BERTScore point.
- Items such as lines of code and GitHub stars are my own judgement.
