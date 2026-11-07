# What companies look for in SWE and AI/ML intern candidates' personal projects (as of Nov 2026)

Source strength key, used on every finding:
- **[A]** Primary: the company's own page or posting, or a named employee writing on the company's behalf.
- **[B]** Measured data with named method: survey or study. Vendor-run studies are flagged.
- **[C]** Named practitioner opinion, with stated experience. Evidence of what one person believes, not of hiring practice.
- **[D]** Anonymous or SEO-style blog, prep site, candidate anecdote. Directional only.
- **(snippet)** means the claim was read only in a search summary, not on the fetched page. Check before quoting.

Overall evidence caveat: I found no rigorous study of how intern project work affects hiring outcomes. No big-tech company's official material found here says how projects are scored for interns. Most "what recruiters want" content is [D], often sold by course vendors. Scope: per the brief, advice about deploying, hosting or making a project public is left out, although many of these sources stress it.

## What do hiring managers and interviewers at big tech, AI labs and startups say they look for in intern project work?

### Takeaway
Official statements are thin and rarely intern-specific. AI labs' postings ask for evidence of independently building hard things, and originality and fast learning, over credentials. Large employers ask for concrete examples of skills. Big-tech project expectations for interns are mostly known through candidate reports.

### Cited Findings
- **AI labs**
  - [A] OpenAI Residency 2026 posting (closed, read on an investor job-board repost): wants a "track record of turning ambitious ideas into working prototypes, tools, or products", "Clear signals of originality, experimentation, or rapid learning", and "Must be able to independently build or execute complex technical projects", "regardless of formal credentials". It also requires programming proficiency and comfort with linear algebra, statistics, probability and calculus. This is a residency, not an internship — [OpenAI posting via Thrive](https://jobs.thrivecap.com/companies/openai/jobs/62962069-residency-2026)
  - [A, snippet, third-party reposts] Anthropic Fellows postings stress strong software engineering, experience with complex ML systems, and the ability to "balance research exploration with engineering rigor and operational reliability". Fellows are also not interns — [Anthropic Fellows repost](https://jobs.accel.com/companies/anthropic/jobs/80247014-anthropic-fellows-program-ml-systems-performance)
  - [D, snippet] Anthropic reportedly has no traditional internship; intern roles appear only occasionally — [Extern guide](https://www.extern.com/post/anthropic-internship-guide)
- **Large employers in general**
  - [B] NACE Job Outlook 2026 Spring Update (n=185, 142 members plus 43 nonmembers, fielded Feb 12 to Mar 17, 2026): "It is not enough for candidates to simply list their skills: Employers want to see examples." Teamwork, problem solving and communication lead; more than half of respondents cited 10+ skills. This covers all majors, not tech. It also says employers overwhelmingly prefer internship experience between otherwise equal candidates — [NACE press](https://naceweb.org/about-us/press/2026/the-high-impact-skills-college-students-should-showcase-on-their-resumes)
  - [B] Same survey: nearly 60% of employers assign interns projects that use AI tools and skills; 28% seek early-career talent who can use AI — [NACE press](https://naceweb.org/about-us/press/2026/ready-or-reluctant-employer-expectations-for-ai-skills-meet-student-skepticism)
- **Big tech intern loops**
  - [D, snippet, candidate reports] Amazon SDE intern: coding plus behavioural rounds, with reviewers saying almost everything is viewed through Leadership Principles; one reports a split of 30 minutes DSA and 30 minutes principles. Project stories therefore serve as behavioural evidence. Some reports date from 2021-2022 — [Glassdoor Amazon intern](https://static-pc.glassdoor.fr/Interview/Amazon-Software-Development-Engineer-Intern-Interview-Questions-EI_IE6036.0,6_KO7,43_IP4.htm)
- **Startups and AI engineering hirers**
  - [C] Alpesh Nakrani, ex-CTO/COO hiring AI engineers (Apr 27, 2026): breadth of keywords is "breadth pretending to be depth"; "No evals is the highest-signal red flag." — [Nakrani](https://alpeshnakrani.com/blog/ai-engineer-red-flags/)
  - [C, conflicted] Ash Tilawat, CTO of Gauntlet AI, which sells placement (Apr 2026): "you are the engineer, AI is the tool"; prioritise depth on a small toolset — [Gauntlet](https://gauntletai.com/night-school/what-hiring-managers-actually-look-for-in-ai-engineers)

### Inferences
- "Evidence of independent, hard, self-directed building" is the most consistent official signal, but it is stated for AI lab residencies and fellowships rather than standard internships.
- At large companies a project mostly gets a resume past screening and supplies behavioural stories, while coding rounds probably still decide intern offers. That is inferred from candidate reports of loop structure, not stated by employers.
- Resume-stage value may be noisy. In an interviewing.io study with the Learning Collider lab, 76 recruiters judged over 1,000 engineer resumes and were correct 55% of the time, overweighting top-company backgrounds. The study does not address side projects, is vendor-run, and its page is undated (a [May 2024 write-up](https://rossclennett.com/2024/05/recruiters-remain-terrible-at-assessing-skills-from-reading-a-resume/) covers it) — [interviewing.io](https://interviewing.io/blog/are-recruiters-better-than-a-coin-flip-at-judging-resumes)

### Gaps
- No official Google, Meta, Amazon, Microsoft or Stripe statement on how intern projects are weighed was found. Stripe yielded nothing in this pass, and openai.com/residency returned 403.
- No Anthropic or OpenAI page specific to software interns was found.

## What makes a project stand out versus look generic? Are RAG or chat-with-your-docs projects now oversaturated, and what do reviewers want to see beyond them?

### Takeaway
"Generic RAG chatbots are oversaturated" is a widely repeated opinion with no measured count behind it. The criticism targets undifferentiated demos, not RAG itself: named practitioners still endorse RAG when it has a specific domain and user, an evaluation suite and documented failures.

### Cited Findings
- [C, secondary summary] Gustaf Gyllensporre (DataTalks podcast S24E07): a generic calculator, to-do list or chatbot may teach implementation, but reviewers learn more when a project states its user and pain first. He recommends a domain-specific RAG assistant, with an explicit evaluation suite, where a reviewer can see the corpus, the user task and the retrieval failures. The page paraphrases rather than quotes and names no hiring managers — [DataTalks podwiki](https://datatalksclub.github.io/podwiki/wiki/ai-engineering-portfolio-projects/)
- [C, secondary summary] Revathy Ramalingam (S23E04): a take-home PDF Q&A assignment turned on chunking strategy, retrieval accuracy and efficiency more than interface polish — [DataTalks podwiki](https://datatalksclub.github.io/podwiki/wiki/ai-engineering-portfolio-projects/)
- [C, secondary summary] Maryam Ramezani-Bartsch (S24E08): a stopped project still counts if the writeup says what was tested, why it stopped and what changed — [DataTalks podwiki](https://datatalksclub.github.io/podwiki/wiki/ai-engineering-portfolio-projects/)
- [C, conflicted] Tilawat: if you build a RAG system or agent, "add evals to it"; candidates should know where RAG works and where it breaks. "Evals are the part people skip." His progression runs from people who can prompt, to those who can measure, to those who can improve a system over time, which he calls the gold standard — [Gauntlet](https://gauntletai.com/night-school/what-hiring-managers-actually-look-for-in-ai-engineers)
- [C] Nakrani: picks one resume keyword and asks three questions, such as how chunk size was chosen, how retrieval was measured, and what happened when recall was poor — [Nakrani](https://alpeshnakrani.com/blog/ai-engineer-red-flags/)
- [D] The AI must be load-bearing: if a regex or lookup table could replace the model without changing results, the project doesn't count. Interviewers ask whether you chose the model, chunking and prompt structure or accepted defaults. Framework use (LangChain, LlamaIndex) needs a reason, and direct API calls are acceptable. Single editorial piece, no named sources — [techinterview.org](https://www.techinterview.org/post/3233475399/ai-portfolio-built-with-ai-2026-interviews/)
- [D, snippet] Saturation claims: reviewers repeatedly see a basic PDF chatbot, and almost no candidate measures whether the app works; one suggests refusing to answer when no relevant chunks exist and showing source attribution. A claimed "87%+ retrieval accuracy" benchmark and "hundreds of portfolios a week" are unsupported, so do not reuse them — [Learnist](https://www.learnist.org/signs-ai-portfolio-project-wont-impress-hiring-managers/), [Scaler](https://www.scaler.com/topics/rag-projects/), [Upskillist](https://www.upskillist.com/blog/10-ai-portfolio-examples-impress-recruiters/)
- [D, snippet] General SWE: tutorial clones get dismissed; reviewers want a defined user, design decisions, edge cases and tests. The widely quoted "80% of hiring managers value personal projects" has no traceable survey, so treat it as unverified — [Pickuma](https://pickuma.com/for-junior/side-projects-that-impress-hiring-managers-2026/), [Devsunite](https://devsunite.com/blog/best-projects-for-fresher-resume-2026)

### Inferences
- A project reads as generic when its choices are defaults and it has no measurement. The domain alone is unlikely to rescue a project that lacks those.
- Saturation arguably raises the value of RAG as a testbed: reviewers know the failure modes well, so they can probe chunking, retrieval and recall quickly. Depth is exposed faster in either direction.
- Beyond RAG, the sources describe added properties rather than a replacement category: a specific corpus and user, eval sets, refusal behaviour, documented failures and a reason the AI is needed.

### Gaps
- No data on what share of intern applications are RAG projects. No survey of reviewers on RAG saturation.
- No first-hand hiring-manager statement at a big tech company on RAG projects was found. One Medium guide on this topic returned 403.

## How do SWE intern expectations differ from AI/ML intern expectations?

### Takeaway
No source compares them directly. Evidence suggests SWE intern assessment centres on coding fundamentals and behavioural stories, while AI/ML and research-adjacent roles add mathematical foundations, experimentation and evaluation. Agentic and applied AI work increasingly expects quality measurement.

### Cited Findings
- [A] OpenAI's residency adds maths requirements (linear algebra, statistics, probability, calculus) alongside engineering — [OpenAI posting via Thrive](https://jobs.thrivecap.com/companies/openai/jobs/62962069-residency-2026)
- [A, snippet] Anthropic Fellows ML systems postings ask for strong software engineering and complex ML systems experience; a repost says a CS, maths or physics background is a plus — [Anthropic Fellows repost](https://jobs.accel.com/companies/anthropic/jobs/80247014-anthropic-fellows-program-ml-systems-performance)
- [D, snippet] SWE intern reports centre on online assessments, DSA and behavioural rounds — [Glassdoor Amazon intern](https://static-pc.glassdoor.fr/Interview/Amazon-Software-Development-Engineer-Intern-Interview-Questions-EI_IE6036.0,6_KO7,43_IP4.htm)
- [B] AI expectations are spreading into general entry-level roles. NACE's Spring Update says more than one-third of entry-level jobs require AI skills, nearly triple six months earlier, while AI skills appear in 16.5% of job descriptions (10.5% in fall). The two figures differ and the release as fetched did not reconcile them — [NACE press](https://naceweb.org/about-us/press/2026/ready-or-reluctant-employer-expectations-for-ai-skills-meet-student-skepticism)
- [D] Latency, tokens per request and cost per call are described as expected knowledge for AI projects — [techinterview.org](https://www.techinterview.org/post/3233475399/ai-portfolio-built-with-ai-2026-interviews/)

### Inferences
- Likely working split: SWE reviewers focus on correctness, code quality, testing and design tradeoffs. AI/ML reviewers additionally ask about data, metrics, experiment design and why results changed.
- AI lab residencies and fellowships are not a good proxy for ordinary ML intern roles and probably sit well above them.

### Gaps
- Nothing found from a hiring manager directly contrasting the two. No primary material on ML intern loops at Google, Meta or Microsoft. How much publications matter for ML interns was not established.

## How do interviewers probe projects, and what depth of understanding do they expect?

### Takeaway
Expect layered "why" questions on whichever part you claim was hard: your role, decisions, alternatives rejected, measurement and failures. Evidence for this is practitioner opinion and candidate reports; it is consistent, but no company publishes the rubric.

### Cited Findings
- [C] Nakrani's approach: choose one keyword, ask three follow-ups; a strong eval answer names a held-out test set, a metric and a threshold, while a weak one is "It looked good in testing." "The failure story is the interview": what broke, why it wasn't caught sooner, what changed. Blaming the model, data or deadline is a warning sign. Good engineers say "it depends, and here is how I would find out." — [Nakrani](https://alpeshnakrani.com/blog/ai-engineer-red-flags/)
- [C, conflicted] Tilawat: candidates should open a project, show where AI helped or failed, describe tradeoffs, and understand the codebase at directory and file level; losing track of the code is a red flag — [Gauntlet](https://gauntletai.com/night-school/what-hiring-managers-actually-look-for-in-ai-engineers)
- [D] Interviewers "will drill into whichever part you claim was hard". Claiming everything worked reads as luck or insufficient scrutiny, and the method matters more than the score — [techinterview.org](https://www.techinterview.org/post/3233475399/ai-portfolio-built-with-ai-2026-interviews/)
- [D, snippet] Candidate reports describe a 30-minute round explaining each project in detail, plus follow-ups on technologies and personal role. Prep guides add: separate your contribution from the team's and be ready to discuss architecture, scaling and failure modes. The conversation may pivot into coding — [Glassdoor review](https://www.glassdoor.co.uk/Interview/AMD-Interview-E15-RVW100631384.htm), [PracHub](https://prachub.com/concepts/project-deep-dives-and-role-fit), [Resume Deep Dive handbook](https://slotht.github.io/Engineering-Handbook/interview/resume_deep_dive/)
- [A, reported] Google's redesign reportedly includes a code comprehension format (live for L6 manager candidates per one candidate account) and a behavioural round probing how candidates reason through real engineering decisions, plus an open-ended round for earlier-career applicants. Originally published by Exponent; attribution is not clear for each change — [Exponent via University of Miami](https://customcareer.miami.edu/blog/2026/05/14/googles-ai-assisted-coding-interview-2026-guide/)

### Inferences
- A practical depth bar for an intern: explain every major component unaided, state one rejected alternative per major decision, give the metric and how it was computed, and tell one specific bug or failure with its root cause.
- Expect lower production-experience expectations for interns than the Nakrani material implies, since he describes hiring engineers, not interns.

### Gaps
- No published rubric from any company for intern project discussion, and no data on how much of an intern interview is project talk versus coding.

## How are employers treating AI-assisted projects in 2025-2026, and how do they test that a candidate really understands AI-assisted code?

### Takeaway
Employers increasingly assume AI use and shift assessment to verifying, debugging and explaining output. Policies vary widely, so use of AI is rarely the issue; inability to account for the code is. Interns are not confirmed to be in the AI-enabled interview formats at Google or Meta.

### Cited Findings
- [A] Anthropic candidate guidance (updated Jul 10, 2025): for applications, "create your first draft yourself, then use Claude to refine it"; take-homes "without Claude unless we indicate otherwise"; live interviews "all you–no AI assistance unless we indicate otherwise" — [Anthropic](https://www.anthropic.com/candidate-ai-guidance)
- [A] Anthropic's Tristan Hume (Jan 21, 2026): a performance-engineering take-home taken by over 1,000 candidates was matched by Claude within limits, so it was redesigned around novel puzzles. AI tools are permitted on it. The post names debugging, systems design and judging whether AI-written code is correct and elegant as central to the job. It flags the risk of a candidate "understanding what Claude did only after the fact". Performance-role specific — [Anthropic Engineering](https://www.anthropic.com/engineering/AI-resistant-technical-evaluations)
- [A, reported] Google: per an internal document reported by Business Insider, a pilot for junior and mid-level software roles on select US teams lets candidates use approved AI, with a spokesperson confirming Gemini. Interviewers evaluate "AI fluency, including prompt engineering, output validation, and debugging skills". Interns are not stated — [Exponent via University of Miami](https://customcareer.miami.edu/blog/2026/05/14/googles-ai-assisted-coding-interview-2026-guide/)
- [D, partly attributed to Meta] Meta's AI-enabled round, rolled out from Oct 2025, is reported to replace one of two onsite coding rounds for SWE and EM. Criteria stated are problem solving, code quality, verification and communication. Most details are candidate-reported, including the unconfirmed theory that the assistant is deliberately degraded. Interns are not mentioned — [Hello Interview](https://www.hellointerview.com/blog/meta-ai-enabled-coding)
- [B, vendor] CoderPad State of Tech Hiring 2026 (650+ developers, recruiters and hiring leaders; Mar 11, 2026; CoderPad sells interview tools): teams prohibit, permit under constraints, or decide case by case, with "no universal approach". When AI is allowed, leaders value candidates who catch and correct AI mistakes, explain why solutions are correct, and iterate — [CoderPad](https://coderpad.io/blog/hiring-developers/new-research-the-2026-state-of-tech-hiring-what-ai-means-for-developers-and-hiring-teams/)
- [D, snippet, unverified] "34% of hiring teams ban AI, 46% allow it in some form" is attributed to CoderPad by a secondary article; CoderPad's blog gives no such percentages — [DEV](https://dev.to/stackchief/can-you-use-ai-in-coding-interviews-what-changed-in-2026-5cen)
- [D, snippet] Microsoft reportedly requires working without outside help unless a round explicitly allows AI — [PracHub](https://prachub.com/resources/microsoft-ai-assisted-coding-interview-guide-2026-tools-rules-and-scoring)
- [C, snippet] LeadDev reports Abnormal Security moved from take-home AI-tool assignments to live coding — [LeadDev](https://leaddev.com/hiring/ai-first-hiring-everywhere-not-slowing-down)
- [B, snippet, self-selected sample] Stack Overflow 2025: 84% use or plan to use AI; 46% distrust output accuracy (31% prior year); 66% cite "almost right, but not quite" solutions. Reported trust figures differ across outlets (33% vs 29%) — [InfoWorld](https://www.infoworld.com/article/4031673/), [Tech.co](https://tech.co/news/survey-developers-using-ai-more-trust-less)
- [D] Suggested disclosure stance: be able to say where AI helped and failed, and give concrete limits and before-and-after prompts — [techinterview.org](https://www.techinterview.org/post/3233475399/ai-portfolio-built-with-ai-2026-interviews/)

### Inferences
- Understanding is tested by live explanation, modifying or debugging code on the spot, and in AI-enabled rounds, catching flawed output. A project line can fail at that stage regardless of how it was built.
- Candidates should default to following each company's stated AI rules per stage. Anthropic's rules differ for application, take-home and live interview.
- Honest disclosure of AI use appears lower risk than concealment, though no source measures this.

### Gaps
- No official employer policy specifically on AI-assisted personal projects was found; all guidance concerns assessments and interviews.
- No confirmation that AI-enabled rounds reach interns. No Google or Meta primary candidate page was verified. The Business Insider original was not read.
- No data on how often candidates are rejected for failing to explain AI-assisted work.

## Which technical signals carry the most weight: evaluation rigor, debugging stories, tradeoffs, scale, testing, original ideas?

### Takeaway
No source quantifies the weights. The convergence across independent types of source is strongest for verification and evaluation, judgement about tradeoffs, and debugging or failure analysis. Originality matters at AI labs. Scale matters least for interns, and testing is valued chiefly as a form of verification.

### Cited Findings
- **Evaluation rigor**
  - [C] "No evals is the highest-signal red flag" — [Nakrani](https://alpeshnakrani.com/blog/ai-engineer-red-flags/)
  - [C, conflicted] Measuring, then improving over time, is the separator — [Gauntlet](https://gauntletai.com/night-school/what-hiring-managers-actually-look-for-in-ai-engineers)
  - [D] A hand-labelled eval set with a scoring rule, and reruns that catch regressions; a claim that "2026 surveys" rank evals first has no traceable survey, so do not reuse it — [techinterview.org](https://www.techinterview.org/post/3233475399/ai-portfolio-built-with-ai-2026-interviews/)
  - [C, snippet] Hamel Husain's writing does not address hiring directly, but it treats reading traces and error analysis as the core human-intensive work of evals: open coding, finding the most upstream failure, fixing obvious errors before automating. Any interview signal drawn from this is an inference — [hamel.dev](https://hamel.dev/notes/llm/ai-product-engineering/evals-error-analysis.html), [Lenny's Newsletter](https://www.lennysnewsletter.com/p/evals-error-analysis-and-better-prompts)
- **Debugging and failure stories**
  - [A] Debugging named as central to the job — [Anthropic Engineering](https://www.anthropic.com/engineering/AI-resistant-technical-evaluations)
  - [A, reported] Debugging skills in Google's reported AI fluency criteria — [Exponent via University of Miami](https://customcareer.miami.edu/blog/2026/05/14/googles-ai-assisted-coding-interview-2026-guide/)
  - [C] "The failure story is the interview" — [Nakrani](https://alpeshnakrani.com/blog/ai-engineer-red-flags/)
- **Tradeoffs and design judgment**
  - [B, vendor] Justifying design choices and tradeoffs is among what teams assess — [CoderPad](https://coderpad.io/blog/hiring-developers/new-research-the-2026-state-of-tech-hiring-what-ai-means-for-developers-and-hiring-teams/)
  - [A] Judging correctness and elegance, and knowing when to invest in debugging tools — [Anthropic Engineering](https://www.anthropic.com/engineering/AI-resistant-technical-evaluations)
- **Testing and verification**
  - [D, attributed to Meta] Verification is one of four criteria — [Hello Interview](https://www.hellointerview.com/blog/meta-ai-enabled-coding)
  - [A, reported] Output validation is a Google pilot criterion — [Exponent via University of Miami](https://customcareer.miami.edu/blog/2026/05/14/googles-ai-assisted-coding-interview-2026-guide/)
- **Original ideas**
  - [A] "Clear signals of originality, experimentation, or rapid learning" — [OpenAI posting via Thrive](https://jobs.thrivecap.com/companies/openai/jobs/62962069-residency-2026)
  - [C, secondary summary] A named user and pain point rather than novelty for its own sake — [DataTalks podwiki](https://datatalksclub.github.io/podwiki/wiki/ai-engineering-portfolio-projects/)
- **Scale**
  - [D, snippet] Scale appears as a prep topic (architecture, scaling decisions) — [PracHub](https://prachub.com/concepts/project-deep-dives-and-role-fit)
  - [C] Latency and cost-per-call questions come from an engineer-hiring context — [Nakrani](https://alpeshnakrani.com/blog/ai-engineer-red-flags/)
  - No source found requires scale from interns.
- **Depth and project evidence generally**
  - [C] Going deep on a small toolset — [Gauntlet](https://gauntletai.com/night-school/what-hiring-managers-actually-look-for-in-ai-engineers)
  - [B, weak] SANER 2025 proposes evidence from GitHub projects for hiring, with only a preliminary survey of 48 candidates and recruiters (snippet). It establishes no effect on outcomes — [SANER 2025](https://conf.researchr.org/details/saner-2025/saner-2025-papers/47/Improving-Evidence-Based-Tech-Hiring-with-GitHub-Supported-Resume-Matching)

### Inferences
- My judgement-based ranking for an AI/RAG intern project, not a measured one:
  1. Evaluation and verification, including honest negative results.
  2. Debugging and failure analysis with a root cause.
  3. Tradeoffs and non-default decisions.
  4. Testing, as support for 1.
  5. Original problem or domain, which rises to first or second place for AI lab residency-type roles.
  6. Scale, mainly useful as an ability to reason about it rather than to have achieved it.
- Rationale: since AI lowered the cost of producing code, signals resistant to generation (judgement, verification, explanation) are what employers now describe testing.
- Numbers help only if the method is defensible. A stated metric invites questions about the sample, labels and how it was computed.

### Gaps
- No quantitative weighting of these signals from any employer. No evidence on whether evals sway an intern screen specifically: all evals-as-differentiator claims come from people hiring AI engineers or from parties selling training.
- Measured evidence that personal projects improve intern hiring outcomes was not found. The largest survey surfaced is HackerRank 2017 (older source, 39,441 developers, vendor, perceived value only; snippet).
