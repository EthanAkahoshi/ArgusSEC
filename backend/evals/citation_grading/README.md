# Citation-support grading sheet

`sheet.csv` is a blind hand-grading set: each row pairs a sentence from an agent answer with the quote
it cited, plus where that quote sits in the filing (`filing`, 1-based `line`, `location`).

## How it was sampled

`evals/build_citation_set.py` (stdlib only, seeded with `random.Random(0)`) reads the frozen runs
`runs/test-20261108-010804.jsonl` and `runs/test2-20261108-083950.jsonl`. For every non-refusal
question it takes the run-1 answer (or the lowest-numbered run that was answered with citations) and
picks one citation from it. Rows are shuffled and numbered `C01`...

Some rows are planted decoys whose quote does not support their sentence. Which ones is recorded only
in an answer key kept outside the repo; nothing on the sheet marks them. Regenerating the sheet:

```text
uv run python -m evals.build_citation_set <path/outside/the/repo/citation_key.json>
```

## Grading rule

Open the filing at `line` and read the quote with its table headers and surrounding context.

- `supported` = `y` only if the passage supports every claim in the sentence: figure, unit, period
  and company.
- Otherwise `n`, with a short `note` saying which claim fails.
