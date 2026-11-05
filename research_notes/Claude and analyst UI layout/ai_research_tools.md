# AI Document Research Tools: Answer Layout and Citation Verification

Research date: 2026-11-04. Scope: AlphaSense, Hebbia, Rogo, Perplexity Finance, NotebookLM (now Gemini Notebook), Harvey, Bloomberg.

Evidence labels used on every finding:

- **[Docs]** read directly in vendor help or developer documentation. This describes intended behaviour and is the strongest evidence here.
- **[Vendor claim]** vendor marketing, launch post, or press material. Not independently tested.
- **[Secondary]** read directly on a third-party page.
- **[Snippet]** seen only in a search-result summary; the page itself was not opened. Treat as lower confidence.
- **Inferences** sections hold my own reasoning, not sourced fact. Engineering cost tags there (**Low / Medium / High**) are also my own estimates.

Evidence limits: no product was used hands-on. AlphaSense, Hebbia, Rogo, Harvey and Bloomberg are gated, and none of the screenshots or demo videos were inspected, so layout descriptions come from text. AlphaSense has the best public documentation by a wide margin. Hebbia has almost no public primary documentation in the results. I found no independent test of citation accuracy for any of the seven.

## Where citations appear and what clicking one does

### Takeaway
The most consistent pattern is an inline citation on the claim, followed by opening the source document at the cited passage. Hover preview (NotebookLM) and in-table cell citations (Harvey, Rogo, AlphaSense Grid) are the main variations. Claim-level granularity has become the expected standard: sentence for prose, cell for tables, and bullet for slides.

### Cited Findings

