# Layout conventions in professional financial research tools

Scope: Bloomberg Terminal, FactSet, AlphaSense, Sentieo, S&P Capital IQ, Koyfin. Focus is equity research over filings.

Evidence labels used on every claim:

- **[V]** Verified. I read the source page or PDF text myself.
- **[S]** Search excerpt only. The claim came from a search result summary and the full page was not read, usually because it returned HTTP 403. Treat quotes marked [S] as second-hand.
- **[I]** Inferred by me. Not stated by any source.
- **(vendor)** The source is the vendor's own material, so it is marketing or self-description. Help-centre pages are vendor documentation: reliable on what a feature does, not on whether it is good.
- **(anecdotal)** Individual reviews or forum posts.

Access limits that affect all sections: every bloomberg.com and techatbloomberg.com page returned 403, as did wallstreetoasis.com, trustradius.com, help.bamsec.com and the Macquarie FactSet guide. I did not bypass those blocks. No r/SecurityAnalysis material surfaced at all.

## Workspace arrangement: panels, tabs, tiling, multi-monitor

### Takeaway
The shared convention is a persistent context (a loaded company or security) with many independent views around it. Bloomberg does this with up to four independent panels plus tabbed Launchpad views, FactSet with tabs and subtabs, Capital IQ with a company page and a left-hand section list, and Koyfin with a sidebar plus custom dashboards.

