# Claude web and desktop interface structure (as of 4 November 2026)

Reading guide. Everything under "Cited Findings" is verified from a source, and everything under "Inferences" is inferred. Each finding carries a tag: **[Page]** means the page itself was fetched and read through a summarising fetch tool, **[Search]** means it comes from a search-result summary and the page was not opened, and **[Third-party]** means a non-Anthropic source. Support articles mostly show relative dates ("Updated this week") rather than calendar dates, so these are recorded as seen on 2026-11-04.

No live claude.ai session or screenshots were inspected. The support centre documents features and labels, not layout geometry, so there are no verified pixel widths and little verified sidebar ordering. Labels here are behaviour descriptions and are not guaranteed to match a given account.

Two layouts exist at once. Chat and Cowork merged on 16 September 2026 with a staged rollout, and accounts not yet moved over still see the older layout. Enterprise organisations turn on by default on 16 November 2026, so this will keep shifting for some weeks.

## Sidebar: contents, order, collapsing, widths, recents grouping

### Takeaway
Confirmed sidebar and navigation destinations are Recents (a single mixed list of chats and tasks), a full-history "Chats and tasks" page, an Artifacts tab, Projects access, and a Code tab, with starred projects also in the panel. The top-to-bottom order, collapse behaviour, widths, and date grouping could not be verified.

