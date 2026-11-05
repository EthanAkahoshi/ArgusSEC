# Interface design for verifying AI answers and for sustained analytical reading

Tags used on every finding:

- **Source type:** PEER = peer-reviewed paper. PREPRINT = not confirmed as peer-reviewed. PRACT = practitioner advice or a standard.
- **Strength:** STRONG = meta-analysis or several concordant experiments. MODERATE = one or two good experiments, or a consistent series from one lab. WEAK = small, lab-only, off-domain, or a single study. OPINION = expert judgment with no study behind it.
- **Verification:** VERIFIED-FULL = I read the paper's text. VERIFIED-ABS = abstract or abstract-level record only. SECONDARY = reported by another source; the original was not read.
- **Inferred claims** appear only under "Inferences". Everything under "Cited Findings" is sourced.

No study found in this research used equity analysts as participants. Every application to analysts is inferred.

## What HCI research shows about citations and trust in AI answers

### Takeaway
Citations raise trust even when they are random, and most users do not open them. When people do check, trust falls. The cited sources are often wrong too, so a visible citation is not evidence of correctness. Verification rises when a claim conflicts with the user's prior view and when checking is cheap.

### Cited Findings

Peer-reviewed

- Trust was significantly higher when citations were present, even when they were random, and significantly lower when participants actually checked them. Design: live Q&A with 0, 1 or 5 citations, relevant or random. The abstract gives no effect sizes. **PEER (AAAI 2025), MODERATE, VERIFIED-ABS** — [Ding et al.](https://arxiv.org/abs/2501.01303)
- A search excerpt of the same paper says only 193 (9.77%) of answers with references were manually checked. I did not confirm this in the full text. **PEER, MODERATE, SECONDARY** — [Ding et al. PDF](https://arxiv.org/pdf/2501.01303)
- Verification rates were below 25% across nine systems. The best case was 22% hover and 12% click. Hovers exceeded clicks. Satisfaction stayed high (mostly above 4.0), and participants often agreed with answers without viewing references, even on systems with weaker references. N=12 undergraduates, preliminary, CHI Extended Abstracts, which are lightly reviewed. **PEER (CHI EA 2026), WEAK, VERIFIED-FULL** — [Ouyang and Narechania](https://arxiv.org/pdf/2604.15326)
- In a within-subjects study (N=26 NASA scientists and engineers), a claim-evidence interface lowered trust against a sentence-citation baseline (4.22 vs 3.68 of 7, p=.015, d=0.44), but reliance did not change (edit similarity .73 vs .75, n.s.). Usability was also lower (5.05 vs 4.48, p=.026). The authors call this a "trust-behavior gap". 12 of 38 participants were excluded, and the study reports no user-level error detection. **PEER (ACM DL listing; venue not stated in what I read), WEAK, VERIFIED-FULL** — [PaperTrail](https://arxiv.org/html/2602.21045v1)
- Attribution Gradients unfolds a citation in stages. In a lab study (n=15) claims revised with it were graded higher overall than with a chat-with-papers baseline (4.00 vs 2.87, p=.004), and more faithful to the evidence (4.00 vs 2.87, p=.008) and more correct (4.13 vs 3.07, p=.007). Differences survived Holm-Bonferroni correction. The measure is the quality of written claims, not error catching, and the baseline is another tool rather than a plain citation list. **PEER (UIST 2026), WEAK, VERIFIED-FULL** — [Kambhamettu et al.](https://arxiv.org/pdf/2510.00361)

Preprint and audit evidence

- Users of answer engines hovered about 2 sources on average, against about 12 hovered and 4 clicked and analyzed in traditional search (21 participants across three engines, 7 per engine). Checking followed motive: on questions that contradicted the participant's stance, mean clicks were 2.95, against 0.48 on aligned questions. **PREPRINT (arXiv v1; 24 participants including 3 pilots), WEAK, VERIFIED-FULL** — [Narayanan Venkit et al.](https://arxiv.org/pdf/2410.22349)
- An automated audit of three answer engines found 23–32% of statements unsupported by listed sources and citation accuracy of about 49–68%. This was measured on 2024 systems, and citation-accuracy scoring is automated. **PREPRINT, MODERATE for the existence of the problem, VERIFIED-FULL** — [Narayanan Venkit et al.](https://arxiv.org/pdf/2410.22349)

Conflicting evidence

- A researcher survey reported about 75% saying they regularly click through linked sources in AI summaries. This is self-report and conflicts with the logged behavior above. Observed behavior should win. **Non-peer-reviewed news report, WEAK, SECONDARY** — [APS News](https://www.aps.org/apsnews/2026/10/era-chatbots-researchers-trustworthy-answers)

### Inferences
- A citation works as a trust signal first and a verification tool second. A citation-first product should assume the badge alone inflates confidence.
- Lower trust after checking is correlational in Ding et al. It may mean checking reveals problems, or that doubtful users check more. The direction of cause is unknown.
- Analysts have professional accountability that undergraduates and crowd workers lack, so their base checking rate is probably higher. No study here tests that.
- Motive-driven checking suggests a risk for analysts: claims that fit an existing thesis will get the least scrutiny, which is the confirmation-bias case that matters most.

### Gaps
- No study of checking rates among finance professionals, or in any setting where checking is part of the job.
- No head-to-head measure of time-to-verify by citation format (inline marker, card, side panel).
- The eye-tracking study on layouts is covered under the split-screen question, from an excerpt only.

## Which designs reduce overreliance on AI

### Takeaway
The strongest result is about cost: explanations help when they make checking cheaper than doing the task. Signals of doubt, such as first-person hedges or low-confidence flags, have the best evidence. Highlights that make an answer look supported can backfire. Cognitive forcing works but is disliked, and its gains concentrate among people who enjoy effortful thinking.

### Cited Findings

Verification cost

- Five studies (N=731, maze task, simulated AI): overreliance varied with task difficulty, explanation difficulty and pay. The authors treat reliance as a strategic cost-benefit choice, and propose that null results in earlier work may come from explanations that did not reduce verification cost. **PEER (CSCW 2023), MODERATE, VERIFIED-ABS** — [Vasconcelos et al.](https://arxiv.org/abs/2212.06823)
- Turn-by-turn explanations did not reduce overreliance at any maze difficulty, because checking them was as hard as solving the maze. **Press summary of the same paper, SECONDARY** — [Stanford HAI](https://hai.stanford.edu/news/ai-overreliance-problem-are-explanations-solution)
- A review argues explanations are useful only to the extent that they let a person verify the prediction. Exceptions that reached complementary performance include rationale spans for trivia and Wikipedia Q&A, and path highlights in mazes. Span highlighting works for factoid Q&A from trusted sources because the span alone allows verification. The authors also state that most tasks do not allow easy verification. **PEER status not confirmed from what I read (arXiv v4), MODERATE as a synthesis, VERIFIED-FULL** — [Fok and Weld](https://ar5iv.labs.arxiv.org/html/2305.07722)
- Across studies, explanations did not beat simpler strategies such as showing AI confidence, and they raised acceptance of recommendations regardless of correctness. **PEER (CHI 2021), MODERATE, VERIFIED-ABS** — [Bansal et al.](https://arxiv.org/abs/2006.14779)

Showing uncertainty

- Pre-registered experiment (N=404, medical questions). First-person hedging raised accuracy from 63.9% to 72.8% (p<.01) and lowered agreement from 80.9% to 74.8% (p<.05). General, impersonal wording was weaker and not significant (67.9%). On questions where the AI was wrong, accuracy was 33.0% in control and 47.8% with first-person hedging, against 64.7% with no AI at all, so overreliance fell but did not vanish. Time was unchanged. Caveats: the AI was fictional and about 50% accurate, and the over/underreliance breakdown was exploratory. **PEER (FAccT 2024), MODERATE, VERIFIED-FULL** — [Kim et al.](https://ar5iv.labs.arxiv.org/html/2405.00623)
- Experiment 1 (N=90): LLM search took about half the time of traditional search (1.6 vs 3.4 minutes). Accuracy was equal on easy tasks, but on the task where the LLM tended to err it fell to 47% against 93%. **PEER (CHI 2025), MODERATE, VERIFIED-FULL** — [Spatharioti et al.](https://dangoldstein.com/papers/spatharioti_rothschild_goldstein_hofman_LLM_Search_CHI25.pdf)
- Experiment 2 (N=120): color-coding numbers by model confidence raised accuracy on the error-prone task from 26% to 58% (red and green) and 53% (red only). Most of the gain came from follow-up queries prompted by the flags, at some cost in time. Consumer task, MTurk, one error-prone task, GPT-3 token probabilities. A pilot found schemes with more than two colors less effective. The authors note that generating calibrated confidence is technically hard. **PEER (CHI 2025), MODERATE, VERIFIED-FULL** — [Spatharioti et al.](https://dangoldstein.com/papers/spatharioti_rothschild_goldstein_hofman_LLM_Search_CHI25.pdf)
- In code completion, highlighting low generation probabilities gave no benefit over none. Highlighting tokens likely to be edited did help, because it matched what programmers actually needed to check. **PEER, MODERATE, SECONDARY via Microsoft synthesis** — [Microsoft synthesis](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GenAI_AppropriateReliance_Published2024-3-21.pdf)

Highlighting evidence (conflicting results)

- Highlights linking an LLM's reasoning to the input cut verification time from 62.38s to 47.26s (N=63 students). But accuracy on incorrect answers fell from 72.21% to 54.83%, while accuracy on correct answers rose from 78.82% to 84.48%. Faster checking came with more wrong answers accepted. **PREPRINT status (arXiv v4; venue not confirmed), MODERATE, VERIFIED-FULL** — [HoT](https://arxiv.org/html/2503.02003v4)
- Users found verification-focused explanations convincing even when they contained contradictions and fabrications, and highlighting parts of explanations neither improved accuracy nor changed confidence (Goyal et al. 2023). **SECONDARY via Microsoft synthesis** — [Microsoft synthesis](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GenAI_AppropriateReliance_Published2024-3-21.pdf)

Cognitive forcing

- N=199. Cognitive forcing (on-demand advice, deciding first, or waiting) reduced overreliance on a sub-judgment (0.64 vs 0.48, p=.003, d=.36). It did not significantly reduce it on the overall decision (0.30 vs 0.26). Correct overall decisions on wrong-AI trials rose from 0.03 to 0.09 (d=.37). The no-AI baseline, at 0.18, beat both AI conditions. **PEER (CSCW 2021), MODERATE, VERIFIED-FULL** — [Buçinca et al.](https://ar5iv.labs.arxiv.org/html/2102.09692)
- People with high Need for Cognition gained most (d=.57 on overall decisions; low-NFC gains were not significant on that measure) and also rated forcing lower on trust (3.89 vs 3.56, p=.02) and preference (3.75 vs 3.44, p=.03). Trust and preference correlated negatively with performance on wrong-AI trials. Overall preference did not differ significantly. **PEER, MODERATE, VERIFIED-FULL** — [Buçinca et al.](https://ar5iv.labs.arxiv.org/html/2102.09692)

Practitioner and synthesis

- Microsoft groups mitigations as explanations, uncertainty expressions and cognitive forcing, and cautions that these need testing. Increased verification cost may discourage users. **Industry research synthesis, not peer-reviewed, VERIFIED-FULL** — [Microsoft](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GenAI_AppropriateReliance_Published2024-3-21.pdf)

### Inferences
- The highlight results fit together if the signal matters more than the mechanism. A highlight that says "check this" (Spatharioti) prompts action. A highlight that says "here is the support" (HoT) lends authority. For a citation-first product, evidence highlighting should be paired with a clear status for whether the span actually supports the claim, and unsupported claims should stand out more than supported ones.
- A deep link to the exact passage reduces the cost of checking, and the verification-cost account predicts this will help. But it does not by itself raise scrutiny, as HoT and PaperTrail both warn. Pair low cost with a cue on where to look.
- Numbers are a good fit: Spatharioti's cues were on numeric values, and a figure is one of the rare things an analyst can verify cheaply by matching against a source table. Fok and Weld's "span alone allows verification" case applies here. Judgment claims such as "management turned cautious" fit it poorly and need other treatment.
- Prefer high-stakes targeting over universal friction. Forcing every answer would be resented in a tool used for hours a day, though analysts are probably high-NFC and so among those it helps. This is an inference from crowd-worker data.
- Do not use token probabilities directly. They failed in code, and a RAG system has better signals, such as whether a claim matched retrieved text.

### Gaps
- No field study of any of these mitigations over weeks of use. Effects of flags may fade with habituation; I found no evidence either way.
- No direct test of one-click verification against multi-click verification on error detection. Its benefit is inferred from the cost-benefit work.
- No study of retrieval-entailment signals as the source of the flag.
- HoT's accuracy reversal has not been shown for citations to source documents; it was tested on reasoning highlights.

## Dark versus light themes for long reading and number-heavy work

### Takeaway
For people with normal vision, dark text on a light background gives better proofreading, and the advantage grows as text shrinks. That is moderate evidence, mostly from one lab. Claims that dark mode reduces eye strain are not established. I found no study of dark mode for numeric tables.

### Cited Findings

Peer-reviewed

- Proofreading favored positive polarity across a test of four sizes (8, 10, 12 and 14 pt), and the advantage grew linearly as size fell. The authors attribute this to higher luminance improving perception of detail and advise against negative polarity with small fonts. **PEER (Human Factors 56(5), 2014), MODERATE, VERIFIED-ABS from partial abstract text** — [Piepenbrock et al.](https://metatoc.com/papers/26930-positive-display-polarity-is-particularly-advantageous-for-small-character-sizes-implications-for-display-design)
- Positive polarity gave better acuity and proofreading in both younger (18–33) and older (60–85) adults, with no significant fatigue difference by polarity. **PEER (Ergonomics 2013), MODERATE, SECONDARY via NN/g** — [NN/g](https://www.nngroup.com/articles/dark-mode/)
- With glanceable reading, simulated daytime showed no polarity effect, while at night light mode was faster. **PEER (Applied Ergonomics 2017), WEAK for this use, SECONDARY via NN/g** — [NN/g](https://www.nngroup.com/articles/dark-mode/)
- People with cloudy ocular media read faster on dark backgrounds; those with central-vision impairment were unaffected (small sample, CRT era). **PEER (Vision Research 1985), WEAK, SECONDARY via NN/g** — [NN/g](https://www.nngroup.com/articles/dark-mode/)
- One hour of light-mode reading thinned the choroid, a change linked to myopia, and dark mode thickened it (N=7). NN/g calls this intriguing but preliminary. **PEER (Scientific Reports 2018), WEAK, SECONDARY via NN/g** — [NN/g](https://www.nngroup.com/articles/dark-mode/)
- A 2025 tablet study found no statistically significant visual-fatigue difference between modes, with fatigue rising in both, yet the authors conclude that dark mode "may help". The conclusion outruns the result. Tablets, short exposure. **PEER (IJERPH 2025), WEAK, SECONDARY from search excerpt** — [PMC12027292](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12027292/)

Practitioner and low-tier

- NN/g does not recommend dark mode by default for general audiences, recommends always offering a choice, and advises prioritizing a dark option in long-form reading apps. This is a literature review, not NN/g's own research. **PRACT, OPINION on good evidence, VERIFIED-FULL** — [NN/g](https://www.nngroup.com/articles/dark-mode/)
- A 2025 systematic review reports light mode better for readability and well-lit tasks, dark mode better for comfort in low light. I rate the venue as low-tier and read only its abstract-level record. **WEAK, VERIFIED-ABS** — [DOAJ record](https://doaj.org/article/449f4dd4e9e14e5584f777600e5320f0)

Figures seen but rejected as unverified. Do not cite these:

- "26% faster reading" attributed to Piepenbrock 2013: appears only on a blog. The papers measured proofreading.
- A "2020 Ergonomics meta-analysis of 17 studies" and a "2024 NN/g meta-analysis": seen only on commercial or wellness pages.
- "30% less discomfort": from a content-farm page.

### Inferences
- The combination most at risk is small text on a dark background, which is what a dense numeric table in a dark theme produces. The evidence is from prose proofreading, so applying it to digits is inferred, but digit errors depend on fine detail, the same mechanism proposed.
- Offer both themes, and choose the default by the task. Light is the evidence-based default for reviewing figures. A dark option stays justified by preference, dim rooms and some low-vision users. If dark stays the default, raise table text size and avoid pure white on pure black.
- Raising table text size in a dark theme likely offsets part of the gap, because the gap shrinks at larger sizes. How much is unknown.
- Self-reported comfort should not settle this: Piepenbrock's readers reported no readability difference while their performance differed, per [NN/g](https://www.nngroup.com/articles/dark-mode/).

### Gaps
- No study of polarity for numeric tables, spreadsheets or financial data.
- No study of polarity over multi-hour exposure in office conditions on modern OLED or LCD monitors.
- No credible evidence that dark mode reduces digital eye strain, nor that it increases it.
- Most polarity studies come from one research group and have small or unreported samples in what I could access.

## Information density and expert users

### Takeaway
Experts tolerate clutter better than novices, and that holds in one study with financial displays. But tolerance is not benefit. I found no controlled evidence that dense layouts make experts better. "Dense is better for pros" is practitioner lore, with theory behind it but little direct proof.

### Cited Findings

Peer-reviewed

- Novices and experts judged the riskiness of 28 stock pairs under low and high clutter, with eye tracking. Clutter and expertise both had significant effects on performance and visual attention, and novices were more affected than experts. This is the closest domain match found. **PEER (Applied Ergonomics 2019), MODERATE, VERIFIED-ABS** — [Ognjanovic et al.](https://www.research-collection.ethz.ch/entities/publication/cc420fbe-fd78-4582-85bc-26380ac548a9); novice finding from [PubMed excerpt](https://pubmed.ncbi.nlm.nih.gov/31280801/)
- The expertise reversal effect: support that helps beginners can lose value or hurt as knowledge grows, likely through redundant cognitive load. It is seen across domains, including ill-structured ones. These are narrative reviews of learning studies, not interface tests. I found no meta-analytic effect size. **PEER, MODERATE for learning, WEAK for UI, SECONDARY from abstracts** — [Kalyuga 2007](https://www.doi.org/10.1007/S10648-007-9054-3)
- In an automotive display study, perceived clutter partly mediated the link between objective visual properties and search performance. Off-domain. **PEER (2026 journal article), WEAK, SECONDARY from search excerpt** — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0141938226003677)

Practitioner

- I could not retrieve an NN/g article on expert density. Guides elsewhere recommend density toggles and progressive disclosure, without studies. One source quotes Carroll and Rosson (1997) saying no empirical evidence exists for progressive disclosure; I did not verify the quote. **PRACT, OPINION, SECONDARY** — [Table design patterns guide](https://www.digitalthriveai.com/en-us/resources/web-design/table-design-patterns-web/)

### Inferences
- Density helps when the content is expected and consistently placed, so experts can look it up by location. Density hurts when each screen must be parsed afresh. An AI answer is new each time, so dashboard norms do not carry over to generated prose.
- Separate the kinds of density. Keep tables and evidence lists compact. Keep the answer's prose and any claim being verified roomier.
- Consistent placement probably matters more than raw density for daily users, because it allows the location learning that explains expert tolerance. This is theory-based, not tested here.
- Hiding verification status behind a click to reduce density would undercut the first two questions' findings. Status should stay visible.

### Gaps
- No empirical study of Bloomberg-style terminals or of analysts' use of dense interfaces.
- No controlled study showing that experts perform better with denser layouts rather than simply tolerating them.
- No long-term study of fatigue from dense interfaces.
- Full text of Ognjanovic et al. was not accessible, so effect sizes are unknown.

## Line length, font size and numeric table design

### Takeaway
On screens, longer lines (up to about 100 characters) are read as fast as or faster than short ones, but readers prefer about 45–72. Comprehension is rarely measured and did not change where it was. Size has firm vision-science grounding. Numeric table advice (tabular figures, right alignment) is near-universal among practitioners, but I found no controlled experiment behind it.

### Cited Findings

Line length

- Long lines (100 characters) were read faster than very short ones (25), and comprehension stayed the same. Readers rated 55 characters easiest and 100 least easy, and ratings did not correlate with performance. **PEER (Visible Language 1998), MODERATE, VERIFIED-ABS** — [Dyson and Kipping](https://journals.uc.edu/index.php/vl/article/view/5671)
- A review table: on screen, longer lines were generally faster (Duchnicky and Kolers 1983, full screen 28% faster than 1/3 screen; Youngman and Scharff; Dyson and Haselgrove), and Bernard et al. 2002 found no reliable speed difference. Print-era Tinker and Paterson (1929) favored shorter lines. **PRACT summary of PEER work, MODERATE overall, SECONDARY** — [Human Factors International](https://humanfactors.com/newsletters/optimal_line_length.html)
- The same source suggests about 100 characters for speed-focused work and about 55 for satisfaction-focused reading. **PRACT, OPINION** — [Human Factors International](https://humanfactors.com/newsletters/optimal_line_length.html)
- WCAG 1.4.8 (Level AAA) requires a mechanism to get lines of 80 characters or fewer, no full justification, and line spacing of at least 1.5. It requires a mechanism, not these default values. **PRACT standard, VERIFIED-FULL** — [W3C](https://www.w3.org/WAI/WCAG22/Understanding/visual-presentation.html)

Font size

- Normal-vision readers hit maximum reading speed across a 10-fold range of about 0.2° to 2° x-height. Critical print size, below which speed falls sharply, is typically 0.15° to 0.3°, depending on the person and font. Viewing distance changes the angle. At 40 cm, Times at 0.2° x-height equals 9 pt. **PEER (Journal of Vision 2011, review), STRONG, VERIFIED-FULL** — [Legge and Bigelow](https://legge.dl8.umn.edu/sites/legge.psych.umn.edu/files/2020-08/Legge%20Bigelow%202011%20Does%20size%20matter%20for%20reading%3F%20A%20review%20of%20findings%20from%20vision%20science%20and%20typography.pdf)
- WCAG 1.4.3 (AA) requires 4.5:1 text contrast, 3:1 for large text (at least 18 pt or 14 pt bold). **PRACT standard, VERIFIED-FULL** — [W3C](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

Numeric tables

- Zebra striping, peer-reviewed: a controlled study compared plain, zebra, cell color and in-cell bars, measuring time, error, gaze and preference. Color and bars helped find maxima. For comparing proportional differences they helped less than zebra striping. **PEER (IEEE VIS 2024), MODERATE, VERIFIED-ABS (N not given)** — [Ji, Perin and Nacenta](https://www.ieeevis.org/year/2024/program/paper_v-full-1288.html)
- Zebra striping, practitioner: with a 15-second limit (2,276 sessions), striping improved accuracy on 3 of 8 questions and was no worse on the rest. An earlier study with unlimited time found no significant accuracy gain. In a preference poll (about 1,200 Australians) single-color one-row striping ranked best (31%). Self-published, and multiple comparisons were not addressed. **PRACT empirical, WEAK to MODERATE, VERIFIED-FULL** — [Enders](https://alistapart.com/article/zebrastripingmoredataforthecase/)
- Right-align numbers, keep decimals consistent per column, align headers with their data, and use tabular figures. No study cited. **PRACT, OPINION, VERIFIED-FULL** — [Masnick](http://maxmasnick.nfshost.com/projects/datatips/guidelines/alignment-in-tables/); [Design Better Data Tables](https://mattstromawn.com/writing/tables/)
- The claim that tabular figures make scanning "significantly easier and less error-prone" comes with no evidence. The same source's claim that people compare numbers starting from the ones digit is also unsupported, so do not repeat it as fact. **PRACT, OPINION** — [Design Better Data Tables](https://mattstromawn.com/writing/tables/)
- Tabular figures share one width, so digits align vertically; proportional figures vary. This is a definition, not a performance claim. **PRACT, VERIFIED-ABS** — [Fonts.com](https://www.fonts.com/content/learning/fontology/level-3/numbers/proportional-vs-tabular-figures)

### Inferences
- Line length: about 60–80 characters is a sensible default for answer prose. It sits between what readers prefer and what the speed data allow, and meets WCAG's 80. A 90–100 character source pane is defensible if space demands it. No need to treat 66 as a hard rule.
- Sizing, worked example (my calculation): assume 60 cm viewing distance, a 96 dpi equivalent CSS pixel and an x-height of 0.5 em. Then 0.15°, 0.2° and 0.3° correspond to about 12 px, 16 px and 24 px. So 16 px body text sits near the critical size rather than well above it, and 12 px table text sits at its lowest edge. Fonts with large x-heights buy some margin. Display scaling changes these numbers.
- Tabular figures and right alignment should be used anyway. The cost is near zero, and misaligned digits cannot help. Say "reasoned default", not "proven".
- Keep units and precision consistent within a column so magnitude shows through position. In the financial setting, a mismatched scale is a bigger error risk than typography. This is not studied here.
- Zebra striping is likely to help under time pressure in wide tables. Light horizontal rules are an acceptable alternative; neither needs to be heavy.

### Gaps
- No controlled experiment found on tabular vs proportional figures, on right vs other alignment, or on decimal alignment for accuracy or speed.
- Ehrenberg's work on rounding and ordering and Feinberg and Wainer on table design did not appear in searches. They are likely relevant, but I could not verify them.
- The Science Editor article that surfaced for table guidance could not be verified: its URL now redirects to an unrelated site. It is not relied on here.
- Comprehension is under-measured across line-length studies.
- No study of long-session fatigue with any size or line length on modern displays.

## Split-screen and side-by-side reading: comparing a claim with its source

### Takeaway
No direct experiment compares side-by-side with other layouts for checking AI claims. The best indirect evidence is from learning research: putting related information close together helps substantially. In AI attribution, side panels drew more attention but were slower to find sources in one small study, and users asked for linked highlighting in both directions.

### Cited Findings

Peer-reviewed, general

- Meta-analysis of 50 studies: raising the spatial or temporal contiguity of related information gives substantial learning gains, especially with complex material. A weighted mean of d=0.85 (95% CI 0.68–1.02) is reported by a later paper. **PEER (meta-analysis), STRONG for learning, SECONDARY from abstract and citation** — [Beege et al. citing Ginns 2006](https://www.frontiersin.org/journals/education/articles/10.3389/feduc.2019.00086/pdf)
- Meta-analysis: 58 comparisons (n=2,426), overall g=0.63 favoring integrated designs. **PEER (Educational Psychology Review 2018), STRONG for learning, VERIFIED-ABS** — [Cenkci and Schroeder record](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsair,edsair.doi...........04cb527aa23bcab8284e6ebdd56359d5)

Peer-reviewed, AI attribution

- Eye tracking of four layouts (inline, card list, side panel, raw hyperlink): the side panel drew the most engagement but was slower for finding sources. The most frequent request was bidirectional highlighting between answer and source. I could not open the paper (HTTP 403), so N and effect sizes are unknown. **PEER (Journal of Eye Movement Research 2026), WEAK, SECONDARY from search excerpt** — [JEMR](https://doi.org/10.3390/jemr19040089)
- PaperTrail's baseline, a side panel opening the verbatim source, is typical of current tools. Replacing sentence-level citations with claim-evidence matching changed trust, not reliance, and participants reported time pressure. **PEER, WEAK, VERIFIED-FULL** — [PaperTrail](https://arxiv.org/html/2602.21045v1)

Unverified, do not cite

- Multi-monitor productivity figures (Colvin et al. "6–16% faster", Dell's "18%", "42%") appeared only in secondary or vendor summaries. A claimed 2021 review of 18 studies, with strong evidence for preference and moderate for efficiency, could not be traced to a source I read. Search summaries also attached conflicting results to Czerwinski et al. 2003.

### Inferences
- Contiguity favors placing the source next to the claim rather than behind navigation, because the reader holds less in working memory. This extrapolates from learning to verification.
- Two strongest options follow from that: inline expansion puts evidence closest to the claim, while a side-by-side pane keeps both visible and suits long passages and tables. A reasonable pattern is hover or inline preview for quick checks, since hovers outnumber clicks in Ouyang and Narechania, and a persistent pane for deep review.
- The source pane should open scrolled to the exact passage with the span highlighted. Scrolling a whole filing to find it brings back the cost that verification-cost research warns about.
- Bidirectional linking lets a user click source text to find the claim it supports. It is the one user request found here, but it is unproven.
- For figures, show the source table at its original structure with the cell marked. Comparing a number requires row and column context. This is reasoned, not tested.
- Screen width matters: two panes on a laptop may force each below readable line lengths, so the pane should collapse there.

### Gaps
- No controlled comparison of layouts on error detection for claim-to-source verification.
- No study of synchronized scrolling or linked highlighting performance in reading.
- No evidence specific to financial filings, tables or long PDFs.
- Full text of the JEMR study was unavailable.

## Latency and progress display for agent runs of 10 to 60 seconds

### Takeaway
The 10-second threshold and percent-done advice are long-standing, but mostly practitioner rules built on old research about tasks with known lengths. Agents usually lack a known total, so honest step lists are recommended by analogy. I found no controlled study of progress display for agent runs of this length.

### Cited Findings

Peer-reviewed

- In a CHI paper, people preferred having a progress indicator. **PEER (CHI 1985), MODERATE for preference, VERIFIED-ABS via excerpt** — [Myers](https://www.cs.cmu.edu/~bam/papers/percentdoneCHI85.pdf)
- 48 students, 86% liked the bars, and inaccurate bars were still preferred to none. These details come from secondary reports; the original is a scan I could not read. **SECONDARY** — [Wikipedia](https://en.wikipedia.org/wiki/Progress_bar); [UX Tigers](https://www.uxtigers.com/post/progress-indicators)
- Five experiments on simulated travel and dating sites: people valued services more when they could see work being done, and sometimes preferred a slower site to an instant one with identical results. Showing a running tally of sites searched instead of a plain bar was one such manipulation. **PEER (Management Science 2011), MODERATE, VERIFIED-ABS** — [Buell and Norton](https://econpapers.repec.org/RePEc:inm:ormnsc:v:57:y:2011:i:9:p:1564-1579)
- Perceived duration is nonlinear and varies with bar behavior. Visual tweaks can change perceived speed (an 11% figure is reported secondhand). **PEER (CHI 2007, 2010), MODERATE, VERIFIED-ABS from project page; figure SECONDARY** — [Harrison et al.](https://www.figlab.com/research/2010/faster-progress-bars)
- Feedback extends how long web users will wait. Figures from summaries conflict (about 2 seconds vs 5–8 seconds), so do not use a number from this study without reading it. **PEER (BIT 2004), MODERATE on direction, SECONDARY** — [Nah](https://ink.library.smu.edu.sg/sis_research/9983)

Practitioner

- Limits of 0.1 s, 1 s and 10 s (from Miller 1968 and Card et al. 1991, via Nielsen 1993). Past 10 seconds, show when the system expects to finish, and give a marked way to interrupt. Long waits should fall at natural breaks, and users will need to reorient afterwards. If the total is unknown, show absolute progress such as naming each item processed. A spinner is the last resort. **PRACT, OPINION built on old research, VERIFIED-FULL** — [NN/g](https://www.nngroup.com/articles/response-times-3-important-limits/)
- For 10 s to 1 min, Nielsen recommends an honest percent bar or, for agents without a known total, a step list with elapsed time. His evidence applies general research by analogy, and the only agent-specific work he cites (Sidekick) comes with no numbers. **PRACT, OPINION, VERIFIED-FULL** — [UX Tigers](https://www.uxtigers.com/post/progress-indicators)

### Inferences
- A concrete step list fits both Buell and Norton and Nielsen's fallback for unknown totals: "Searching 10-K filings", "Reading 14 passages", "Checking 6 citations". Use real events, not scripted text. A fake percentage is unjustified because the total is unknown.
- Show a stop control and elapsed time from the start. Both are cheap, and the wait spans the attention limit.
- Show partial evidence as it arrives so the wait is useful, for instance sources found so far. Analysts may catch a wrong scope early and cancel.
- The labor illusion is a caution for a verification product. Visible effort raises perceived value, and citations raise trust regardless of quality, so a polished "worked hard" display could inflate confidence. Report outcomes honestly, such as "2 claims could not be matched to a source".
- At the 60-second end, users will likely switch tasks, so a visible finished state in the page title or tab is sensible. Nielsen's completion notification guidance is for runs past a minute and has no study behind it.
- Buçinca's waiting condition suggests a delay may slightly help thinking, but this is too thin to justify keeping any latency.

### Gaps
- No controlled study of agent progress indicators at 10–60 seconds.
- No result found on token streaming and perceived latency for LLMs.
- No study found on task-switching or self-interruption during delays of this length in AI tools; my search returned nothing usable.
- Whether visible agent steps raise trust in incorrect answers is untested.
