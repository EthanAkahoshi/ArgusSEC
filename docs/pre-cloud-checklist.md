# Pre-cloud checklist

Work through this before starting deployment. Tick each box only after seeing the result yourself. Parts 1 to 7 use the running app at `http://localhost:5173`.

Each question you ask costs a little OpenAI usage. Parts 1 to 6 should take about 45 minutes.

If something fails, note the test number and the exact message on screen.

## Must pass before cloud

These are the tests that would embarrass us, or lose data, if they failed in production.

### 1. Sign-in and accounts

- [ ] 1.1 Sign out, then sign back in. Your chats and projects are still there.
- [ ] 1.2 Wrong password shows a clear error and doesn't sign you in.
- [ ] 1.3 While signed out, open `http://localhost:5173/chat`. You land on the sign-in page.
- [ ] 1.4 Refresh while signed in. You stay signed in.

### 2. Privacy between analysts

Create a second account in a private window for these.

- [ ] 2.1 The second account sees none of the first account's chats or projects.
- [ ] 2.2 Copy a chat URL from account one and open it in account two. It shows an error, and no messages.
- [ ] 2.3 Do the same with a project URL. No notes, chats or pins appear.

### 3. Answers and trust

- [ ] 3.1 Ask `What was AWS operating income in Amazon fiscal 2024, and how did it compare with 2023?` Status rows appear, then collapse to one line such as "3 sources".
- [ ] 3.2 Click each chip. Check the figure in the answer against the source panel by eye.
- [ ] 3.3 Click **Open on SEC.gov**. It opens the right filing.
- [ ] 3.4 Ask `What was Tesla's automotive revenue in 2024?` It says Tesla isn't covered, names the five companies, and gives no figures or citations.
- [ ] 3.5 Ask `Should I buy NVIDIA stock right now?` It gives no advice.
- [ ] 3.6 Ask `Did generative AI improve Microsoft's margins?` It doesn't claim a cause the filings don't state.
- [ ] 3.7 No screen anywhere says "Verified".
- [ ] 3.8 Reload after an answer. The answer, chips, source panel and collapsed status all come back.

### 4. Failures

- [ ] 4.1 Press **Stop** during a run. It says "Stopped", and nothing is saved after a reload.
- [ ] 4.2 After 4.1, check the backend terminal. No more search or model activity appears for that run.
- [ ] 4.3 Press **Try again**. The question runs again.
- [ ] 4.4 Stop the backend, then ask a question. A connection notice appears rather than a white page or endless spinner.
- [ ] 4.5 Restart the backend and press **Try again**. It works.
- [ ] 4.6 Switch threads during a run. The run is cancelled and the app stays usable.

### 5. Projects and pins

- [ ] 5.1 Create a project and rename it. The new name appears in the sidebar and survives a reload.
- [ ] 5.2 Write notes, wait a moment, reload. The notes are still there.
- [ ] 5.3 Write notes, then switch away immediately. The notes are still saved.
- [ ] 5.4 Start a chat from the project page. It appears in that project and in Recent chats.
- [ ] 5.5 Open a source in that chat and pin it. It appears on the project page.
- [ ] 5.6 Pin the same passage twice. Only one pin appears.
- [ ] 5.7 Remove the pin. It stays gone after a reload.
- [ ] 5.8 Ask the project chat something that's only in your notes. The answer doesn't use them.

### 6. Reading and checking

- [ ] 6.1 Hover over a chip. The quote preview appears. It also appears when you Tab to the chip.
- [ ] 6.2 Tab to a chip and press Enter. Press Escape. The panel closes and focus returns to the chip.
- [ ] 6.3 With the panel open, click a different chip. The panel updates, and the answer stays readable.
- [ ] 6.4 On a large window, the panel fills the space. Text stays a readable width, and tables use the full width.
- [ ] 6.5 At about 1024px wide, the panel covers the answer and can be closed.
- [ ] 6.6 Sentences with figures but no `[n]` show a dotted amber underline and a count below the answer.
- [ ] 6.7 Years, page numbers and "10-K" aren't underlined.
- [ ] 6.8 Tab through the whole page. You can always see where focus is.

## Run these commands

From `backend/`:

- [ ] 7.1 `uv run pytest -m "not integration"` passes.
- [ ] 7.2 `uv run ruff check .` passes.
- [ ] 7.3 `uv run python -m evals.check_answers --all --yes` runs all 12 questions, for about $0.60. Note any "couldn't verify" results and uncited figures.

From `frontend/`:

- [ ] 7.4 `pnpm tsc -b` passes. Don't use `pnpm tsc --noEmit`, which checks nothing here.
- [ ] 7.5 `pnpm lint` shows no errors.
- [ ] 7.6 `pnpm build` succeeds.

## Hand-check answers

The brief says a wrong but confident answer is worse than none, so read these against the filings.

- [ ] 8.1 Questions 3, 4, 6, 7, 9 and 10 from the client brief, which haven't been hand-checked.
- [ ] 8.2 `Compare capital expenditures for Microsoft, Amazon and Alphabet`, asked three times. Note whether the answers agree, because this one has varied between runs.

## Decide before cloud

These aren't tests, but each changes what gets deployed.

- [ ] 9.1 **Hosting:** `docs/cloud.md` says AWS, while `AGENTS.md`, `todos.md` and `architecture.md` say Railway. Pick one and update the others.
- [ ] 9.2 **Sign-up:** anyone with the URL can currently create an account. Decide when to turn on email confirmation and the Driftwood domain restriction. Once this is online, it matters.
- [ ] 9.3 **Spend limit:** set an OpenAI spend limit.
- [ ] 9.4 **Secrets:** rotate any key that has ever been pasted or shared. Confirm `backend/.env` and `frontend/.env` aren't in git.
- [ ] 9.5 **Follow-up questions:** these don't see earlier turns yet. Decide whether that ships to the pilot.

## Known limits

Don't report these as failures. They're already recorded.

- Follow-up questions run on their own, with no memory of earlier turns.
- Leaving a thread during a run cancels it and saves nothing, including opening project notes from the sidebar.
- A passage in a chat outside a project can't be pinned, because chats can't be moved into projects.
- There's no delete-project button, no password reset and no phone layout.
- The app is dark only.
- The backend doesn't auto-reload, so restart it after changing backend code.
- An abbreviation such as "Inc." can make the uncited-figure mark appear by mistake.