### Cited Findings
- Under the unified experience, quick questions and longer tasks share one list labelled "Recents". Older Cowork tasks can be found by name there. Article shown as "Updated this week". [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- That same article does not describe sidebar or home-screen changes. The model picker and Code tab "stay where they were". [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Web chat management: find the chat in the left sidebar, or open "Chats and tasks" for the full history. Hover a row and click "⋮" for "Rename" or "Delete", and deletion asks for a second confirmation. Bulk deletion is "Chats and tasks" > "Select" > check rows. [Search] — [Delete or rename a conversation](https://support.claude.com/en/articles/8230524-delete-or-rename-a-conversation)
- "Everything you make is saved to the 'Artifacts' tab in the Claude sidebar", reachable from any conversation, and new artifacts can be started from templates there. [Page] — [What are artifacts and how do I use them?](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them)
- Projects are reached by hovering "over the left side of your account" and clicking "Projects", or via claude.ai/projects. Starred projects appear in the left-side panel for quick access. [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- Chat and Cowork "share one home for projects and artifacts" (7 July 2026). [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)
- Claude Desktop added a "Customize" section grouping skills, plugins, and connectors (25 February 2026). [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)
- The Code tab's sidebar is a separate design: one list of active and recent sessions, filterable by status, project, or environment, with optional grouping by project. Sessions auto-archive when their PR merges or closes (14 April 2026). This describes Code only, not chat. [Page] — [Redesigning Claude Code on desktop](https://claude.com/blog/claude-code-desktop-redesign)
- A February 2026 Reddit thread says project chats show in general recents, with a user asking for a toggle to separate them. No confirmation that this has changed. [Search] [Third-party] — [Reddit snapshot](https://reddit.sentinel-team.org/posts/1r590pj/snapshots/2026-02-15T08%3A48%3A54.104028Z)
- A 2026 third-party guide lists sidebar contents as history, search, starred chats, and projects. Low authority, and it may predate the merge. [Search] [Third-party] — [Claude mobile presentation](https://brendanjameslynskey.github.io/Claude/03-claude-ai/mobile.html)
- Chat starring and search in the side panel date back to June 2024. [Search] [Third-party] — [TestingCatalog](https://testingcatalog.com/anthropics-claude-ai-introduces-collaborative-projects-and-custom-instructions)
- A Firefox extension can "adjust the sidebar width or completely disable it from popping in" (its 1.5.0 release is January 2025). This shows that a pop-in hover behaviour existed then. [Search] [Third-party] — [Claude Sidebar Modifier](https://addons.mozilla.org/en-US/firefox/addon/claude-sidebar-modifier)

### Inferences
- The structural pattern is a limited Recents list in the sidebar plus a dedicated "Chats and tasks" page for full history and bulk actions. This follows from the sidebar-or-full-history wording.
- Rows reveal actions on hover ("⋮"), which keeps the list quiet, and mobile replaces this with long press or an overflow menu.
- Since project chats appear to mix into Recents and Cowork tasks now do too, Recents reads as one recency-ordered stream rather than per-type sections. Treat this as a moderate-confidence inference, because the Reddit evidence is from February 2026.

### Gaps
- Exact top-to-bottom sidebar order: no source found.
- Sidebar widths, resizing, and collapsed rail design: no source found.
- Whether Recents has date headings (Today, Yesterday and similar): no source found. Do not assume they exist.
- Whether chat starring or pinning still exists: the targeted support search returned nothing either way. Only starred *projects* are confirmed.
- Unverified recollection, to check against a live session: new chat at the top, a collapsible rail with a toggle, and account menu at the bottom.

## New chat and empty state

### Takeaway
Almost nothing about the empty state is documented. The verified points are behavioural: no mode choice before starting, every conversation starts as a chat, and accounts not yet migrated see "Chat" and "Cowork" options on the message box.

### Cited Findings
- There is no mode to pick. Claude chooses whether to answer directly or work on a task. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Until an account has the new experience, the message box shows separate "Chat" and "Cowork" options. Users cannot switch back after moving. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Every conversation starts as a chat. When a task needs code or files Claude continues it in a cloud session, then returns to chat. [Page] — [Enterprise unified experience setup](https://support.claude.com/en/articles/17444462-set-up-and-manage-the-new-unified-claude-experience-for-your-enterprise-organization)

### Inferences
- A sensible structural reading is one input surface whose behaviour escalates based on the request, rather than a mode selector.

### Gaps
- Greeting wording and behaviour, suggestion chips, composer position before versus after the first message, and how the title is generated: no source found.
- Unverified recollection, to check: a centred greeting and composer on the empty screen, with the composer moving to the bottom after the first message.

## Conversation column: width, message styling, actions, scroll

### Takeaway
No current column width is verified. The only evidence is a userscript targeting a Tailwind `max-w-3xl` limit, and a separate user report suggests such class-based overrides have gone stale. Message styling, per-message actions, and scroll behaviour were not found in the sources read.

### Cited Findings
- A userscript for claude.ai removes the chat width limit by overriding Tailwind's `max-w-3xl`. Version 1.0, date not established. [Search] [Third-party] — [Claude Artifact Width Fix](https://greasyfork.org/ar/scripts/555676-claude-artifact-width-fix/code)
- User reviews of a width extension say it stopped working because "they must have changed the CSS classes", so `max-w-3xl` may be outdated. [Search] [Third-party] — [Chat width extension](https://chromewebstore.google.com/detail/claude-ai-chat-screen-wid/bdjfokbknmpcknjlhofmpjfjonililkc?hl=en)
- Editing an earlier message creates a different version of the chat, with its own artifacts. [Page] — [What are artifacts and how do I use them?](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them)
- Branching a conversation from an earlier point is not available in the unified experience. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Interactive charts, diagrams, and visualisations can render inline in responses (12 March 2026). [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)
- Context compaction summarises earlier messages as a chat nears its limit (24 November 2025). [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)

### Inferences
- If `max-w-3xl` still applies, Tailwind's default for it is 48rem (768px). That value comes from Tailwind's defaults, not from a Claude source, so use it as a starting point rather than a measurement.
- The sources sit in tension: the artifacts article implies versioned edits, while the unified article says branching from an earlier point is unavailable. These may describe different things (editing a message versus a branch feature) or different layouts. Unresolved.

### Gaps
- How user and assistant messages differ visually, the set and order of message actions, and whether actions show on hover: no source found.
- Autoscroll, scroll-to-bottom control, and streaming behaviour: no source found.
- Unverified recollection, to check: user messages in a contained bubble, assistant messages as plain unboxed text, and copy, retry, and feedback actions beneath the assistant reply.

## Composer: attachments, model picker, tools, stop, shortcuts

### Takeaway
The composer is a message box with a "+" menu at lower left, which holds tools and creation actions. In the unified experience it also holds a per-conversation permission setting (Auto or Manual) and, on desktop, folder access. Model picker location and the stop control are not documented in what was read.

### Cited Findings
- "+" sits in the lower left of the chat window. In the older layout it holds "Web search" with a checkmark toggle. Article shown as "Updated over a month ago". [Page] — [Enable and use web search](https://support.claude.com/en/articles/10684626-enable-and-use-web-search)
- In the new experience "there's no web search toggle", and Claude searches when useful. [Page] — [Enable and use web search](https://support.claude.com/en/articles/10684626-enable-and-use-web-search)
- Research starts by typing `/deep-research` or via "+" below the chat input > "Research". [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- The message box holds a permission setting: "Auto" (default on Pro, Max, Ultra, and Team, with automated safety checks) or "Manual" (default on Enterprise, asks before each action). It applies to the whole conversation and can change at any time. Claude asks before permanently deleting files by default. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- You can stop or redirect Claude at any time. The control itself is not described. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- In Claude Desktop, a folder can be added under the message box, and the plus menu holds "Record a skill". Files can also be dragged onto the app icon. Guide has no publication date. [Page] — [Navigating the Claude desktop app](https://academy.claude.com/tutorials/navigating-the-claude-desktop-app)
- Opus 4 and 4.1 were removed from the "model selector" (16 January 2026), which confirms the term. [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)
- Enterprise admins (beta) can control which models and effort levels users can access (1 July 2026). [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)
- Efficient mode, when enabled by an admin, limits members to Sonnet and Haiku, and new sessions start at low effort. [Page] — [Enterprise unified experience setup](https://support.claude.com/en/articles/17444462-set-up-and-manage-the-new-unified-claude-experience-for-your-enterprise-organization)

### Inferences
- The composer pattern is a primary input with one catch-all "+" menu plus a small number of always-visible scoped settings. Slash commands duplicate menu items for keyboard users.
- Permission state sitting in the composer, rather than in settings, signals that it is scoped to the conversation.
- Effort levels are user-facing somewhere, given the admin controls, but the placement is unverified.

### Gaps
- Model picker position, attachment methods other than the above, paste and drag behaviour on the composer, the stop button's form, and send and newline keys: no source found.
- Unverified recollection, to check: Enter sends, Shift+Enter adds a newline, and the send button becomes stop during streaming.

## Projects: page layout, instructions, knowledge, chats, sharing

### Takeaway
This is the best-documented area. There is a projects list with three tabs and "+ New Project" at upper right. A project page has knowledge on the right, instructions, chats started inside the project, per-project memory, and "Share project" beside the name. The support article carries no confirmed post-merge date, so re-check against the unified layout.

### Cited Findings
- The list page has tabs "Your projects", "Organization", and "Shared with you", with "+ New Project" at upper right. Archived projects appear in an archived tab and at the bottom of the main list. [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- Creation asks for a name and description, which Claude cannot see. Team and Enterprise add a visibility choice: "Keep it private" or "Share with your broader organization". [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- The knowledge base is on the right side of the project's main page, and "+" adds documents, text files, or code snippets. Paid plans enable RAG mode automatically as knowledge nears the context limit. [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- "Set project instructions" then "Save instructions" applies guidance to all chats in the project. Context does not carry across chats unless added to knowledge. [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- Chats started inside a project inherit its instructions and knowledge. The dropdown beside a chat's name offers "Add to project", which opens a "Move chat" modal. The same dropdown removes or moves a chat. [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- Each project has its own memory. "Use account memory" under Memory on the project page separates it. [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- "Share project" sits to the right of the project name. Add people by name, email, or pasted list, with "Can view" or "Can edit" roles. "Remove access" is under the member's role and is creator-controlled. [Page] — [How can I create and manage projects?](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)
- Projects carry over in the merge. [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)

### Inferences
- The project page is a two-region layout: a main column for starting and listing chats, and a right rail for knowledge and likely instructions. Only the right-side knowledge location is stated. The rest follows from the description.
- Project scope is visible only in the name, the "Add to project" dropdown, and the project page. A chat does not need its own project shell.

### Gaps
- Where the new-chat composer and chat list sit on the project page, and whether instructions share the right rail: not stated.
- Whether the sidebar shows a project's chats as nested items: no source found. The evidence suggests they appear in Recents.

## Artifacts and side panels: opening, resizing, split, narrow windows

### Takeaway
The panel opens beside the conversation and has a header above the content. Entry via chat gives a panel, and entry via the Artifacts tab gives a full page with no panel. Escape unwinds one level at a time. Other beside-chat surfaces follow the same placement. Resizing, split ratio, and narrow-window behaviour are undocumented for the chat surface.

### Cited Findings
- An artifact opens in its own window beside the conversation. Template artifacts open on an editable canvas or page. [Page] — [What are artifacts and how do I use them?](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them)
- The article does not describe resizing, a fullscreen panel mode, or a version-history UI. In Slides, F makes a presentation full screen, and Cmd/Ctrl plus, minus, and 0 control zoom. [Page] — [What are artifacts and how do I use them?](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them)
- Keyboard flow: Tab to the artifact in the conversation, Return opens it, and focus moves into the panel. Artifacts opened from the Artifacts tab appear on their own page and have no panel. Article shown as "Updated this week". [Page] — [Use artifacts with a keyboard or screen reader](https://support.claude.com/en/articles/17457950-use-artifacts-with-a-keyboard-or-screen-reader)
- Focus order is header buttons, then content. Shift+Tab moves back to the header. [Page] — [Use artifacts with a keyboard or screen reader](https://support.claude.com/en/articles/17457950-use-artifacts-with-a-keyboard-or-screen-reader)
- Escape works in steps: close menu, popup, or dialog; leave the editing context until focus reaches the panel, which is announced as "Artifact panel" plus title; then Escape on the panel closes it. Focus returns to where it was opened or to the message box. Legacy artifacts have no Escape route out of content. [Page] — [Use artifacts with a keyboard or screen reader](https://support.claude.com/en/articles/17457950-use-artifacts-with-a-keyboard-or-screen-reader)
- Header controls: legacy artifacts have view code, copy, and download. Decks and designs have "Comment" (the label reports the open count) and "More comment options". Template artifacts have "Export". "Try fixing with Claude" appears on errors. [Page] — [Use artifacts with a keyboard or screen reader](https://support.claude.com/en/articles/17457950-use-artifacts-with-a-keyboard-or-screen-reader); [What are artifacts and how do I use them?](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them)
- F6 and Shift+F6 cycle editor areas in Slides and Design, with Cmd/Ctrl+F6 as the fallback. [Search] — [Use artifacts with a keyboard or screen reader](https://support.claude.com/en/articles/17457950-use-artifacts-with-a-keyboard-or-screen-reader)
- Drafts open beside the conversation. Highlight text, type a change, and Claude edits in place (12 June 2026). Docs show "Edit with Claude" on selection. [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes); [What are artifacts and how do I use them?](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them)
- Files Claude creates appear alongside the conversation. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Desktop's built-in browser is a panel next to the task, with its own tabs and history. [Page] — [Navigating the Claude desktop app](https://academy.claude.com/tutorials/navigating-the-claude-desktop-app)
- In the Code tab, every pane is drag-and-drop and can be arranged in any grid, covering terminal, file editor, diff viewer, and preview. Scope is Code only. [Page] — [Redesigning Claude Code on desktop](https://claude.com/blog/claude-code-desktop-redesign)
- On iOS and Android, results appear in the Artifacts tab. [Page] — [What are artifacts and how do I use them?](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them)

### Inferences
- The beside-chat right region is a general convention: artifacts, drafts, files, and the desktop browser all land there. Conversation stays on the left as the anchor, and the output sits to its right.
- Direct navigation to an output drops the conversation. A viewer needs two routes: panel when reached from a message, full page when reached from a list.
- The existence of a third-party width fix hints that users find the default artifact or chat split constraining, but this is weak evidence.

### Gaps
- Default split ratio, drag handle, minimum widths, whether chat is pushed or overlaid, and behaviour on narrow windows: no source found. The keyboard article is silent on all of these.
- Dedicated close button: the keyboard article does not describe one outside comment mode. Its existence is unconfirmed.
- Version switcher in the panel: not described.

## Citations: inline display and opening a source

### Takeaway
Citations are confirmed on every web search response, but the exact inline treatment is not. Sources conflict on inline markers versus a side panel, and the help centre does not say how a source opens.

### Cited Findings
- "Every response includes citations", described as direct citations to sources, source links for further reading, and relevant quotes where appropriate. Image results carry a link to the original page. The article does not say how a source opens. [Page] — [Enable and use web search](https://support.claude.com/en/articles/10684626-enable-and-use-web-search)
- March 2025 launch coverage describes inline citations. [Search] [Third-party] — [Dataconomy](https://dataconomy.com/2025/03/21/claude-ai-can-now-surf-the-web-yes-finally/); contradicted by a GEO-marketing page (updated May 2026) saying sources appear in a side panel rather than inline — [guptadeepak.com](https://guptadeepak.com/geo-compass/engines/claude/)

### Inferences
- The launch coverage and help-centre wording ("direct citations", "source links") together favour inline attribution with links. The side-panel claim comes from a lower-authority page but could reflect a later UI change. Moderate confidence only.

### Gaps
- Marker form (pill, superscript, or text link), hover preview, new tab versus in-app open, and any sources list or panel: no authoritative source found.
- Document or project-knowledge citations in the consumer app: no source found. The platform [Citations docs](https://platform.claude.com/docs/en/build-with-claude/citations) surfaced in search but cover the API, not the app UI, and were not read.

## Thinking and tool status: progress, collapse

### Takeaway
Tool activity is shown in the conversation (past-chat search is confirmed as a visible tool call), and tasks expose progress that can be followed from mobile. How thinking appears in the chat UI, including collapse behaviour, is not documented in what was found. The only explicit detail levels are in the Code tab.

### Cited Findings
- When Claude searches previous chats, this is reflected in the current chat as a tool call. [Search] — [Chat search and memory](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context)
- Claude works through multi-step tasks (searching, reading files, running code, assembling results), and several can run at once. Tasks started on a computer appear in mobile, where users can check progress, answer questions, and redirect. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Cloud tasks keep running after closing the laptop or leaving the page. Local tasks need Claude Desktop open. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- A first site action in the desktop browser prompts for allow once, always for that site, or deny. [Page] — [Navigating the Claude desktop app](https://academy.claude.com/tutorials/navigating-the-claude-desktop-app)
- Code tab view modes are Verbose, Normal, and Summary, from full detail to results only. Code only. [Page] — [Redesigning Claude Code on desktop](https://claude.com/blog/claude-code-desktop-redesign)
- At API level, adaptive thinking is steered by effort, and thinking summaries are returned only when `display` is set to summarized. This is API behaviour and says nothing about the app UI. [Search] — [Adaptive thinking](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking)

### Inferences
- Status follows the message stream rather than a separate monitor, and Code's three levels offer a directly reusable density model for tool activity.
- Inline questions and approvals are part of the progress surface, so a status design needs a waiting-for-user state as well as running and done.

### Gaps
- Chat UI for thinking (expandable block, collapsed label, or timer), tool-step grouping, and collapse defaults: no source found.
- The Sidebar, composer, and message-level indicator for a running or waiting task: no source found.

## Search, settings, keyboard shortcuts, responsive and mobile

### Takeaway
Search has a known gap in unified accounts. Settings sections are well attested by name. The only documented shortcuts are for quick entry, the Code tab, artifacts, and Docs, and no consolidated list for the main chat window was found. Web responsive behaviour is undocumented, while mobile has specific documented gestures.

### Cited Findings
- Search does not cover older Cowork tasks in the unified experience. [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Paid plans can ask Claude to find past conversations in chat. This is controlled by "Search and reference chats" under Settings > Your Claude. [Search] — [Chat search and memory](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context)
- Settings labels seen: "Instructions for Claude" in "Settings > Your Claude" ("Settings > Account" in the older layout), "Settings > Usage", "Storage folder", and "Trusted folders". [Page] — [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Also Settings > Memory with Topics (25 August 2026), and Settings > Reflect plus Settings > Time and focus (9 July 2026). [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)
- Desktop settings are at claude.ai/desktop/settings/desktop with an Extensions subpage, and include Menu bar, System tray, quick-entry shortcut, Caps Lock voice input, preferred browser, computer use, and "Keep computer awake". [Page] — [Navigating the Claude desktop app](https://academy.claude.com/tutorials/navigating-the-claude-desktop-app)
- Quick entry: double-tap Option on Mac, a user-set shortcut on Windows and Linux (beta). It opens a small window over the current app. Mac voice uses Caps Lock. Mac screenshots capture a hovered window or dragged area. [Page] — [Navigating the Claude desktop app](https://academy.claude.com/tutorials/navigating-the-claude-desktop-app)
- Third-party-deployment docs give the built-in quick-entry default as double-tap Option on macOS and Ctrl+Alt+Space elsewhere. [Search] — [Desktop configuration reference](https://claude.com/docs/third-party/claude-desktop/configuration)
- Code tab: Cmd/Ctrl+/ shows all shortcuts, and Cmd/Ctrl+; opens a side chat that reads the main thread's context but sends nothing back. [Page] — [Redesigning Claude Code on desktop](https://claude.com/blog/claude-code-desktop-redesign)
- Docs: Cmd/Ctrl+/ opens a shortcut list for the doc, and from the panel's header the same shortcut opens the list for Claude itself. [Search] — [Claude Docs keyboard shortcuts](https://support.claude.com/en/articles/17458093-claude-docs-keyboard-shortcuts)
- Mobile: iOS long press on a chat for rename or delete; Android "⋮" at top right of an open chat; bulk delete via a checklist icon in the chat list. [Search] — [Delete or rename a conversation](https://support.claude.com/en/articles/8230524-delete-or-rename-a-conversation)
- Unified experience rollout covers web, desktop, and mobile. The release notes name Pro and Max, while the help article adds Ultra, and Team (beta) and Enterprise follow the admin setting. [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes); [Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)
- Enterprise default-on date is 16 November 2026. [Page] — [Enterprise unified experience setup](https://support.claude.com/en/articles/17444462-set-up-and-manage-the-new-unified-claude-experience-for-your-enterprise-organization)
- Claude Duet is a separate new app (research preview, 21 October 2026), so it is outside this chat-structure map. [Page] — [Release notes](https://support.claude.com/en/articles/12138966-release-notes)

### Inferences
- Cmd/Ctrl+/ as "show shortcuts" looks like a consistent convention across Code and Docs. Its status in the main chat window is unconfirmed.
- Two search concepts exist: a sidebar-level find and conversational retrieval through Claude itself.
- On mobile, artifacts appear to shift from a side panel to a dedicated tab, since panels have no room. This is inferred from the Artifacts-tab note and not stated as responsive behaviour.

### Gaps
- Consolidated shortcut list for the main chat window (new chat, search, toggle sidebar): none found, and the search summary explicitly reported this.
- Search UI form (modal, page, or filters), and whether it matches titles or full content: no source found.
- Web breakpoints, sidebar overlay at narrow widths, and panel behaviour on tablets: no source found.
- All of the above and the earlier geometry gaps need live inspection of a logged-in claude.ai session, ideally on both the unified and older layouts.
