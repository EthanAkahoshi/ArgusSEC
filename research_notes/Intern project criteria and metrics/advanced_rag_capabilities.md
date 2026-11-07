# Advanced Functional Capabilities for a RAG System over SEC 10-K Filings (as of November 2026)

Evidence labels used below:
- **[fetched]**: read on the source page.
- **[snippet]**: seen only in a search result or a third-party summary, and needs checking before it is quoted as fact.
- **[older]**: published before 2024.
- Preprints are not peer reviewed unless stated. Most 2026 arXiv numbers are self-reported.
- All effort and cost figures are my own estimates, not sourced facts. Corpus assumptions: 25 filings at about 80k tokens each (unverified), so about 2M tokens and 4,000 chunks at 500 tokens.

## Which additions rank highest for impact per unit of effort?

### Takeaway
Build a deterministic numeric layer first: XBRL facts, a calculator, and a check that traces every number. It targets four of the seven known weaknesses, costs almost nothing to run, and has the strongest finance-specific evidence. Then add query rewriting, atomic table chunks, claim-support judging and a risk-factor differ. Treat reranking and contextual retrieval as experiments to run on the gold set, not assumed wins.

### Cited Findings
- A paired experiment on SEC filings (432 questions, twelve interfaces, six hosted models) measured grounded accuracy of 47.2% for BM25 over HTML, 91.7% for hybrid access, 94.2% for full XBRL, and 99.5% or 99.6% for oracle-localized text or XBRL. This is the most decision-relevant result found. [fetched] — [Du & Tang, arXiv 2507.07037](https://arxiv.org/html/2507.07037)
- VeriFin, an XBRL-grounded numeric verifier, cut false accepts from 87 (LLM judge) to 0 while accepting 304 correct answers versus 166, for one model on one dataset. [fetched] — [VeriFin, arXiv 2608.10213](https://arxiv.org/html/2608.10213)
- Rewriting follow-up questions improved R@5 for all four retrievers tested, for example 0.40 to 0.49 with the best retriever. [fetched] — [MTRAG-UN, arXiv 2602.23184](https://arxiv.org/html/2602.23184v1)
- Lazy Prices found that firms changing their 10-K language tend to underperform, and that risk-factor changes are among the most informative. [snippet, 2020 published version of a 2018 working paper] — [NBER w25084](https://www.nber.org/papers/w25084)
- Contextual retrieval cut top-20 failures by 35% to 49%, or 67% with reranking, but its test domains did not include finance. [fetched] — [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval)

### Inferences

Ranking (impact relative to effort for one student). "Evidence" rates how directly the evidence applies to 10-K QA.

| Rank | Capability | Weakness fixed | Expected gain | Evidence | Effort | Run cost | New dependency? |
|---|---|---|---|---|---|---|---|
| 1 | XBRL fact table and `get_fact` tool, with accession number and period | Table splits, wrong year, prose bias | Largest single gain on numeric questions | Strong | 2-4 days | $0 | None if an HTTP client is already installed. New Postgres table via Alembic |
| 2 | Calculator tool with fixed operations (growth, margin, ratio, sum) | Unchecked calculations | Moderate, and makes results auditable | Moderate | 1 day | $0 | None |
| 3 | Number-trace validator: each number in an answer must match a retrieved cell, an XBRL fact or a calculator output | Calculations, wrong year | High precision, with no LLM cost | Strong by analogy to VeriFin | 2-3 days | $0 | None |
| 4 | Conversation state plus standalone query rewrite | No follow-up memory | About +0.07 to +0.13 R@5, mostly outside finance | Moderate, not finance | 1-2 days | ~$0.0007 per turn | None |
| 5 | Atomic table units with row-and-column header serialisation | Table splits, wrong year | Real but uncertain, and the literature conflicts | Mixed | 2-3 days | ~$0.04 to re-embed | Possibly none |
| 6 | Claim-support judge for prose, calibrated on human labels, with abstention | Quote does not prove the claim | Catches mis-supported prose; numbers stay with rank 3 | Moderate | 2-3 days | ~$0.005 per answer | None |
| 7 | Year-over-year risk-factor differ tool | No change detection | The strongest demo feature | Moderate for value, weak for LLM quality | 3-5 days | ~$0.50 for the whole corpus | None, `difflib` is stdlib |
| 8 | Cross-company comparison tool with fiscal-period alignment | Multi-entity questions | Depends on rank 1 | Moderate | 1-2 days after rank 1 | $0 | None |
| 9 | Contextual chunk prefix. Try a deterministic prefix first, then the LLM version | Cross-company and cross-year mix-ups | Possibly 35-49% fewer failures, not shown for finance | Moderate, not finance | 1 day | $0 to about $26 once | None |
| 10 | Reranker | Prose bias in ranking | Inconsistent: +0.006 to +0.09 nDCG@10 | Conflicting | 0.5-1 day | About $2 per 1k searches | New service (Cohere or Voyage), or `torch` if local. Flag it |

Before any of these, keep using the existing gold set in `backend/evals/` (visible in git status, not inspected) to run an ablation for every addition. An ablation table with per-question-type deltas and human-calibrated judging may impress AI engineers more than any single feature. One FinanceBench write-up found its uncalibrated judge scored 63 of 100 correct versus 47 by human labels, and a corpus audit lifted recall from 83% to 94%. [fetched, practitioner blog] — [dev.to write-up](https://dev.to/joaopaulotr/from-10-to-57-accuracy-on-financebench-what-actually-moved-the-needle-4iaa)

Deliberately excluded from the list: GraphRAG, late chunking, vision models, embedding fine-tuning, and Z3. Reasons are under the failure-case question.

Items 1 to 3 also form a stronger story than a feature list: "the LLM never originates a number it can't trace." That is my framing, not a sourced claim.

### Gaps
- No source tests this exact combination on a 25-filing, 5-company corpus, so expected gains are directional.
- Per-filing token counts are assumed. Replace them with counts from the real corpus before relying on the cost figures.

## What works best for retrieving and reasoning over financial tables?

### Takeaway
The main failure is locating the right value, not reasoning over it. Structured XBRL facts are the best fit for tagged line items, and atomic table chunks still matter for untagged values. Published benchmarks show that long context or perfect localization beats naive RAG by a wide margin, and that retrieval quality limits the result.

### Cited Findings
- FinanceBench (10,231 questions, 150-case evaluation sample): GPT-4-Turbo with retrieval was wrong or refused on 81% of questions. The authors said long context helps but was impractical at the time. [fetched, older: November 2023] — [Islam et al., arXiv 2311.11944](https://arxiv.org/abs/2311.11944)
- The original FinanceBench figures are reported elsewhere as 19% for vector RAG and 78% for full-document context. [snippet] — [Dewey blog, could not be opened (TLS error)](https://meetdewey.com/blog/financebench-eval)
- About 75% of FinanceBench queries involve tables, per NVIDIA, whose default pipeline scored 0.612 with reasoning off and 0.668 with it on, rising to 0.697 with a vision model. The metric is an LLM-judged 0-4 scale, normalised. [fetched] — [NVIDIA RAG docs](https://docs.nvidia.com/rag/latest/accuracy-benchmarks.html)
- FinSage scored 57.05% (manual) on 149 FinanceBench questions, using LLM table descriptions, metadata search, HyDE, and a fine-tuned reranker. The abstract's "24.06%" gain does not match the gaps in its own tables, which are about 17 to 20 points. [fetched] — [FinSage, arXiv 2504.14493](https://arxiv.org/html/2504.14493)
- Du & Tang attribute most of the XBRL-versus-HTML gap to evidence localization and table reconstruction, not to XBRL syntax. [fetched] — [arXiv 2507.07037](https://arxiv.org/abs/2507.07037)
- In the same study, failure rates for BM25 HTML were evidence absent 17.6%, abstention 22.5%, and value or calculation 8.0%. Full XBRL had evidence absent 0.0%, abstention 0.6%, and value or calculation 2.3%. Retrieved XBRL reached 82.4% with 10.7% abstention, so fact retrieval quality still matters. [fetched] — [arXiv 2507.07037](https://arxiv.org/html/2507.07037)
- T²-RAGBench: oracle context reached about 72% number match, and the best RAG method, Hybrid BM25, about 41%. Base RAG reached about 37%. MRR@3 fell below 50% at around 3K documents. [fetched, v1] — [arXiv 2506.12071](https://arxiv.org/html/2506.12071v1)
- Dataset size conflicts within that project (32,908 versus 23,088 triples). [snippet] — [T²-RAGBench site](https://t2ragbench.demo.hcds.uni-hamburg.de/)
- Element-type chunking (tables, headers, paragraphs) "largely" improved RAG on financial reports, per the abstract. [fetched abstract only, February 2024] — [Yepes et al., arXiv 2402.05131](https://arxiv.org/abs/2402.05131)
- Contrary evidence on FinanceRAG: corpus table extraction moved nDCG@10 from 0.486 to 0.436, and table augmentation moved it to 0.454. Markdown restructuring added only 0.0004. Deltas are stepwise, not isolated. [fetched] — [arXiv 2503.15191](https://arxiv.org/html/2503.15191)
- T²-RAGBench v1 found that summarisation hurt number match on VQAonBD and TAT-DQA. [fetched] — [arXiv 2506.12071](https://arxiv.org/html/2506.12071v1)
- Program of Thought lifted self-consistent results from 44.4 to 68.1 on FinQA and from 63.2 to 70.2 on TAT-QA, with Codex. [snippet, older: 2022] — [survey summary](https://learnprompting.org/docs/advanced/decomposition/program_of_thoughts)
- Calculation errors dominate on standardised tables (FinQA, ConvFinQA), and extraction errors on complex tables (TAT-QA, MultiHiertt). [snippet] — [survey, arXiv 2405.01769](https://arxiv.org/pdf/2405.01769)
- FinAgent-RAG reports 76.81% on FinQA, 78.46% on ConvFinQA, and 74.96% on TAT-QA using a Python Program-of-Thought module with no fine-tuning of the LLM. Its baseline gap is reported as 15.57 points on FinQA in one place and 5.62 to 9.32 in another, unresolved. Note the hard-negative retriever was trained. [snippet; paper would not open] — [arXiv 2605.05409](https://arxiv.org/abs/2605.05409)
- SEC EDGAR offers `companyfacts`, `companyconcept` and `frames` endpoints with no API key, and a nightly bulk `companyfacts.zip`. [fetched] — [SEC API docs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- SEC fair access allows up to 10 requests per second and requires a User-Agent with a name and contact email. [fetched] — [SEC accessing EDGAR data](https://www.sec.gov/os/accessing-edgar-data)
- `frames` uses the most recently filed fact best fitting a period, and dates are aligned to calendar periods, so start and end dates can differ within a frame. [fetched] — [SEC API docs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- `fy` reportedly describes the filing, not the fact's period, so a fiscal-2024 value last reported in the 2025 10-K carries `fy: 2025`. Older 10-Ks can tag quarterly comparatives `fp: "FY"`, and one extractor requires durations of at least 340 days. [snippet, third-party docs; check against real JSON] — [Apify extractor docs](https://apify.com/inn_corp/sec-company-financials)
- XBRL.US tallies across over 10,000 SEC submissions include duplicate extension concepts (60,893) and incorrect calculation weights (58,990). SEC acceptance does not guarantee usable data. [snippet, vendor citing XBRL.US] — [DataTracks](https://datatracks.com/us/blog/how-to-minimize-xbrl-errors/)
- A practitioner warns that incomplete tagging makes programmatic extraction fail silently. [snippet, anecdotal] — [dev.to](https://dev.to/bhattaraisubaleng/hybrid-rag-system-over-sec-filings-2gj8)

### Inferences
- The `fy` trap is exactly the project's wrong-year weakness in another form. Key each fact on `(cik, concept, unit, period_start, period_end, accn, filed)`, and use period end and duration, never `fy`. Keep the latest-filed value per period, but retain restated values, since "as originally reported versus restated" is itself a useful analyst feature.
- Schema sketch: one `xbrl_fact` table, plus a hand-written registry of 30 to 50 concepts with synonyms (for example, revenue can map to several tags). That list is small enough to review by hand at this corpus size. Concept drift across companies is the main work, not the API.
- XBRL should sit alongside text retrieval. Du & Tang's hybrid arm (91.7%) came slightly below full XBRL (94.2%) but its questions were numeric. Narrative questions still need text. Route numeric line-item questions to the tool, and fall back to tables when no concept resolves.
- For tables: keep each table as one unit (or split by row groups with the header repeated), and add a retrieval representation in which each row names its label, column year, units and scale, for example `Net sales | FY2024 | $ millions | 391,035`. Show the cited table verbatim. That directly targets split tables, row retrieval, and wrong-year columns. The FinanceRAG result suggests measuring this rather than assuming it helps, because it tested corpus-wide transformations, not row-level units.
- Keep prose in the normal index. Adding table-row units to the same ranking may worsen precision, so consider a separate table-only retrieval path merged by RRF, which would also address prose bias.
- Avoid LLM table summaries as the primary representation. The evidence is mixed, and summaries can introduce numbers that are not in the filing.
- With only 25 filings, the corpus is far below the 3K-document scale where T²-RAGBench retrieval collapsed, so company and year filtering may already deliver high recall. Expected gains in localization, not coverage.

### Gaps
- No clean, peer-reviewed head-to-head of table-aware chunking, SQL, XBRL, contextual retrieval and late chunking on one benchmark was found.
- I found no 2025-2026 result for gpt-5.4-mini on FinanceBench, FinQA or TAT-QA. Dewey's 63%, 80% and 84% claims conflict across sources and could not be opened.
- Du & Tang's six models do not include OpenAI models, and "grounded accuracy" is the paper's own metric.
- The Balyasny embedding result (47% to 55%) was seen only in a snippet of [arXiv 2411.07142](https://arxiv.org/pdf/2411.07142).
- FinSAgent ([arXiv 2607.18102](https://arxiv.org/pdf/2607.18102)) is directly relevant but its text could not be extracted, so it remains unread.

## How can a system verify claims, and how reliable is each method?

### Takeaway
Use deterministic verification for numbers and a calibrated LLM judge for prose, and let both abstain. Exact-quote checks prove a quote exists, not that it supports the claim. Plain NLI and uncalibrated LLM judges are the weakest options.

### Cited Findings
- VeriFin sets the calculation independently of the answer, binds operands to concept, period, unit and filed value, and returns Verified, Violated or Abstain using Z3. [fetched] — [arXiv 2608.10213](https://arxiv.org/html/2608.10213)
- VeriFin's false accepts for Qwen3-30B on XBRLFiling: LLM Judge 87, FinDVer 34, VerifierFC 27, VeriFin 0. Observed precision among accepted answers was 100% across 18 settings. With GPT-5.5 on TAT-DQA, the LLM judge accepted 31 incorrect answers and VeriFin none. [fetched] — [arXiv 2608.10213](https://arxiv.org/html/2608.10213)
- VeriFin's limits: abstention when concepts cannot be linked, false rejects from wrong periods, net versus gross PP&E confusion and sign conventions, weak confidence on small samples (about 69% to 100% in one case), and 19 FinanceBench-specific registry entries. [fetched] — [arXiv 2608.10213](https://arxiv.org/html/2608.10213)
- CiteGuard reports that LLM-as-judge on citation attribution reached precision 1.0 but recall of 0.16 (abstract) or 0.38 (full text). The domain is computer science citations, on 130 excerpts. [fetched] — [arXiv 2510.17853](https://arxiv.org/html/2510.17853v1)
- In scientific claim verification, NLI alone scored macro-F1 0.3157, versus 0.7392 for NLI plus Qwen3. [snippet] — [arXiv 2611.03093](https://arxiv.org/html/2611.03093)
- NLI metrics can understate citation quality, because a citation can help a reader verify a claim without strict entailment. CiteEval was proposed to address that. [snippet] — [arXiv 2506.01829](https://arxiv.org/pdf/2506.01829)
- DeCE's decomposed claim-level precision and recall reached correlation up to r=0.78 with experts in a legal setting, beating holistic judges. [snippet] — [arXiv 2509.16093](https://arxiv.org/html/2509.16093v1)
- Corroborative methods ask whether a source supports a statement, while contributive methods ask whether the source caused it. ContextCite is contributive, and can catch misinterpretation. [snippet] — [arXiv 2505.16415](https://arxiv.org/html/2505.16415v4); [ContextCite, arXiv 2409.00729](https://arxiv.org/abs/2409.00729)
- FinDVer (EMNLP 2024): GPT-4o at 76.2% versus 93.3% for experts on financial claim verification. Version sizes (2,400 or 4,000 examples) and the top model reported differ across sources. [snippet] — [alphaXiv](https://www.alphaxiv.org/benchmarks/yale-university/findver); [arXiv 2411.05764](https://arxiv.org/abs/2411.05764)
- An uncalibrated judge overstated accuracy (63 versus 47 of 100), because it rewarded fluent answers. After calibration on 30 human labels, TPR was 0.82 and TNR 0.92. [fetched, practitioner blog] — [dev.to](https://dev.to/joaopaulotr/from-10-to-57-accuracy-on-financebench-what-actually-moved-the-needle-4iaa)
- Stanford's study found that commercial legal RAG tools still hallucinated at rates of 17% or more, despite vendor claims. The top of the range is reported as 33% or 34%. [snippet; peer reviewed, JELS 2025] — [Stanford HAI](https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-or-more-benchmarking-queries)

### Inferences

Suggested stack:

| Layer | Checks | Method | Reliability |
|---|---|---|---|
| 1. Existing | Quote exists verbatim | String match | Exact, but says nothing about support |
| 2. Number trace | Each number matches a cell, fact or calculator output | Deterministic, with scale and sign normalisation | Very high precision, moderate coverage |
| 3. Period and entity | Cited source has the claimed company, year and unit | Deterministic metadata comparison | High |
| 4. Recompute | Calculated figures reproduce from their inputs | Deterministic | Very high when operands resolve |
| 5. Prose support | Atomic claim is supported by the cited passage | LLM judge giving supported, partial, unsupported or unsure, on full context | Moderate; calibrate before trusting |

- Layer 3 can be small. A claim like "revenue was $391B in fiscal 2024" should fail if the cited chunk's filing, column or fact period disagrees.
- Do not add Z3 to start with. Growth, margins, and subtotals fit Python arithmetic. Z3 would be a new dependency whose value appears only with general constraints. Linkbase subtotal checks can be added later if the calculation relations are ingested.
- Show the verification status in the answer (verified, recomputed, unverified), and do not silently drop unverified claims. Failing closed on prose risks the judge's low recall; CiteGuard suggests judges with thin context reject many correct citations. So pass enough surrounding context, and use failures to trigger a retry or a flag rather than deletion.
- A verifier built on the same XBRL data as the answer can share its errors. Use the filing's rendered table as an independent cross-check where possible. A disagreement between XBRL and the table is a useful signal in itself.
- Skip contributive attribution. It needs many re-runs per answer and answers a different question (what caused the output) from the one that matters here (is it true).

### Gaps
- I found no finance-specific NLI benchmark. The NLI numbers are from scientific claims, and VeriFin did not test NLI.
- CiteGuard's result is for citation prediction in computer science and may not transfer to verifying filing quotes.
- [Confidently Wrong, arXiv 2607.11414](https://arxiv.org/pdf/2607.11414) could not be extracted, so its findings on financial hallucination detection are unknown. Internal-state methods likely need open models, which would not fit an OpenAI-only API (inference from the title).

## Does reranking help, and by how much, for this kind of corpus?

### Takeaway
Usually yes, but the effect varies widely with the reranker and data, from negligible to about +0.09 nDCG@10, and one study found no consistent benefit. Test it as an ablation. It should not outrank the numeric layer, and it adds a dependency.

### Cited Findings
- On FinanceRAG, voyage-rerank-2 moved nDCG@10 from 0.509 to 0.599 (+0.090), while bge-reranker-v2-m3 moved it to 0.515 (+0.006). The FinQABench subset dropped from 0.932 to 0.900, despite the paper's claim that all tasks improved. Baselines are implied. [fetched] — [arXiv 2503.15191](https://arxiv.org/html/2503.15191)
- Anthropic's reranker took failures from 2.9% to 1.9%, starting from the top 150 chunks and keeping 20. Only Cohere was tested, and the domains were not financial. [fetched] — [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval)
- T²-RAGBench v1 found the reranker and HyDE generally underperformed. [fetched] — [arXiv 2506.12071](https://arxiv.org/html/2506.12071v1)
- A later EACL 2026 version reportedly states that reranking, Hybrid BM25, and HyDE consistently outperform vanilla RAG. This contradicts v1 and I could not open it. [snippet] — [ACL Anthology](https://preview.aclanthology.org/credits/2026.eacl-long.8)
- FinSage's fine-tuned reranker reached precision 0.788 versus 0.603 for the base BGE model (top-5 from 10 candidates per retriever), which suggests domain fine-tuning matters, though it needs training data. [fetched] — [arXiv 2504.14493](https://arxiv.org/html/2504.14493)
- A two-stage cascade reports nDCG@20 of 0.7918, and +6.5% over a single reranker. [snippet, preprint; abstract page gave no baseline] — [arXiv 2607.27523](https://arxiv.org/abs/2607.27523v1)
- Rerank 4 Fast is reported at $2.00 and Pro at $2.50 per 1,000 searches, by third parties. Sources disagree on whether Cohere publishes these rates. [snippet] — [Cohere pricing guide](https://developer.puter.com/tutorials/cohere-api-pricing/)

### Inferences
- Reranking can reorder candidates but cannot recover a value that was never retrieved, and it does not fix split tables. Fix chunking first.
- Prose-biased ranking may also carry into a reranker trained on general relevance. A numeric query's best chunk is often a terse row with little semantic text. Row-level serialisation may help the reranker more than the reverse.
- Stack options: Cohere or Voyage (new service), local cross-encoder (brings `torch`, heavy for this project's dependency policy), or LLM rerank with gpt-5.4-mini (no new dependency, about $0.008 per query for 20 chunks at 500 tokens, plus latency). Start with Cohere or LLM rerank for the ablation only. Keep it only if the gold set justifies it.
- Note that the agent can re-search on its own, which may reduce the marginal value of a reranker compared with single-pass RAG. That is untested.

### Gaps
- No study isolates reranking on a small, filtered, single-domain 10-K corpus.
- The T²-RAGBench conflict is unresolved.
- Voyage's current reranker price was not found.

## Which analyst-level functions would stand out?

### Takeaway
Risk-factor diffing is the most distinctive feature, because it delivers a capability plain chat over documents cannot. Cross-company comparison on XBRL and a calculator are the most credible analyst tools. Query planning helps comparisons but should stay small.

### Cited Findings
- Lazy Prices (1995-2014): a portfolio short "changers" and long "non-changers" earned up to 188 basis points in monthly alpha, with no announcement effect, which suggests investors miss these changes. Changes in risk-factor, executive, and litigation language are especially informative. [snippet; Journal of Finance 75(3), 2020] — [NBER](https://www.nber.org/papers/w25084)
- Practitioners prefer the risk-factor similarity score to the full-report score. [snippet] — [QuantConnect](https://www.quantconnect.com/research/20966/filing-language-stability-as-a-selection-signal/)
- A newer neural embedding study detects year-on-year 10-K changes. [snippet] — [UniPR "Lazy Network"](https://air.unipr.it/handle/11381/2922088)
- FinSage's retrieval decomposes and rewrites queries, and it passed 82.7% on faithfulness versus 42.5% for GraphRAG. [fetched] — [arXiv 2504.14493](https://arxiv.org/html/2504.14493)
- FinAgent-RAG's router reportedly reduces API cost by 41.3% on FinQA while preserving accuracy. [snippet] — [arXiv 2605.05409](https://arxiv.org/abs/2605.05409)
- FinSage's production cost was about $0.03 and 13 seconds per single-sub-query request. [fetched] — [arXiv 2504.14493](https://arxiv.org/html/2504.14493)
- Custom XBRL concepts may not be comparable across companies. [snippet] — [Apify docs](https://apify.com/inn_corp/sec-company-financials)

### Inferences
Suggested tool designs (no new dependencies):

- **`diff_risk_factors(company, year_a, year_b)`:** extract Item 1A and split it by risk heading or paragraph. Align paragraphs by embedding similarity, using the embeddings the system already has. Use stdlib `difflib` for word-level highlights, and classify each changed pair with gpt-5.4-mini as new, removed, expanded, softened, or boilerplate. Precompute results for the 20 consecutive filing pairs and store them. Each result cites both filings.
- The output would show what changed, quoted from both years, ranked by materiality. Labelled risks in a small hand-reviewed sample give it an honest metric (for example, precision on 40 pairs).
- Failure modes: reordered or renamed paragraphs read as add and delete; the LLM over-labels routine edits as material; and small wording changes can have big meaning, for example "may" becoming "has". Require a quote from each side, and show the raw diff.
- **`compare_metric(concept, companies, years)`:** query the fact table and normalise units. Show each company's fiscal period end, because fiscal years differ. Do not rely on `frames` for fiscal-year comparison, given its calendar alignment. For 5 companies, the local table is enough.
- **`calculate(op, inputs)`:** a fixed set of named operations, each taking cited inputs. Do not give the agent arbitrary Python: the operations needed are few, and it avoids a sandbox.
- **Query planning:** comparison questions can be expanded into one search per company and year, and the commit history suggests multi-year balancing exists already. A small deterministic planner is a better starting point than a multi-agent framework.
- Other useful cheap additions: a "not disclosed" response when no fact or passage resolves, and restatement detection (the same concept and period reported differently in later filings), which comes almost free from the fact table.

### Gaps
- I found no study measuring LLM quality at labelling 10-K risk-factor changes. Lazy Prices supports the value of the signal, not the accuracy of an LLM differ.
- Its alpha result is a market-return finding on 1995-2014 data and should not be presented as a feature of this system.

## What is the numeric evidence, and what are the failure cases and overhyped techniques?

### Takeaway
Gains are largest when a technique improves evidence localization or removes LLM arithmetic. Many popular upgrades have small, inconsistent, or non-finance evidence. Numbers across benchmarks are not comparable, because scoring, corpus and sample differ.

### Cited Findings

Evidence that supports the top items:

| Technique | Result | Context | Source |
|---|---|---|---|
| Structured or localized access | 47.2% to 94.2% (full XBRL), 99.5% (localized) | Numeric filing tasks | [Du & Tang](https://arxiv.org/html/2507.07037) |
| XBRL-grounded verification | False accepts 87 to 0 | One model on XBRLFiling; preprint | [VeriFin](https://arxiv.org/html/2608.10213) |
| Query rewrite | R@5 +0.07 to +0.13 by retriever | Not finance-only | [MTRAG-UN](https://arxiv.org/html/2602.23184v1) |
| Hybrid retrieval | About 41% vs 37% number match | Text-and-table, top-3 contexts | [T²-RAGBench](https://arxiv.org/html/2506.12071v1) |
| Contextual retrieval | Failures 5.7% to 2.9%; 1.9% with reranker | Non-finance | [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval) |
| Reasoning step | +0.056 (LLM) | FinanceBench, LLM-judged | [NVIDIA](https://docs.nvidia.com/rag/latest/accuracy-benchmarks.html) |
| Stronger generator | About +10 points, same retrieval | 100 queries; practitioner | [dev.to](https://dev.to/joaopaulotr/from-10-to-57-accuracy-on-financebench-what-actually-moved-the-needle-4iaa) |

Overhyped, mixed, or not shown to help:

- **GraphRAG:** often underperforms vanilla RAG on real-world tasks, by the admission of a graph-focused benchmark's own authors. [snippet] — [GraphRAG-Bench, arXiv 2506.05690](https://arxiv.org/abs/2506.05690v3). The strengths are task-dependent. [snippet] — [arXiv 2502.11371](https://arxiv.org/abs/2502.11371). In FinSage's test, GraphRAG passed 42.5% on faithfulness versus 82.7%. [fetched, FinSage's own comparison] — [arXiv 2504.14493](https://arxiv.org/html/2504.14493)
- **Late chunking:** the main independent comparison found it more efficient, but sacrificing relevance and completeness relative to contextual retrieval. The arms were not fully comparable (20% subset of NFCorpus versus the full set), and the data is not financial. [snippet] — [Merola & Singh, arXiv 2504.19754](https://arxiv.org/abs/2504.19754v1). Positive results come from Jina's own benchmarks. [snippet] — [Substack review](https://martilabs.substack.com/p/context-aware-retrieval-from-late)
- **Table augmentation, extraction, and restructuring:** see the FinanceRAG results above (negative or negligible). [fetched] — [arXiv 2503.15191](https://arxiv.org/html/2503.15191)
- **Summaries:** Anthropic saw limited gains from generic document summaries. [fetched] — [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval). Summarisation hurt in T²-RAGBench. [fetched] — [arXiv 2506.12071](https://arxiv.org/html/2506.12071v1)
- **Vision models on filings:** +0.010 with reasoning off, +0.029 with it on, not explicitly tied to tables. [fetched] — [NVIDIA](https://docs.nvidia.com/rag/latest/accuracy-benchmarks.html)
- **HyDE:** evidence conflicts. FinSage's +HyDE step was bundled with expansion (recall 0.857 to 0.925 on 75 questions). T²-RAGBench v1 says it underperformed. No controlled isolation was found. [fetched] — [FinSage](https://arxiv.org/html/2504.14493); [T²-RAGBench](https://arxiv.org/html/2506.12071v1)
- **Hybrid RRF on its own:** one practitioner saw faithfulness improve while precision and MRR fell, because keyword matches pulled in less relevant chunks. [fetched, practitioner] — [dev.to](https://dev.to/joaopaulotr/from-10-to-57-accuracy-on-financebench-what-actually-moved-the-needle-4iaa)
- **"RAG eliminates hallucination":** claims of that kind were found overstated in legal tools. [snippet, peer reviewed] — [Stanford](https://law.stanford.edu/publications/hallucination-free/)
- **Text-to-SQL as a generic answer:** FinStat2SQL reached 61.33%, on Vietnamese accounting data rather than XBRL. [snippet] — [arXiv 2506.23273](https://arxiv.org/pdf/2506.23273)
- A separate extraction-plus-SQL system reports about 95% extraction accuracy. [snippet] — [arXiv 2505.19197](https://arxiv.org/html/2505.19197v2)
- **Domain embedding fine-tuning:** a big gain on FinanceRAG (0.322 to 0.509), but it needs labelled data. [fetched] — [arXiv 2503.15191](https://arxiv.org/html/2503.15191). Balyasny's embeddings: 47% to 55%. [snippet] — [arXiv 2411.07142](https://arxiv.org/pdf/2411.07142)

Failure cases to design for:

- Available evidence does not guarantee correctness: full XBRL still has 2.3% value or calculation failures and 1.5% unsupported values. [fetched] — [arXiv 2507.07037](https://arxiv.org/html/2507.07037)
- Abstention can be the main residual failure, at 10.7% for retrieved XBRL. [fetched] — [arXiv 2507.07037](https://arxiv.org/html/2507.07037). One team saw a 63% pass rate against 96% retrieval, mostly from declined answers. [snippet, unverified vendor-style report] — [nicchin.com](https://nicchin.com/benchmarks)
- Missing documents can impersonate retrieval failure: 9 of 17 misses came from one company's missing filings. [fetched] — [dev.to](https://dev.to/joaopaulotr/from-10-to-57-accuracy-on-financebench-what-actually-moved-the-needle-4iaa)

### Inferences
- Before adding techniques, classify current gold-set failures by Du & Tang's categories: evidence absent, unsupported value, wrong unit, value or calculation, incomplete citation, abstention. This tells you which additions matter on this corpus.
- Model choice can outweigh retrieval tweaks. Run at least one ablation with a stronger generator, to separate generator limits from retrieval limits.
- A small corpus means smaller retrieval gains than in published benchmarks. Expected gains should be stated cautiously, and engineers will trust a modest measured delta more than a borrowed percentage.
- Text-to-SQL by the LLM is unnecessary here. A typed `get_fact` tool over a known schema is smaller and safer, and it removes SQL generation errors.

### Gaps
- No controlled finance evaluation of contextual retrieval was found. The dev.to report says it reduced cross-company errors, but gives no separate figure.
- No controlled study of HyDE was found. A targeted ablation is needed.
- No 2026 independent replication of Du & Tang or VeriFin was found.
- The FinSage faithfulness comparison is self-run by the FinSage authors.

## How should follow-up questions and conversation memory work in citation-grounded RAG?

### Takeaway
Rewrite each turn into a standalone query for retrieval, keep structured state (company, period, metric, prior citations), and retrieve fresh evidence on each turn. Prior answers should never count as evidence. When a question is underspecified, ask rather than guess.

### Cited Findings
- MTRAG-UN R@5 last-turn versus rewrite: BM25 0.29 to 0.36, BGE-base 0.25 to 0.38, Granite 0.29 to 0.40, Elser 0.40 to 0.49. [fetched] — [arXiv 2602.23184](https://arxiv.org/html/2602.23184v1)
- For non-standalone questions, Elser rose from 0.39 to 0.52, versus 0.40 to 0.46 for standalone questions. Non-standalone questions were 45.7% of tasks, up from 17.7% in MTRAG. [fetched] — [arXiv 2602.23184](https://arxiv.org/html/2602.23184v1)
- Performance was consistently low on underspecified questions because models answered from an assumed interpretation. The paper says a model should detect the gap and come back to the user. Clarification questions scored lower than follow-ups. [fetched] — [arXiv 2602.23184](https://arxiv.org/html/2602.23184v1)
- Banking scored R@5 0.32, below the roughly 0.52 average of other domains. [fetched] — [arXiv 2602.23184](https://arxiv.org/html/2602.23184v1)
- The original MTRAG found rewriting helps but non-standalone questions remain hard. [snippet] — [MTRAG](https://www.researchgate.net/publication/387797406_MTRAG_A_Multi-Turn_Conversational_Benchmark_for_Evaluating_Retrieval-Augmented_Generation_Systems)
- A fine-tuned single-turn retriever could match GPT-3.5 rewriting in ChatQA. [snippet, January 2024] — [arXiv 2401.10225](https://arxiv.org/pdf/2401.10225)
- Rewriting can distort intent by adding details the conversation never contained, so rewrites need eval cases. [snippet, tutorial] — [BuildRAG](https://buildrag.com/tutorials/advanced-rag/conversational-rag/)
- T²-RAGBench found source questions were mostly context-dependent, and rewriting them to name company, sector and year raised independence from 7.3% to 83.9%. This shows that naming entity and period matters for filing questions. [fetched] — [arXiv 2506.12071](https://arxiv.org/html/2506.12071v1)

### Inferences
Design for this project (no new dependencies):

1. Store messages plus a small per-conversation state: `{companies, fiscal_years, metric, last_citations}`. Update it each turn.
2. Before retrieval, make one structured gpt-5.4-mini call that returns the standalone query, resolved entities and periods, and a status (`standalone`, `resolved`, `ambiguous`). This costs about $0.0007 per turn.
3. On `ambiguous` (for example, "what about last year?" with no anchor, or a company unnamed across a multi-company thread), ask a short question. Show the resolved interpretation in the UI too ("Answering for Apple, FY2023"), so that a wrong rewrite is visible.
4. Retrieve afresh each turn. Pass prior answers as conversational context only. Citations must validate against sources retrieved or re-read in the current turn, so an earlier model statement cannot launder itself into evidence. A number from a previous turn must be re-resolved through the fact table or a re-read chunk.
5. Keep recent turns in full and summarise older ones only as state. Do not place old retrieved chunks in the prompt indefinitely.
6. Comparatives such as "how does that compare to Microsoft?" should carry the metric and period, and swap the entity. This is one concrete eval case. Relative periods ("last year", "the year before") should resolve against the prior turn's fiscal year, not today's date.
7. Add 15 to 20 multi-turn cases to the gold set: pronoun, ellipsis, entity swap, period shift, topic change, and ambiguous. Measure retrieval on rewritten versus last-turn queries.

Since the agent itself writes search queries, it may already partly rewrite when history is passed. A separate rewrite step should be tested against that, not against a no-history baseline. In either case, the structured state and the citation rule remain worthwhile.

### Gaps
- I found no finance-specific multi-turn retrieval benchmark for this setting. ConvFinQA covers conversational numeric reasoning, but T²-RAGBench used first-turn questions only.
- No SemEval 2026 task results were found.
- No published evidence was found comparing citation-reuse policies across turns. Item 4 is a design recommendation, not an evidence-backed result.
- MTRAG-UN reports no full-history baseline, only last-turn and rewrite.
- gpt-5.4-mini pricing ($0.75 input, $4.50 output, $0.075 cached per million) comes from [third-party aggregators](https://anotherwrapper.com/llm-pricing/gpt-5.4-mini), and text-embedding-3-small ($0.02 per million) from [OpenAI's model page](https://developers.openai.com/api/docs/models/text-embedding-3-small) via a search result. Confirm on OpenAI's pricing page.