### Cited Findings
- [V] (vendor) Bloomberg: up to four panels appear at login. They are "independent workspaces that enable you to multi-task"; users move between them with the blue <PANEL> key or the Windows taskbar — [Bloomberg Getting Started guide, Duke copy](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [V] (vendor) Each Bloomberg panel has the same three parts: a toolbar (including the current loaded security and recently loaded securities), a command line, and a function area — [same guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [V] (vendor) The loaded security stays active on that panel until changed, so a series of functions can be run against it — [same guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [S] Users can run the four windows on one monitor or spread them across several — [Wikipedia mirror](https://en.wikipedia.com/wiki/Bloomberg_Terminal). Low-grade source; I found no current Bloomberg page saying this.
- [S] (vendor-derived) Launchpad (BLP <GO>) groups components into a panel, with tabs at the bottom of the panel; saved views can open at login and can be assigned per screen resolution per computer — [UNF tutorial](https://www.unf.edu/coggin/_files/ccb/certified.rf.Bloomberg-Tutorial-8-8-2023.pdf); [Bloomberg Terminal Essentials](https://www.bloomberg.com/professional/?p=81843)
- [S] FactSet workspaces are built from tabs and subtabs that can be customised to show only needed components; closed tabs can be restored from a plus icon — [Lethbridge QuickStart manual](https://www.ulethbridge.ca/sites/default/files/FactSetQuickStart_Manual%201%20of%202.pdf); [Macquarie guide](https://www.mq.edu.au/__data/assets/pdf_file/0003/1064136/factset-quick-start-guide-web-version.pdf)
- [S] FactSet workspaces can be saved online, and tabs and views can be reached by mouse or keyboard — [Rotman guide](https://inside.rotman.utoronto.ca/financelab/?p=17993)
- [S] FactSet's Snapshot sits under the Company/Security tab in an Overviews group with Comps, Capital Structure and ESG, and shows key statistics, business description and performance against a benchmark — [Babson guide](https://www.babson.edu/media/babson/assets/cutler-center/Equity-Screening-and-Charting.pdf)
- [V] (vendor) Capital IQ's company tearsheet puts "all the relevant information on a company" in a left bar (Financials, Estimates, Transactions and so on) — [S&P user guide, CBS copy](https://www.cbs.dk/sites/default/files/2025-11/sp_capital_iq_-_user_guide.pdf). Note the PDF is marked not for public distribution, though a university hosts it openly, so paraphrase rather than reproduce it.
- [V] (vendor) Koyfin uses a left-hand navigation in which every feature has a 2-3 letter code — [Koyfin hotkeys help](https://koyfin.com/help/hotkeys-and-custom-shortcuts)
- [V] (vendor) Koyfin users build dashboards from widgets such as watchlists, charts and news feeds, each dashboard reachable by a custom shortcut — [same page](https://koyfin.com/help/hotkeys-and-custom-shortcuts)
- [S] (vendor) AlphaSense's Notebook opens in a split-view window beside research — [AlphaSense help via search](https://help.alpha-sense.com/hc/en-us/articles/41815509396371-Maximizing-Your-Monitoring-Tools-in-AlphaSense). Exact source article among the AlphaSense results not confirmed.

### Inferences
- [I] "One entity in context, many views of it" is the strongest cross-tool layout convention. An analyst expects the company to persist while they switch between filing, financials and notes.
- [I] Bloomberg panels are independent by design because analysts run parallel tasks. Linked panes alone would not replace that.
- [I] The web tools (Koyfin, AlphaSense) replace free window tiling with a sidebar, dashboards and a split view. This suggests that a browser product can get by without full tiling if the document-plus-notes split is good.

### Gaps
- No primary source on FactSet's own multi-monitor or window behaviour.
- No usage data on how many monitors equity analysts really use. Everything I found on this is a capability statement.
- Sentieo's workspace layout: no usable source.
- Current Terminal behaviour may differ from the guide, which is an older student edition (undated in the text I read).

## Reading filings: viewer layout, contents, highlighting, in-document search, redlining

### Takeaway
The best-documented reader is AlphaSense: a left Keyword Hits pane beside the full document, with a header of tools. Year-over-year redlining is documented on AlphaSense and Sentieo (and BamSEC), with AlphaSense using green, red and blue markup. Table of contents behaviour is poorly documented publicly across all six tools.

### Cited Findings
- [V] (vendor) AlphaSense's viewer has three parts: a Keyword Hits pane (search terms and Smart Synonyms; choosing a snippet jumps to that section; a proximity window shows nearby context; the pane can collapse), the full document, and a Document Header holding actions — [AlphaSense Reviewing Documents](https://help.alpha-sense.com/hc/en-us/articles/52886436185363-Reviewing-Documents-in-AlphaSense)
- [V] (vendor) AlphaSense viewer tools: Copy Document Link, Download Document, Play Transcript, Add to Grid, Ask in Doc, Zoom, Share, Print, Bookmarks, Highlights, Tags, Notes. For specific document types only: Sentiment, Table Clipper, View in Tables, View Blackline, View Changes, Jump to — [same page](https://help.alpha-sense.com/hc/en-us/articles/52886436185363-Reviewing-Documents-in-AlphaSense). "Jump to" may be the section navigation, but the page does not define it.
- [V] (vendor) AlphaSense blacklining: a Show Blackline button at the upper right of the viewer compares the latest filing with the prior period's. Additions are green, deletions red, changes blue. It covers proxies, 10-Ks and 10-Qs; Hide Blackline removes the markup — [AlphaSense blacklining help](https://help.alpha-sense.com/hc/en-us/articles/41877819090579-Track-Changes-Between-Major-Filings-with-Blacklining). Naming differs between pages: this one says "Show Blackline" and the viewer page says "View Blackline".
- [S] Sentieo offered redlining to compare language between filing periods, highlighting changes in guidance, MD&A, risk factors and other sections — [TrustRadius listing](https://www.trustradius.com/products/sentieo); also listed as a document search feature — [Celent profile](https://www.celent.com/solutions/554941981)
- [S] AlphaSense acquired Sentieo in May 2022 — [company profile](https://ghost.bitscale.ai/sentieo-an-alphasense-company/); [Neudata report](https://www.neudata.co/alternative-data-news/investment-research-platforms-alphasense-sentieo-merge)
- [S] (vendor) Sentieo's web clipper saved web articles and PDFs to its Notebook, with annotation and highlights across devices — [Chrome Web Store listing](https://chrome.google.com/webstore/detail/sentieo-web-clipper/cjmdimmobfkpcglpdbbpgfendbldabpd/reviews)
- [S] BamSEC, a filings-focused comparison point outside the assigned list, has a help page for generating redlines in the browser — [BamSEC help](https://help.bamsec.com/docs/compare-filings). Details were not readable (403).
- [S] (vendor) Capital IQ Pro: clicking a filing or transcript opens a Document Viewer — [October 2025 release notes](https://capitaliq.spglobal.com/releasenotes/announcements/october-2025-capital-iq-pro-release-notes)
- [V] (vendor) Capital IQ: clicking an underlying figure opens the latest report the data came from — [S&P user guide](https://www.cbs.dk/sites/default/files/2025-11/sp_capital_iq_-_user_guide.pdf)
- [S] FactSet's Filings Wizard searches and downloads financial tables across companies and periods from the filings tab — [Financial Edge lesson](https://felix.fe.training/video-lesson/lesson/factset-workstation/?video=2520)
- [S] (vendor-derived) FactSet's Document Search draws on calls, filings and news with source-linked auditability; reported expansion to over 85,000 users of its AI beta — [Pulse news aggregator](https://www.pulse.bot/finance/news/factset-rolls-out-ai-document-search-to-85000-analysts-boosting-financial-productivity-2a7e137c-09ff-4f14-92c7-016ffa4e077e). Aggregator; not checked against FactSet.
- [V] (vendor) Koyfin transcripts are in "News, Filings & Transcripts", grouped by year and tagged by event type, with participants listed at the top split into executives and sell-side analysts. That page tells users to search with the browser's Find and save through Print to PDF — [Koyfin transcripts help](https://www.koyfin.com/help/transcripts). **Conflict:** another Koyfin page describes a built-in "Highlight Terms" button that marks every instance of a term — [Koyfin master transcript search](https://koyfin.com/help/master-transcript-search) ([S]). The second is probably newer, but neither date was confirmed.

### Inferences
- [I] The core reading pattern is hits on one side and the source on the other, with hits acting as jump links. It makes the reader a search-result navigator as well as a page view.
- [I] Redline colours are close to a convention: green for added and red for removed is documented only for AlphaSense here, and it resembles common legal blackline practice. Blue for "changed" is AlphaSense-specific as far as I can confirm.
- [I] Redlining is valued because the analyst's question on a repeat filing is what changed, since most 10-K text carries over from year to year. No source quantified this.
- [I] Reading tools expose section-level language (MD&A, risk factors), so section jumping matters more than a generic page scroll.

### Gaps
- Table of contents: I found no documentation of a filing contents sidebar for any of the six tools. AlphaSense's "Jump to" is the nearest hint. This is a documentation gap, and it does not show that the feature is absent.
- Whether AlphaSense can compare arbitrary periods, and whether its redline is inline or side by side: the help page is silent.
- Bloomberg filing reading (function names, viewer layout, redlining): no source found. My searches returned Excel material only.
- Koyfin filing viewer: no help page found describing one.
- FactSet filing viewer layout and redlining: no source found.

## Density: amount on screen, type, spacing, dark backgrounds, colour

### Takeaway
The vendor rationale is that complexity is managed, not removed: consistency across functions means a learned screen transfers to all others. In Bloomberg, colour is a functional code (amber means editable, red bar means function menu, red and green mean market direction). No source I could read gives measured font sizes or a primary explanation for the black background.

### Cited Findings
- [V] (vendor) Bloomberg: amber fields mark what the user can change ("editable-form elements, text and data input areas and drop-down lists") — [Getting Started guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [V] (vendor) Bloomberg: a red bar at the top of each function holds its title, menus and page number. Hovering shows a white outline on clickable items, numbers for topical links, and highlighting for buttons and tabs — [same guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [V] (vendor) "Bloomberg functions use common screen elements that work in similar ways. Once you learn about these elements, you can use any function." — [same guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [S] (vendor) Bloomberg CTO Shawn Edwards: "We're hiding complexity". The stated goal is concealing growing data complexity to avoid confusion or workflow disruption, with small interface changes rolled out daily because even small changes can disrupt users — [Tech at Bloomberg](https://www.bloomberg.com/company/stories/how-bloomberg-terminal-ux-designers-conceal-complexity)
- [S] (vendor) Bloomberg publishes a UX article on consistency — [Consistency: More than just a buzzword](https://www.bloomberg.com/ux/2020/08/11/consistency-more-than-just-a-buzzword/). Content not read (403).
- [V] Opposing view: Dominique Leca (2010, opinion) calls "black background color and yellow and orange text" flaws and argues users "take pride" in the complex interface: "The more painful the UI is, the more satisfied these users are." He quotes Bloomberg's CEO: "We have to be religiously consistent", and calls the Terminal "the perfect example of a lock-in effect" — [UX Magazine](https://uxmag.com/articles/the-impossible-bloomberg-makeover). The "ethnographic studies" he refers to are not cited, so this is a thesis, not evidence.
- [S] (vendor) Bloomberg's default uses red and green for market direction, which is hard for users with colour vision deficiency. Its research found these users distinguished alternative or high-contrast colours better; alternate schemes exist and are set through PDFU COLORS <GO> — [Designing the Terminal for colour accessibility](https://www.techatbloomberg.com/blog/designing-the-terminal-for-color-accessibility/); [Bloomberg accessibility](https://www.bloomberg.com/ux/accessibility/)
- [S] Matthew Carter created a font for the Terminal in 2007, according to an old mirror — [Wikipedia mirror](https://wikipedia.classicistranieri.com/en/articles/m/a/t/Matthew_Carter_f81b.html); a GitHub theme names it Bloomberg Prop Unicode N — [github.com/jx22/berg](https://github.com/jx22/berg). Both weak.
- [S] (vendor) Koyfin offers dark mode in Appearance and suggests browser zoom to fit more content — [Koyfin getting started](https://koyfin.com/help/getting-started-with-koyfin)

### Inferences
- [I] A reader who knows Bloomberg will read amber as "input", so a dark UI that uses amber decoratively would conflict with that habit, at least for Terminal users.
- [I] The density argument is about repetition: a daily user prefers more on one screen because they already know the layout, which is why consistency matters more than whitespace. This fits both the Bloomberg consistency line and Leca's critique, and they differ mainly on whether it is good.
- [I] Red and green alone are not a safe code. Bloomberg itself had to add alternates, so direction should also be carried by a sign or parentheses.

### Gaps
- No measured font sizes, row heights or spacing for any tool.
- No primary Bloomberg statement on why the background is black. The usual CRT-history explanation appeared in no source I could verify, so I have left it out.
- No FactSet, Capital IQ, or AlphaSense information on density or theme.
- No Koyfin colour conventions beyond the dark mode toggle.

## Tables and numbers: alignment, units, negatives, period headers, tabular figures

### Takeaway
The conventions are general finance and typesetting practice, not vendor-specific: right-aligned numbers, left-aligned labels, parentheses for negatives, a table-level unit note, and fixed-width digits. I found no vendor documentation specifying them.

### Cited Findings
- [S] Numeric data right-aligned and text labels left-aligned; rules for subtotals and totals — [Slidebazaar number formatting](https://slidebazaar.com/blog/the-number-formatting-rules-for-polished-financial-presentations). Exact article among results not confirmed. Low authority.
- [S] Right alignment helps compare values at the same precision — [NHS England dashboard guide](https://nhsengland.github.io/data-viz-community-of-practice/dashboard_design/tables)
- [S] Parentheses are "occasionally used instead of the minus sign in tabular matter (e.g., spreadsheets)" for negatives — [Chicago Manual of Style Q&A](https://www.chicagomanualofstyle.org/qanda/data/faq/topics/Numbers/faq0011.html)
- [S] Negatives in financial reports are also usually red — [Sisense forum](https://community.sisense.com/forum/widget-dashboard-scripts-40/topic/financial-formatting-for-pivot-tables-on-linux-4141/) (anecdotal)
- [S] The closing bracket breaks digit alignment unless space is reserved for it in every cell — [AccountingWEB thread](https://www.accountingweb.co.uk/node/104716) (anecdotal); CaseWare has a setting to align digits regardless of brackets — [CaseWare docs](https://documentation.caseware.com/latest/Financials/en/Content/Firm_Topics/Branding/Logos_and_Formatting/r_Logos_and_Formatting_Other.htm)
- [S] A unit note such as "in thousands" applies to every number in the table and is lost easily in extraction — [imagetotable.ai](https://imagetotable.ai/blog/financial-statement-extraction-validation)
- [V] CSS `tabular-nums` makes figures "all of the same size, allowing them to be easily aligned like in tables" (OpenType `tnum`) — [MDN font-variant-numeric](https://developer.mozilla.org/en-US/docs/Web/CSS/font-variant-numeric)
- [V] (vendor) Capital IQ: clicking a financial item shows data standardisation details — [S&P user guide](https://www.cbs.dk/sites/default/files/2025-11/sp_capital_iq_-_user_guide.pdf)

### Inferences
- [I] Tables in an analyst tool should keep the filing's scale note with the table, since a pasted figure without "in millions" is wrong by orders of magnitude.
- [I] Parentheses plus right alignment requires reserving the bracket's width or using a hanging closing bracket; this is the detail that makes a table look amateur.
- [I] Analysts will notice whether a figure is as-reported or standardised, as Capital IQ's drill-down exists to show exactly that.

### Gaps
- No vendor documentation on number formatting, and no primary source on fiscal-period header conventions (FY2024A, 2025E, Q3 FY25, calendarisation). This convention is widely assumed but I have no citation for it here.
- No screenshots were analysed, so no per-tool table layouts are confirmed.

## Keyboard use: command lines, shortcuts, how central

### Takeaway
Bloomberg is keyboard-first by construction, and Koyfin uses a similar pattern with a slash command bar and short mnemonic codes. The pattern is ticker, then function code, then go. Autocomplete makes the command line a search box, so codes can be learned gradually.

### Cited Findings
- [V] (vendor) The Bloomberg keyboard has red stop keys, green action keys and yellow market sector keys. Securities load as, for example, `IBM US <EQUITY> <GO>` — [Getting Started guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [V] (vendor) Autocomplete "makes the Bloomberg Terminal entirely discoverable from the command line" — [same guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [V] (vendor) Bloomberg menus can be reached from a Menu button, the <MENU> key (which also moves up the hierarchy), or a yellow key, and on-screen options are labelled with numbers so "Number <GO>" navigates using only the keyboard — [same guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [V] (vendor) Koyfin: `/` opens the search box. `/myw` plus Enter opens Watchlists. Ticker, Enter, then a code (for example AAPL then `ts`) opens that company's transcripts. Forgotten codes can be searched by feature name — [Koyfin hotkeys](https://koyfin.com/help/hotkeys-and-custom-shortcuts)
- [V] (vendor) Koyfin users can assign custom codes to chart templates, dashboards and financial analysis templates — [same page](https://koyfin.com/help/hotkeys-and-custom-shortcuts)
- [S] (vendor) Koyfin describes a shortcut-driven command bar for finding securities and charts — [Koyfin command bar help](https://koyfin.com/help/command-bar-search)
- [S] Capital IQ is reported as much easier than Bloomberg for a new user (anecdotal) — [Wall Street Prep comparison](https://wallstreetprep.com/knowledge/bloomberg-vs-capital-iq-vs-factset-vs-thomson-reuters-eikon); attribution to a specific result is not confirmed.

### Inferences
- [I] Bloomberg's sequence (subject, then action) means the command line sets context first. Koyfin's similar sequence suggests the convention is transferable to a browser and to web-native users.
- [I] Slash or Ctrl+K style entry with autocomplete gives power users speed and lets novices type plain words, which is the same dual path Bloomberg describes.
- [I] Two-tier use exists: experts use codes, and newcomers use the mouse. Capital IQ's easier reputation suggests a click-first layout is an accepted alternative for occasional users.

### Gaps
- FactSet shortcuts: my search returned nothing relevant, and only a university guide confirms keyboard shortcuts exist.
- AlphaSense and Capital IQ shortcuts: not found.
- How much analysts really use codes versus the mouse: no data.

## Watchlists, saved searches, alerts, notes: where they live and how they connect

### Takeaway
AlphaSense has the clearest model, and the watchlist is a reusable filter applied to search. A saved search can carry an alert, and notes and highlights attach to documents. Elsewhere, watchlists are monitoring objects with custom columns, as in Koyfin and Capital IQ.

### Cited Findings
- [S] (vendor) AlphaSense searches are saved under a name, with an optional alert, and appear in My Searches & Alerts, where criteria and frequency can be edited or the search shared. Sharing includes the watchlist companies in the criteria — [Save Searches and Alerts](https://help.alpha-sense.com/hc/en-us/articles/41815267178899-Save-Searches-and-Create-Email-Alerts-in-AlphaSense)
- [S] (vendor) Alert emails carry highlighted insights, context and direct links back to the platform — [same article](https://help.alpha-sense.com/hc/en-us/articles/41815267178899-Save-Searches-and-Create-Email-Alerts-in-AlphaSense)
- [S] (vendor) AlphaSense watchlists are created from a Watchlist filter beside the ticker bar and can be overlaid on any theme search — [monitoring help](https://help.alpha-sense.com/hc/en-us/articles/41815509396371-Maximizing-Your-Monitoring-Tools-in-AlphaSense)
- [S] (vendor) AlphaSense highlights take a colour and custom labels, which are private or team-shared. Deleting a tag removes the label-to-colour mapping and leaves highlights in place. Documents can be filtered by tag or colour — [highlight tags help](https://help.alpha-sense.com/hc/en-us/articles/41816174285459)
- [V] (vendor) In the AlphaSense viewer, users can create a note or add document content to an existing one, and Bookmarks, Highlights and Tags are all document-level tools — [Reviewing Documents](https://help.alpha-sense.com/hc/en-us/articles/52886436185363-Reviewing-Documents-in-AlphaSense)
- [S] (vendor) Koyfin watchlists let users group instruments and add summary rows or notes — [Koyfin watchlists](https://koyfin.com/features/watchlists); custom columns with notes and labels came to dashboards in a 2020 release — [v3.0 notes](https://koyfin.com/help/release-notes/release-notes-v3-0)
- [V] (vendor) Koyfin's `/myw` code reaches Watchlists, and watchlists can be widgets in dashboards — [Koyfin hotkeys](https://koyfin.com/help/hotkeys-and-custom-shortcuts)
- [V] (vendor) Capital IQ lists Watch Lists for monitoring markets, and lets users add company events to Outlook from an Events Calendar — [S&P user guide](https://www.cbs.dk/sites/default/files/2025-11/sp_capital_iq_-_user_guide.pdf)
- [S] (vendor) Sentieo's Notebook captured web articles and PDFs — [Chrome listing](https://chrome.google.com/webstore/detail/sentieo-web-clipper/cjmdimmobfkpcglpdbbpgfendbldabpd/reviews)

### Inferences
- [I] Treating a watchlist as a filter rather than just a list is the key structural idea: it joins monitoring and search.
- [I] Alert emails linking back to the highlighted passage show the expected unit of attention is the passage, not the document. Notes and pins should link at that level too.
- [I] Colour-coded highlight tags are a lightweight taxonomy, which suggests that analysts tag by theme while reading rather than filing into folders afterwards.

### Gaps
- Bloomberg and FactSet watchlists, alerts and notes: no usable source. Bloomberg's alerts and portfolio functions were not surfaced by my searches.
- How Sentieo's Notebook survives in AlphaSense today: unconfirmed.

## Exporting to Excel and copying with source attribution

### Takeaway
Excel is the shared destination, and the audit trail back to source is the distinguishing feature. Capital IQ documents a right-click from cell to calculation to source document. Bloomberg's add-in is strong on data, but it is limited by licence and download caps.

### Cited Findings
- [V] (vendor) Capital IQ's Excel plug-in: right-click to audit financials, reaching the same calculation details as on the platform, then hyperlinks to the source document. More than 180 templates and a formula builder are also claimed — [S&P user guide](https://www.cbs.dk/sites/default/files/2025-11/sp_capital_iq_-_user_guide.pdf)
- [S] (vendor) The S&P brochure says the plug-in lets you click through to audit data items in Excel and link back to the source document — [S&P Capital IQ brochure](https://www.spglobal.com/content/dam/spglobal/mi/en/documents/general/S-P-Capital-IQ-Platform-Brochure.pdf)
- [S] (vendor) For Visible Alpha data specifically, right-clicking a cell using `=SPG` and choosing Audit Data shows the source — [April 2025 release notes](https://capitaliq.spglobal.com/releasenotes/announcements/april-2025-capital-iq-pro-release-notes)
- [V] (vendor) Bloomberg's Excel Add-in delivers data for custom analysis, with guided Data Wizards including one for financial statements and estimates. "All data must remain on a licensed Bloomberg workstation." — [Getting Started guide](https://library.fuqua.duke.edu/docs/Bloomberg-Getting-Started-Guide-for-Students-English.pdf)
- [S] Bloomberg formulas: BDP for current data, BDH for history; daily and monthly download caps return errors such as #N/A Dly Lmt — [university guides, for example BYU](https://guides.lib.byu.edu/bloomberg/ExcelAdd-In); [Penn](https://guides.library.upenn.edu/bloomberg/excel)
- [S] "N/A Review" in Excel signals the monthly limit, per one library — [Bloomberg library FAQ](https://libanswers.st-andrews.ac.uk/faq/273002). Exact source among those results not confirmed.
- [S] (anecdotal) FactSet's Excel add-in is called user friendly "with the ability to audit" by one reviewer, and "clunky, and broken" by another — [G2 FactSet reviews](https://g2.com/products/factset-investment-research/reviews). Formulas are "not constructed in an intuitive way" — [TrustRadius FactSet reviews](https://www.trustradius.com/products/factset/reviews)
- [V] (vendor) AlphaSense lists Table Clipper and View in Tables for supported documents, plus Copy Document Link. There is no separate export tool on the page; Download and Print are the nearest — [Reviewing Documents](https://help.alpha-sense.com/hc/en-us/articles/52886436185363-Reviewing-Documents-in-AlphaSense)
- [S] (vendor) AlphaSense Table Tools give "spreadsheet-style visualizations directly from company filings" — [AlphaSense November releases](https://help.alpha-sense.com/en/articles/6788843-november-releases). Exact source not confirmed.
- [S] (vendor) Koyfin offers download of financial and chart data to CSV or Excel; I found no export of filing or transcript text — [Koyfin blog and help results](https://www.koyfin.com/help/topic/functionality)

### Inferences
- [I] The convention to match is two-way provenance: a number leaves with a route back to the page it came from. This is the closest finance analogue to inline citations in a document copilot.
- [I] Filing tables are the natural export unit. Table Clipper and FactSet's Filings Wizard both treat the table, rather than the passage, as the object.
- [I] Licensing, and not technology, shapes Bloomberg's export limits, so a tool over public filings has an unusual freedom here. Public filings carry no such licence restriction, though this needs checking for any licensed content.

### Gaps
- Copy-with-citation for text passages: I found no tool documenting a "copy with source" action. Copy Document Link is the nearest documented feature.
- Bloomberg table export details from individual functions: not found.
- FactSet add-in audit steps: only anecdotal statements found.

## What analysts complain about

### Takeaway
Across these tools the complaints are speed, Excel formula pain, data errors, learning curve and price. Public complaints specifically about filing-reading layouts are rare. The evidence here is thin and anecdotal, and Bloomberg and CapIQ complaints are under-represented.

### Cited Findings
- [S] (anecdotal) FactSet: "My biggest complaint is it runs incredibly slow on my computer, requires a client, and strange data inaccuracies." — [WSO thread](https://www.wallstreetoasis.com/forum/off-topic/what-do-you-hate-about-factset-reps-visiting-my-office)
- [S] (anecdotal) Private equity VP: FactSet is "Much better than CapIQ" but still slow — [Autobound repost](https://www.autobound.ai/companies/factset/signals/private-equity-vp-says-factset-is-much-better-than-capiq-but-168e6cbd). Third-party repost of unknown origin.
- [S] (anecdotal) FactSet Excel pulls are "sometimes difficult to write, especially vs. CapIQ or Bloomberg Terminal" (reviewer who switched from CapIQ) and formulas "too often require assistance from help desk" — [TrustRadius](https://www.trustradius.com/compare-products/factset-vs-capital-iq); [TrustRadius reviews](https://www.trustradius.com/products/factset/reviews)
- [S] (anecdotal) FactSet filing dates "are often erroneously pulled forward" — [TrustRadius reviews](https://www.trustradius.com/products/factset/reviews). This is a reader-trust problem and is the most filing-specific complaint found.
- [S] (anecdotal) The same review set praises FactSet's navigation and ease of finding filings — [TrustRadius reviews](https://www.trustradius.com/products/factset/reviews). Some reviewers rate AlphaSense's filing search above FactSet's, while calling FactSet's Excel integration more robust — [TrustRadius comparison](https://www.trustradius.com/compare-products/alphasense-vs-cb-insights-vs-factset)
- [S] (anecdotal) Individual Bloomberg terminals are out of reach for most analysts, forcing use of more than one platform — [WSO thread](https://www.wallstreetoasis.com/forum/off-topic/what-do-you-hate-about-factset-reps-visiting-my-office)
- [S] Bloomberg is seen as strongest in real-time data, news and chat, but for comps and modelling alone "not a great buy"; Capital IQ as the banker's staple; FactSet as favoured by buy-side analysts — [Wall Street Prep](https://wallstreetprep.com/knowledge/bloomberg-vs-capital-iq-vs-factset-vs-thomson-reuters-eikon); attribution among comparison results not confirmed. Training vendor, so not neutral.
- [S] Capital IQ Pro seats quoted at $13k-$30k per user per year — [Multiples comparison](https://multiples.vc/compare/capital-iq-alternatives/md). Competitor page; unverified.
- [S] (anecdotal) Bloomberg data export failures on shared terminals are a recurring library help topic, and one user asks whether export is impossible on a shared terminal — [EUR library](https://libguides.eur.nl/blogs/edsc-manuals/blog/Bloomberg-doesnt-export-to-Excel); [r/bloomberg mirror](https://pol1.lr.ggtyler.dev/r/bloomberg/comments/1h7thq5/bloomberg_and_excel_api_edu_policies/m0xw6v4/?context=3)
- [V] Interface as status and lock-in critique of Bloomberg (2010 opinion) — [UX Magazine](https://uxmag.com/articles/the-impossible-bloomberg-makeover)

### Inferences
- [I] Most complaints are about trust and friction (wrong dates, slow screens, hard formulas), not about density. This suggests analysts tolerate dense interfaces if they are fast and correct.
- [I] Analysts commonly use several tools together, so a new tool does not need to replace a terminal. It needs to fit the workflow, especially getting data out to Excel.
- [I] The lack of filing-layout complaints probably reflects where reviewers write, not satisfaction with those layouts.

### Gaps
- No readable r/SecurityAnalysis content, and only excerpts from WSO. Treat this section as a sample, not a survey.
- No sourced Bloomberg complaints from practising equity analysts about the interface.
- No Capital IQ or AlphaSense complaint evidence of comparable quality. AlphaSense pricing and search-noise complaints were not surfaced.
- Koyfin: no complaints gathered, so its modern-comparison role here rests on vendor material only.