**AlphaSense**
- [Docs] Each summarised insight has direct citations. Selecting a summary opens the source document with the relevant passage highlighted, so users can validate findings "without losing your place in the research" (help article updated 2026-10-23) — [Interacting with Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search)
- [Docs] "Highlight to Ask or Verify": the user highlights any response text to ask a follow-up or verify a specific claim — [Interacting with Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search)
- [Docs] In Generative Grid, the user clicks an answer cell and then "View Citations" to see source snippets in the document (updated 2026-08-21) — [Leveraging Generative Grid](https://help.alpha-sense.com/hc/en-us/articles/41680141048979-Leveraging-Generative-Grid)
- [Vendor claim] Deep Research reports have "granular in-line citations" that open the underlying source (2025-06-13) — [AlphaSense launch post](https://www.alpha-sense.com/blog/product/introducing-deep-research/)
- [Vendor claim, flag] AlphaSense markets sentence-level citations and says output contains no hallucinations. That is an unverified absolute and should not be relied on — [AlphaSense](https://alpha-sense.com/?p=5656)

**NotebookLM / Gemini Notebook**
- [Docs] Citations are direct quotes, text, or images from sources. Hover shows the full quoted text. Click opens the source viewer at the quote so it can be read in context — [Google Help: Use chat](https://support.google.com/notebooklm/answer/16179559?hl=en)
- [Secondary] Google renamed NotebookLM to Gemini Notebook on 2026-07-16; it is the same product and existing notebooks carry over — [Chrome Story](https://chromestory.com/2026/07/notebooklm-now-gemini-notebook-explained/). Google's help page now uses the new name, which corroborates the rename — [Google Help](https://support.google.com/notebooklm/answer/16179559?hl=en)

**Harvey**
- [Docs] Each review-table cell has `summary`, `additional_context` (full reasoning), and `citations`. Text uses `[N]` markers indexing the cell's citations array, and a user-edited value takes precedence over the AI value — [Harvey developer guide](https://developers.harvey.ai/guides/review_tables)
- [Secondary, provenance flag] Selecting a cell's sources opens a document previewer. Harvey's chat panel also cites specific table cells, so an answer can point to the grid as well as to documents. Read on `help-harvey.vercel.app`, which is not a Harvey-branded domain, and the official help site requires login, so I could not compare them. The page showed "last updated Nov 4, 2026", which is today and may be an artefact — [Using Review Tables](https://help-harvey.vercel.app/articles/ask-questions-directly-in-review-tables)
- [Snippet] Harvey moved from cell-level to sentence-level citations in review tables, reported by a third party — [Blockchain.News](https://blockchainnewsuat.azurewebsites.net/news/harvey-review-algorithm-update)

**Hebbia**
- [Secondary, promotional] Hovering over an answer shows the exact passage highlighted in the original document, and citations open the source PDF. The article repeats company branding ("Verifiable Fact Layer") uncritically (2026-01-19) — [Dynamic Business](https://dynamicbusiness.com/ai-tools/hebbia-revolutionizes-ai-interface-meet-the-matrix.html)
- [Secondary, conflict] Described as sentence-level citations, with cell-level citations for tabular Matrix output (2026-09-08). The author's firm sells custom AI builds that compete with both Hebbia and Rogo — [Neurons Lab](https://neurons-lab.com/articles/hebbia-vs-rogo/)

**Rogo**
- [Vendor claim] Every cell in a Rogo-generated spreadsheet cites its source, and users can click a hard-coded datapoint to open it (published 2025-12-15) — [Rogo, What's New November 2025](https://rogo.com/news/whats-new-november-2025)
- [Snippet, Vendor claim] Results use in-line citations "for each aspect of the answer" — [Rogo FAQ](https://rogo.ai/news/rogo-faqs-learn-more-about-how-were-disrupting-financial-research)
- [Secondary] Rogo's claim that deep-linked citations trace figures to filing lines, cells, or transcript quotes (Rogo post, 2026-07-20) is explicitly labelled by a reviewer as something to verify in a pilot — [Vantaige review, 2026-09-07](https://vantaige.io/blog/rogo-ai-review-felix-investment-banking-2026)

**Perplexity**
- [Vendor claim] "Every answer comes with direct citations to the source documents" for SEC/EDGAR data across Search, Research, and Labs; click behaviour is not described (2025-06-05) — [Perplexity blog](https://www.perplexity.ai/hub/blog/answers-for-every-investor)
- [Snippet] Computer for Professional Finance reportedly hyperlinks figures to open the original filing, transcript, or data page. Secondary aggregator only; no Perplexity documentation found — [CreateWith](https://www.createwith.com/tool/perplexity/updates/perplexity-launches-computer-for-professional-finance-teams)

**Bloomberg**
- [Vendor claim] Responses have "transparent attribution and direct links to source documents"; Document Search lets users "extract cited text and data to verify assumptions" — [Bloomberg AI page](https://professional.bloomberg.com/products/bloomberg-terminal/ai/)
- [Secondary] Chat answers cite the original Instant Bloomberg message, and file answers cite the file and relevant passage (2026-10-29) — [IT Brief UK](https://itbrief.co.uk/story/bloomberg-widens-askb-access-with-chat-file-links)
- [Snippet, Vendor claim] ASKB cites the underlying calculation code as well as the document, including Bloomberg Query Language — [Bloomberg press announcement](https://www.bloomberg.com/company/?p=45021)

### Inferences
- A workable default for a small tool: a numbered inline chip on each claim, a hover preview of the quote, and a click that opens a side panel at the passage. This combines NotebookLM's documented flow with AlphaSense's. **Low to Medium** cost if the citation stores the exact quote and a page number.
- A hover preview is the cheapest verification step because the check takes no navigation. It only needs the quote stored with the citation. **Low.**
- Bloomberg's practice of citing calculation code matters for finance. Derived numbers such as growth rates have no single passage to cite, so they need "inputs plus formula" instead. **Low to Medium.**
- AlphaSense's "Highlight to Ask or Verify" shows verification treated as a user action on any span, not just a passive link. This is useful but optional in a first version. **Medium.**

### Gaps
- Exact visual treatment (chip vs superscript, inline vs footer list) for AlphaSense, Rogo, Bloomberg, and Hebbia. Text sources do not describe it.
- Whether hover preview exists in AlphaSense, Rogo, or Bloomberg.
- Whether a side panel, split view, or new tab is used. AlphaSense's "without losing your place" suggests an in-context view but does not state the layout.

## How the original document is shown and how the cited passage is highlighted

### Takeaway
Vendors commonly promise "open the source with the passage highlighted", but public text rarely says whether the view is a rendered page or extracted text, or how highlighting is computed. User complaints in NotebookLM show where this fails: scanned PDFs, image-based quotes, and over-broad highlights.

### Cited Findings
- [Docs] AlphaSense opens a Document Viewer with a Keyword Hits pane beside it. Selecting a snippet jumps to that section, and the viewer has zoom plus Bookmarks, Highlights, Tags, Notes, Add to Grid, and "Ask in Doc" (Generative Search scoped to that document). The article does not say whether a PDF or reader view is used (updated 2026-06-24) — [Reviewing Documents](https://help.alpha-sense.com/hc/en-us/articles/52886436185363-Reviewing-Documents-in-AlphaSense)
- [Snippet, Docs] AlphaSense's API response format has a `highlight` parameter, summarised as search keywords highlighted in the document view — [Working with Responses](https://developer.alpha-sense.com/agent-api/response-parsing)
- [Docs] NotebookLM's source viewer opens at the quote — [Google Help: Use chat](https://support.google.com/notebooklm/answer/16179559?hl=en). Sources may include images, which can themselves be citations — same source.
- [Secondary, promotional] Hebbia shows the exact highlight in the original document, and citations open the source PDF — [Dynamic Business](https://dynamicbusiness.com/ai-tools/hebbia-revolutionizes-ai-interface-meet-the-matrix.html)
- [Secondary, provenance flag] Harvey's document previewer shows how a reference file contributed to a cell answer — [Using Review Tables](https://help-harvey.vercel.app/articles/ask-questions-directly-in-review-tables)
- [Snippet, anecdotal] NotebookLM users report: a quote that was on the cited page but stored as an image in the PDF, making it hard to verify; and a reported bug where clicking a citation highlighted the entire document rather than the excerpt. Seen via a search summary of Reddit archive snapshots, so which thread said what is unconfirmed — [r/NotebookLM snapshot](https://reddit.sentinel-team.org/subreddits/notebooklm/snapshots/2026-04-29T12%3A24%3A27.513748Z); [post snapshot](https://reddit.sentinel-team.org/posts/1ss53l5/snapshots/2026-04-24T21%3A34%3A43.485698Z); [post snapshot](https://reddit.sentinel-team.org/posts/1rhs7ac/snapshots/2026-03-02T19%3A23%3A45.392683Z)
- [Snippet] Practitioner guidance warns that scanned PDFs without a text layer are a risk, and advises checking that text can be selected and searched — [Hora de Codar](https://horadecodar.com.br/notebooklm-erra/)

### Inferences
- For finance, the rendered original matters because table layout, footnotes, and units are part of the evidence. Extracted text can lose row-to-column alignment, so a number can appear correct while belonging to the wrong year or the wrong unit.
- A reasonable ladder for a small tool, cheapest first:
  1. Extracted text panel with the quote highlighted by exact string match, plus page number. **Low.**
  2. Rendered PDF page in the browser (for example via PDF.js) opened at the cited page, with no passage highlight. **Low to Medium.**
  3. Rendered page plus text-layer search highlight. **Medium.** It tends to break on hyphenation, line breaks, and table cells.
  4. Bounding-box highlight from stored page coordinates, including table cells. **High.** Requires coordinates captured at parsing time, and OCR for scans.
- Option 2 combined with the quote text shown in a panel may give most of the value: it shows the real page, and a user can find the passage. For scans, this is also the honest fallback.
- A highlight that fails should degrade visibly to "page N, exact match not found". The whole-document highlight bug reported above shows why a silent fallback confuses users.

### Gaps
- Whether AlphaSense, Hebbia, Rogo, Harvey, or Bloomberg use original pages, extracted text, or both, and whether highlights use coordinates or text match. AlphaSense's `highlight` parameter hints at keyword matching for API links only. That is an inference and may not reflect the in-app citation highlight.
- Whether Gemini Notebook highlights the cited region on the original PDF page image. The sources found did not settle this.

## Layouts for multi-document comparison

### Takeaway
The document-by-question grid is documented in three products: Hebbia, AlphaSense, and Harvey. Each row is a document, each column is a question, and each cell holds an answer plus citations. Rogo's AI Tables are a related cited-table feature, but its row and column model is not documented. For finance across filings and years, one useful twist is pivoting rows to companies and columns to years, though no source documented that exact layout.

### Cited Findings
- [Secondary, promotional] Hebbia Matrix: each row is a document, each column is a question asked of every document, and agents fill the cells in parallel — [Dynamic Business](https://dynamicbusiness.com/ai-tools/hebbia-revolutionizes-ai-interface-meet-the-matrix.html)
- [Docs] AlphaSense Generative Grid: documents are rows and natural-language prompts are columns, with each column set to text or numerical output. Limit is 400 documents and 12 prompts. Pre-made templates include "Industry Read-Through" and "Earnings Analysis". Grid Automation adds new matching documents and marks them with a blue badge, starting from the 50 most recent matches — [Leveraging Generative Grid](https://help.alpha-sense.com/hc/en-us/articles/41680141048979-Leveraging-Generative-Grid)
- [Docs] Harvey review tables: one row per document or file group, and one column per question — [Harvey developer guide](https://developers.harvey.ai/guides/review_tables)
- [Secondary, provenance flag] Harvey adds cell-level workflow: re-run one cell, lock finalised cells so column re-runs skip them, and assign, flag, verify, and comment. An "Ask Harvey" panel sits to the left of the table and can answer or apply edits. Large tables may need narrowing to specific columns or filtered rows — [Using Review Tables](https://help-harvey.vercel.app/articles/ask-questions-directly-in-review-tables)
- [Snippet] Harvey supports up to 10,000 Vault files in a table; direct uploads are limited to 50 — [Harvey help mirror, roadmap/release results](https://help-harvey.vercel.app/release-notes/page/2)
- [Vendor claim] Rogo's AI Tables run multi-step logic and comparative analysis in cells, referencing filings, ownership data, and news (2025-12-15) — [Rogo](https://rogo.com/news/whats-new-november-2025)
- [Snippet] Perplexity Labs can reportedly attach a citation to each cell naming the filing and page, from a webinar write-up — [videotoblog summary](https://rmj.videotoblog.ai/perplexity-spaces-labs-comet-finance-alpha)

### Inferences
- AlphaSense's 400 × 12 limit gives a useful sizing signal: a serious commercial grid is still bounded, so a small tool can cap far lower and stay useful.
- A compact grid is feasible for a small internal tool: a table of prompts over a selected document set, where each cell has a value, a status, and citations. **Medium**, and most of the cost sits in running N×M retrievals, not in UI.
- A cheaper version for filings and years: one metric or question, rows by company, columns by fiscal year, rendered from a single structured answer. **Low to Medium.**
- Per-cell re-run and lock are worthwhile only if a full grid exists. Skip them in a first version.
- Typed columns (text vs numerical, per AlphaSense) help finance use because numeric cells can be sorted, compared, and exported. **Low** once a grid exists.

### Gaps
- No documented example of a vendor grid pivoted to company × fiscal year; templates might do this, but the documents do not show it.
- How Hebbia and Rogo display cell state and the reasoning view. The search summary mentioned drilling into a step-by-step reasoning chain, but I could not attribute it to a specific source.

## How research progress is shown during long runs

### Takeaway
Public evidence is thin. The clearest documented patterns are explicit run-length modes, a visible plan or reasoning trail, and grid cells that fill in asynchronously. Few sources describe the actual indicator.

### Cited Findings
- [Docs] AlphaSense offers Auto, Think Longer (typically 1 to 3 minutes), and Deep Research (10+ minutes), and users can pick "Skip, View Fast Answer" after submitting — [Accessing Generative Search](https://help.alpha-sense.com/en/articles/8822177-accessing-generative-search)
- [Vendor claim] Deep Research takes 10 to 30 minutes, builds an iterative plan that changes as it finds new information, and "shows its thinking" including the rationale for decisions (2025-06-13) — [AlphaSense launch post](https://www.alpha-sense.com/blog/product/introducing-deep-research/)
- [Snippet] A third-party write-up says Deep Research may run 50 or 100 searches and cite 100+ sources, attributed to the AlphaSense help centre but not confirmed there — [Wearify](https://thewearify.com/?p=248000)
- [Docs] Harvey rows added via API are populated asynchronously, so cells may be empty until the run completes; the documented approach is polling — [Harvey developer guide](https://developers.harvey.ai/guides/review_tables)
- [Secondary, promotional] Hebbia agents split requests into sub-tasks and route them to models, but no progress display is described — [Dynamic Business](https://dynamicbusiness.com/ai-tools/hebbia-revolutionizes-ai-interface-meet-the-matrix.html)
- [Secondary] ASKB workflow templates let users schedule queries or trigger them on market conditions, reported by Wired and reposted (2026-04-28) — [beSpacific repost of Wired](https://www.bespacific.com/?p=124187)
- [Docs] AlphaSense Threads can be filtered by Report, Grid, or Scheduled Agent, so long-running and scheduled work appears in history — [Interacting with Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search)

### Inferences
- A stream of named steps is usually enough: "Searching 10-K filings", "Read 12 sources", "Checking citations". These can come straight from real backend stages. **Low.**
- Run length should be set before the user commits, as AlphaSense does with its modes, and a "show what you have now" exit is helpful on long runs. **Low to Medium.**
- For runs over a few minutes, results should persist server-side so that closing the tab does not lose work. This is the first genuinely costly item. **Medium to High.**
- Show the reasoning as real events, not generated narration, so the trail stays trustworthy.

### Gaps
- What the running screen looks like in any of these products. Launch posts and text documents do not describe it, and demo videos were not inspected.
- No source covers cancel behaviour, partial results, or notifications on completion.

## How saved work is organised

### Takeaway
Three layers recur: a thread history, a project-style container of sources, and a note or document that retains citations. Keeping citations alive when content is saved is the key detail.

### Cited Findings
- [Docs] AlphaSense has Threads with date search and filters, a "Note" icon to send a response to a new or existing note, and document-level Bookmarks, Tags, and Highlights. Saved grids are reachable from the home screen — [Interacting with Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search); [Reviewing Documents](https://help.alpha-sense.com/hc/en-us/articles/52886436185363-Reviewing-Documents-in-AlphaSense); [Leveraging Generative Grid](https://help.alpha-sense.com/hc/en-us/articles/41680141048979-Leveraging-Generative-Grid)
- [Docs] AlphaSense lets a single grid cell's citation snippet be added to a Note — [Leveraging Generative Grid](https://help.alpha-sense.com/hc/en-us/articles/41680141048979-Leveraging-Generative-Grid)
- [Docs] NotebookLM: saving a chat response to the noteboard preserves format, including tables and clickable inline citations. Chat history is private to the user — [Google Help: Use chat](https://support.google.com/notebooklm/answer/16179559?hl=en)
- [Snippet, Docs] NotebookLM sources can be included or excluded per question with a checkbox. The help page may predate the rename — [Asking questions](https://support.google.com/notebooklm/answer/14276569?hl=en)
- [Docs] Harvey review tables live within Vault projects, with table-level `file_ids` — [Harvey developer guide](https://developers.harvey.ai/guides/review_tables)
- [Secondary] Bloomberg Drive files persist across ASKB conversations and can be queried singly, by folder, or across the library; they are private unless shared within the firm. Worksheets let users query a coverage list without re-entering tickers (2026-10-29) — [IT Brief UK](https://itbrief.co.uk/story/bloomberg-widens-askb-access-with-chat-file-links)
- [Secondary] A reviewer warns that Rogo's firm memory could create lock-in, so export portability should be confirmed in writing — [Vantaige](https://vantaige.io/blog/rogo-ai-review-felix-investment-banking-2026)
- [Snippet] Perplexity has Spaces for finance teams, named in a webinar title — [Perplexity webinar](https://enterprise-prod.perplexity.ai/enterprise/trainingsandwebinars/finding-alpha-with-perplexity-how-finance-teams-use-spaces-labs-and-comet)

### Inferences
- Minimum useful set for a small tool: project, chat threads, pinned passages, and saved answers that retain live citations. **Low to Medium.**
- Pin at passage level rather than document level. AlphaSense's cell-snippet-to-Note flow suggests the snippet is the valued unit. **Low.**
- Bloomberg's Worksheets pattern, where a saved list of companies becomes a reusable query scope, suits a filings tool well. **Low to Medium.**
- Per-question source toggles keep users in control of scope, but need clear state. A visible "searching these N documents" line may give most of the benefit. **Low.**

### Gaps
- Whether saved Notes retain live citations in AlphaSense, as NotebookLM's do.
- Harvey Vault's folder and permission model, Hebbia's workspace model, and Perplexity Spaces detail were not established.

## How uncertainty, missing evidence and refusals are displayed

### Takeaway
No product found shows a numeric confidence score in public documentation. The pattern is a plain "no answer" instead of a guess, plus human review states on cells (verified, flagged). Absence is often configured by instructions, not by a designed state.

### Cited Findings
- [Docs] AlphaSense: when no relevant content is found, Generative Search says so rather than fabricating a response. Listed causes are no relevant content, insufficient context, and content availability, and users are sent to classic search — [Interacting with Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search)
- [Docs] AlphaSense Grid: if a document lacks relevant content, the grid shows no answer rather than guessing. Remedies are rewording the prompt, adding a document, or using classic search — [Leveraging Generative Grid](https://help.alpha-sense.com/hc/en-us/articles/41680141048979-Leveraging-Generative-Grid)
- [Docs] NotebookLM: answers draw only on sources, and some requests produce "Gemini Notebook can't answer this question", with advice to rephrase — [Google Help: Use chat](https://support.google.com/notebooklm/answer/16179559?hl=en)
- [Docs] Harvey cells carry verification and flag status. The page makes no statement on confidence scores and does not define the status values — [Harvey developer guide](https://developers.harvey.ai/guides/review_tables)
- [Secondary, provenance flag] Harvey's sample table instructions tell it to respond "Not addressed" rather than "N/A" or blank. Manual inputs do not appear in source citations or verification trails — [Using Review Tables](https://help-harvey.vercel.app/articles/ask-questions-directly-in-review-tables)
- [Snippet, Vendor claim] Rogo FAQ: if Rogo cannot find a source, it will not provide an answer. Undated and may be old — [Rogo FAQ](https://rogo.ai/news/rogo-faqs-learn-more-about-how-were-disrupting-financial-research)
- [Docs] AlphaSense offers "Generate a New Response" when a response only partly addresses a question, and thumbs-down feedback — [Interacting with Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search)
- [Snippet] A study summary says LLMs can turn attributed opinions into flat factual statements, and recommends verifying who made each claim and in what context — [Not Wrong, But Untrue review](https://www.themoonlight.io/review/not-wrong-but-untrue-llm-overconfidence-in-document-based-queries)

### Inferences
- Distinct states communicate more than one "no answer". A useful set for finance: not found in searched documents; found but ambiguous or conflicting; outside the corpus or date range; and citation failed checks. **Low to Medium.**
- Separating "not disclosed in this filing" from "not found by retrieval" matters but is hard. A safe wording is "not found in the documents searched", with a list of what was searched. **Low.**
- Harvey's "Not addressed" shows that a defined value for absence should exist. In a grid, blank is ambiguous, because it can mean not run, failed, or no evidence.
- A per-claim status from a deterministic check (quote found on the cited page, number matches) is more defensible than a model-generated confidence percentage. **Medium.**
- The attribution study applies directly to earnings calls. "Management expects" must not become "the company will", so speaker and document type should appear with the citation. **Low.**
- Partial answers should say what is missing, for example "FY2022 found, FY2023 missing", rather than presenting the found part as complete.

### Gaps
- How any product visually separates a supported claim from an unsupported one inside a single answer.
- Whether post-generation citation checks exist. A search summary attributed to Bloomberg's CTO a statement that checks confirm summaries match underlying text and citations line up, but I could not trace it to a specific page. A low-reliability site (aicerts.ai) described agents auditing citations and flagging ambiguous spans, unconfirmed by Bloomberg.
- Published error rates. No vendor's figure was found. Another search summary said Bloomberg withholds quantitative error rates, but the source was not identified.

## How outputs reach analyst workflows

### Takeaway
The main difference between tools is whether citations survive export. The strongest documented examples are AlphaSense's copy with citations and cited slides, Harvey's Excel export with review colours, and Rogo's cell-level links. Grid CSV export appears to be the weakest link for provenance.

### Cited Findings
- [Docs] AlphaSense: "Copy to Clipboard" keeps formatting and citations when pasted; Download gives a branded PDF; "Build Slides" creates slides where each bullet has a citation, exportable as editable .PPTX — [Interacting with Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search)
- [Docs] AlphaSense Grid exports through "Download Grid" as CSV, and single-cell text can be copied — [Leveraging Generative Grid](https://help.alpha-sense.com/hc/en-us/articles/41680141048979-Leveraging-Generative-Grid)
- [Secondary, provenance flag] Harvey exports tables to Excel, Word, or CSV. Excel exports can highlight verified and flagged cells and include Classify colours — [Using Review Tables](https://help-harvey.vercel.app/articles/ask-questions-directly-in-review-tables)
- [Vendor claim] Rogo exports to PowerPoint, Word, and PDF, and copy-paste retains tables, bullets, and structure (2025-12-15) — [Rogo](https://rogo.com/news/whats-new-november-2025)
- [Secondary] A Kleiner Perkins note, as cited by a reviewer, says Rogo agents deliver Excel, PowerPoint, and Word in a firm's house style. Rogo also claims cell-level source links and an in-place slide annotator — [Vantaige](https://vantaige.io/blog/rogo-ai-review-felix-investment-banking-2026). Kleiner is a Rogo investor, per the same review's description of its Series D role.
- [Snippet, Vendor claim] Rogo has a launch partnership for Microsoft Copilot in Excel — [Rogo](https://rogo.ai/news/announcing-our-partnership-with-microsoft)
- [Snippet, conflicting] Perplexity export is unclear: a webinar write-up describes Excel and PowerPoint export as a demoed, soon-to-be-released feature ([videotoblog](https://rmj.videotoblog.ai/perplexity-spaces-labs-comet-finance-alpha)). One guide says company financials export as CSV for free ([GPT Prompts](https://gptprompts.ai/how-to-use-perplexity-for-stock-research)), while a comparison site calls it stingy on data export ([FindMyMoat](https://www.findmymoat.com/vs/perplexity-finance-vs-sec-edgar-company-filings-full-text-search-search-filings)).
- [Docs] NotebookLM saved notes retain citations inside the product — [Google Help: Use chat](https://support.google.com/notebooklm/answer/16179559?hl=en)
- [Vendor claim] Bloomberg's page mentions Enterprise MCP and BQuant Assistant, but not Excel — [Bloomberg AI page](https://professional.bloomberg.com/products/bloomberg-terminal/ai/)

### Inferences
- Copy with citations gives the best return for a small tool: rich HTML on the clipboard with footnotes giving document, page, and quote. **Low.**
- CSV or Excel export with a `source` column per value (filing, period, page, quote) keeps provenance in the file, which a bare CSV loses. **Low** for CSV, **Medium** for .xlsx with a sheet of sources.
- Word export with footnotes is **Medium**. Editable PPTX generation is **High**, as is any Office add-in. Rogo-style live-model editing is **High** and out of scope for a small tool.
- Harvey's exported review colours are a low-cost idea worth borrowing: carry review state into the spreadsheet so a reviewer can see what was checked.
- Links back to a rendered page need a stable URL for each document and page, plus authenticated access. This is a small design decision that is best made early.

### Gaps
- Whether AlphaSense or Hebbia preserve citations in grid exports. CSV suggests not for AlphaSense, but this is unstated.
- Hebbia's export options; Bloomberg's ASKB export path; the format of citations in Rogo's Word output.

## What users praise or criticise

### Takeaway
Praise centres on time saved and fast checking; criticism centres on citation trust, inconsistency, and learning curve. Evidence is weak: there are few named users, many pages are vendor-adjacent, and there are no controlled comparisons. A consistent message is that citations help locate evidence but do not remove the need to check it.

### Cited Findings
- [Snippet] Hebbia praise: a former analyst reportedly cut a data-room summary from about 10 hours to about 2. This is second-hand, via a Contrary report citing a16z, an investor-adjacent source — [Contrary](https://research.contrary.com/company/hebbia)
- [Secondary, conflict] Hebbia criticism from G2: steep learning curve, and it may miss context or misread scope, so careful prompting and human review are needed. Rogo criticism from a Wall Street Oasis thread: inconsistent quality and slower performance in longer sessions. Relayed by a firm selling competing builds (2026-09-08) — [Neurons Lab](https://neurons-lab.com/articles/hebbia-vs-rogo/)
- [Secondary] Rogo: the reviewer calls it a real product with institutional deployments but warns that usage is not quality, that demos favour clean happy paths, and that pilots should use messy workbooks. It contains no direct user comments, and the author had no multi-month production seat. Vantaige also runs a Rogo directory card (2026-09-07) — [Vantaige](https://vantaige.io/blog/rogo-ai-review-felix-investment-banking-2026)
- [Snippet] 2025 Wall Street Oasis comments reportedly called earlier Rogo versions "mediocre and underwhelming". The fetched review said it contains no user comments, so this search summary conflicts with the page and should not be relied on — [Vantaige](https://vantaige.io/blog/rogo-ai-review-felix-investment-banking-2026)
- [Snippet, anecdotal] A NotebookLM user reported that sources attributed in a 60-page output built from 118 sources were all wrong, after which they suspected fabricated case studies. The stated cause was Gemini's own explanation, not confirmed by Google, so treat the cause as unknown — [r/NotebookLM snapshot](https://reddit.sentinel-team.org/subreddits/notebooklm/snapshots/2026-04-29T12%3A24%3A27.513748Z)
- [Snippet] An academic study summary lists hallucinated or un-clickable citations as a NotebookLM fact-checking problem — [Moonlight review](https://www.themoonlight.io/es/review/generative-ai-in-clinical-practice-novel-qualitative-evidence-of-risk-and-responsible-use-of-googles-notebooklm)
- [Snippet] A guide says NotebookLM citations help locate evidence but cannot replace reading the original for high-risk conclusions — [ToolNavs](https://toolnavs.com/en/article/1917-notebooklm-answer-doesnt-cite-or-doesnt-match-first-check-the-source-scope)
- [Secondary] Bloomberg's CTO says the tools will not make weak analysts strong. Coverage quoted only Bloomberg executives, so no independent user view was found. ASKB adoption ("over a third" of subscribers, "fastest-adopted") is vendor-reported — [beSpacific repost of Wired](https://www.bespacific.com/?p=124187); [IT Brief UK](https://itbrief.co.uk/story/bloomberg-widens-askb-access-with-chat-file-links)
- [Secondary, Vendor claim] Rogo usage figures (35,000+ daily users; 40,000+ professionals at 300+ institutions) are vendor- or investor-reported, and do not establish quality — [Vantaige](https://vantaige.io/blog/rogo-ai-review-felix-investment-banking-2026)

### Inferences
- The failure that destroys trust is a wrong or fabricated attribution discovered late, as in the 60-page report above. That favours checking citations at generation time over relying on users to click.
- Speed of verification is likely the core value. A measure for a small tool could be seconds from a claim to seeing its evidence.
- Learning-curve complaints about grid tools suggest starting with chat plus citations, and adding a grid only for repeated comparison tasks.
- A strong citation interface can raise unearned trust: clickable chips look verified whether or not the source supports the claim. So a link should not be presented as a verification.

### Gaps
- No independent benchmark of citation accuracy for any of the seven products.
- No primary banker or analyst commentary was read directly. G2, Wall Street Oasis, and Reddit content was seen only second-hand or through archived snapshots.
- Little independent analyst criticism of AlphaSense or Bloomberg. One unnamed review site reported AlphaSense missing nuance in management tone and Q&A pushback, but I could not attribute it to a specific page.
- Hebbia's accuracy claims, such as high SEC metric accuracy or 92% extraction from 10 contracts, appeared in search summaries as small-sample anecdotes and are excluded as findings.
