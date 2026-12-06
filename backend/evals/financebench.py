"""FinanceBench preview over the PDFs converted in phase 0. THIS SPENDS OPENAI MONEY (cents).

A preview, not the FinanceBench score: chunks live in memory instead of Postgres, keyword search
has no stemming, and the instructions drop the five-company rule. The answering model, output
type and grounding validator are the app's own. Stage 1 of docs/pdf-uploads-plan.md replaces this.

Run from backend/ after `python data/financebench_gate.py convert <doc>` for each document:
  uv run python -m evals.financebench --yes
  uv run python -m evals.financebench --limit 1 --yes   # one question, a smoke test
"""

import argparse
import asyncio
import csv
import json
import os
import pickle
import re
import sys
import time
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Annotated, NamedTuple

import numpy as np
from openai import AsyncOpenAI, OpenAIError
from pydantic import Field
from pydantic_ai import Agent, RunContext, capture_run_messages
from pydantic_ai.exceptions import (
    ModelAPIError,
    RunTimedOut,
    UnexpectedModelBehavior,
    UsageLimitExceeded,
)
from pydantic_ai.messages import ModelMessage, ToolCallPart
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.usage import RunUsage

from app.assistant import agent as app_agent
from app.assistant.outputs import DraftAnswer, GroundedAnswer
from app.config import settings
from app.grounding.validator import MIN_ID_CHARS, GroundingError, find_passage, validate
from app.retrieval import bm25
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import SourcePassage, keyword_terms
from app.retrieval.retriever import CANDIDATE_K, embed_query
from evals.eval_answers import environment, git_state, percentile

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "financebench"
GATE_DIR = DATA_DIR / "gate"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"
RUNS_DIR = Path(__file__).parent / "runs"
# Shared with bench_retrieval, so a run's searches can be replayed offline without new embeddings.
QUERY_EMBEDDINGS = RUNS_DIR / "embeddings.pkl"
NAMESPACE = uuid.UUID("6f1c2a52-3b0e-4f43-9d55-8a51f1c0b7e1")
EMBED_BATCH = 100

# Postgres's english config drops these too; it also stems, which this doesn't.
STOPWORDS = frozenset(
    ["a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", "by", "can", "did", "do", "does", "doing", "down", "during", "each", "few", "for", "from", "further", "had", "has", "have", "having", "he", "her", "here", "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me", "more", "most", "my", "no", "nor", "not", "now", "of", "off", "on", "once", "only", "or", "other", "our", "ours", "out", "over", "own", "same", "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs", "them", "then", "there", "these", "they", "this", "those", "through", "to", "too", "under", "until", "up", "very", "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom", "why", "will", "with", "you", "your"]
)
WORD = re.compile(r"[a-z0-9]+")

# The app's instructions, with the parts that assume five companies' 10-Ks swapped for documents.
INSTRUCTION_EDITS = {
    "You answer analysts' questions about the SEC 10-K filings of Apple (AAPL), Amazon (AMZN), Alphabet (GOOGL), Microsoft (MSFT) and NVIDIA (NVDA), fiscal years 2021 to 2025.":
        "You answer analysts' questions about the company filings and earnings reports listed below.",
    "- Search once for a company outside these five. If the results don't cover it, set `insufficient_evidence` to true and say only that the filings cover Apple, Amazon, Alphabet, Microsoft and NVIDIA, not that company. Give no figures or citations from the other companies, even on the same topic: they aren't evidence about it. If the question also asks about one of the five, answer that part as normal.":
        "- If no document covers the company or period asked about, set `insufficient_evidence` to true and say so. Never use one company's figures as evidence about another.",
    "- For a question about several companies, run one `search_filings` per company, in parallel, with `ticker` set.":
        "- When a question is about one company's filing or report, pass its title as `document`. For several documents, run one `search_documents` per document, in parallel.",
    "- Pass years as `fiscal_years`, and put all the years a company needs in one search: it returns passages from each. Keyword search ignores numbers in the query text.":
        "- Put the line item and its statement in the query. Keyword search works on words, so numbers in the query rarely help.",
}


def instructions() -> str:
    # Rendered for the original five companies, which INSTRUCTION_EDITS replaces by name.
    text = app_agent.INSTRUCTIONS.format(
        companies="Apple (AAPL), Amazon (AMZN), Alphabet (GOOGL), Microsoft (MSFT) and NVIDIA (NVDA)",
        names="Apple, Amazon, Alphabet, Microsoft and NVIDIA",
        count="five",
        first_year=2021,
        last_year=2025,
    )
    for old, new in INSTRUCTION_EDITS.items():
        assert old in text, f"instructions.md changed; update INSTRUCTION_EDITS: {old[:60]}"
        text = text.replace(old, new)
    return text


def words(text: str) -> list[str]:
    return [word for word in WORD.findall(text.lower()) if word not in STOPWORDS]


def phrase_text(text: str) -> str:
    # Stopwords keep their place, as tsvector positions do, so "capital and other spending" isn't
    # the phrase "capital spending".
    return " " + " ".join("_" if word in STOPWORDS else word for word in WORD.findall(text.lower())) + " "


class Row(NamedTuple):
    """What bm25.rank reads from a Postgres row."""

    id: uuid.UUID
    tf: dict[str, int]
    length: int
    phrase: bool
    all_words: bool


@dataclass
class Store:
    passages: dict[uuid.UUID, SourcePassage]
    doc_of: dict[uuid.UUID, str]
    pages: dict[uuid.UUID, list[int]]
    order: dict[str, list[uuid.UUID]]  # document title -> chunk ids in reading order
    titles: dict[str, str]  # document title -> "AMD 10K, 2022"
    vectors: dict[uuid.UUID, np.ndarray]
    counts: dict[uuid.UUID, Counter]
    joined: dict[uuid.UUID, str]
    stats: bm25.CorpusStats
    # Query text -> embedding, merged into QUERY_EMBEDDINGS when the run ends.
    queries: dict[str, list[float]] = field(default_factory=dict)


def document_info() -> dict[str, dict]:
    lines = (DATA_DIR / "financebench_document_information.jsonl").read_text(encoding="utf-8").splitlines()
    return {row["doc_name"]: row for row in map(json.loads, lines)}


async def embeddings(openai: AsyncOpenAI, doc_name: str, texts: list[str]) -> list[list[float]]:
    """Embedded once per document and cached, so reruns cost only the answers."""
    cache = EMBEDDINGS_DIR / f"{doc_name}.json"
    if cache.exists():
        saved = json.loads(cache.read_text(encoding="utf-8"))
        if saved["model"] == settings.OPENAI_EMBEDDING_MODEL and len(saved["vectors"]) == len(texts):
            return saved["vectors"]
    vectors = []
    for start in range(0, len(texts), EMBED_BATCH):
        response = await openai.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=texts[start : start + EMBED_BATCH],
            dimensions=settings.OPENAI_EMBEDDING_DIMENSIONS,
        )
        vectors += [item.embedding for item in response.data]
    EMBEDDINGS_DIR.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"model": settings.OPENAI_EMBEDDING_MODEL, "vectors": vectors}), encoding="utf-8")
    return vectors


async def load_store(openai: AsyncOpenAI, doc_names: list[str]) -> Store:
    info = document_info()
    store = Store({}, {}, {}, {}, {}, {}, {}, {}, bm25.CorpusStats(0, 0.0, {}))
    for doc_name in doc_names:
        doc = info[doc_name]
        chunks = json.loads((GATE_DIR / f"{doc_name}.json").read_text(encoding="utf-8"))["chunks"]
        vectors = await embeddings(openai, doc_name, [chunk["embed_text"] for chunk in chunks])
        store.titles[doc_name] = f"{doc['company']} {doc['doc_type'].upper()}, {doc['doc_period']}"
        store.order[doc_name] = []
        for chunk, vector in zip(chunks, vectors, strict=True):
            chunk_id = uuid.uuid5(NAMESPACE, f"{doc_name}:{chunk['chunk_index']}")
            store.passages[chunk_id] = SourcePassage(
                chunk_id=chunk_id,
                document_id=uuid.uuid5(NAMESPACE, doc_name),
                chunk_index=chunk["chunk_index"],
                ticker=doc["company"],
                fiscal_year=doc["doc_period"],
                form=doc["doc_type"].upper(),
                # Never shown to the model; SourcePassage requires a date and FinanceBench has none.
                filing_date=date(doc["doc_period"], 12, 31),
                section=None,
                page=chunk["pages"][0] if chunk["pages"] else None,
                source_url=doc["doc_link"],
                content=chunk["embed_text"],
            )
            store.doc_of[chunk_id] = doc_name
            store.pages[chunk_id] = chunk["pages"]
            store.order[doc_name].append(chunk_id)
            unit = np.asarray(vector)
            store.vectors[chunk_id] = unit / np.linalg.norm(unit)
            tokens = words(chunk["embed_text"])
            store.counts[chunk_id] = Counter(tokens)
            store.joined[chunk_id] = phrase_text(chunk["embed_text"])
    lengths = [sum(counts.values()) for counts in store.counts.values()]
    frequency = Counter(word for counts in store.counts.values() for word in counts)
    store.stats = bm25.CorpusStats(len(lengths), sum(lengths) / len(lengths), dict(frequency))
    return store


def keyword_ranking(store: Store, query: str, ids: list[uuid.UUID]) -> list[uuid.UUID]:
    query = keyword_terms(query)
    unique = set(words(query))
    # Leading and trailing stopwords drop out, as in phraseto_tsquery.
    phrase = f" {phrase_text(query).strip('_ ')} "
    rows = []
    for chunk_id in ids:
        counts = store.counts[chunk_id]
        tf = {term: counts[term] for term in unique if counts[term]}
        if tf:
            rows.append(Row(chunk_id, tf, sum(counts.values()), phrase in store.joined[chunk_id], len(tf) == len(unique)))
    return bm25.rank(rows, store.stats)[:CANDIDATE_K]


async def search(store: Store, openai: AsyncOpenAI, query: str, document: str | None) -> list[SourcePassage]:
    """Semantic and keyword rankings fused as in retriever.search, over the documents in memory."""
    ids = store.order[document] if document else list(store.passages)
    if query not in store.queries:
        store.queries[query] = await embed_query(openai, query)
    query_vector = np.asarray(store.queries[query])
    similarity = {chunk_id: float(store.vectors[chunk_id] @ query_vector) for chunk_id in ids}
    semantic = sorted(ids, key=lambda chunk_id: -similarity[chunk_id])[:CANDIDATE_K]
    fused = reciprocal_rank_fusion([semantic, keyword_ranking(store, query, ids)])
    return [store.passages[chunk_id] for chunk_id, _ in fused[: app_agent.SEARCH_K]]


@dataclass
class Deps:
    openai: AsyncOpenAI
    store: Store
    # Same meaning as AgentDeps: the grounding validator reads ledger and searches.
    ledger: dict[uuid.UUID, SourcePassage] = field(default_factory=dict)
    searches: int = 0
    reads: int = 0
    # What each search returned, in order, so retrieval can be replayed and compared offline.
    retrieved: list[dict] = field(default_factory=list)


fb_agent = Agent(
    deps_type=Deps,
    output_type=DraftAnswer,
    instructions=instructions(),
    retries={"tools": 2, "output": 3},
    model_settings={"max_tokens": app_agent.MAX_OUTPUT_TOKENS},
)
fb_agent.output_validator(app_agent.grounded)


@fb_agent.instructions
def document_list(ctx: RunContext[Deps]) -> str:
    listed = "\n".join(f"- `{title}`: {label}" for title, label in ctx.deps.store.titles.items())
    return f"## Documents\n\nPass these titles as `document`:\n{listed}"


def recorded(deps: Deps, passages: list[SourcePassage]) -> str:
    if not passages:
        return "No passages found."
    deps.ledger.update({passage.chunk_id: passage for passage in passages})
    return "\n\n".join(
        f"chunk_id: {str(passage.chunk_id)[:MIN_ID_CHARS]}\n"
        f"{deps.store.doc_of[passage.chunk_id]} ({deps.store.titles[deps.store.doc_of[passage.chunk_id]]}), "
        f"{passage.location}\n{passage.content}"
        for passage in passages
    )


@fb_agent.tool
async def search_documents(ctx: RunContext[Deps], query: str, document: str | None = None) -> str:
    """Search the documents by meaning and keywords.

    Args:
        query: What to look for, in plain words.
        document: Limit the search to one document, by its exact title.
    """
    deps = ctx.deps
    if deps.searches >= app_agent.MAX_SEARCHES or ctx.usage.total_tokens >= app_agent.MAX_RETRIEVAL_TOKENS:
        return app_agent.OVER_BUDGET
    deps.searches += 1
    if document and document not in deps.store.order:
        return f"No document titled {document!r}. The titles are: {', '.join(deps.store.order)}."
    passages = await search(deps.store, deps.openai, query, document)
    deps.retrieved.append({"query": query, "document": document, "chunks": [str(p.chunk_id) for p in passages]})
    return recorded(deps, passages)


@fb_agent.tool
async def read_chunk(ctx: RunContext[Deps], chunk_id: str) -> str:
    """Read one passage by its chunk_id.

    Args:
        chunk_id: The id of a passage.
    """
    return read(ctx, chunk_id, 0, 0)


@fb_agent.tool
async def read_surrounding_chunks(
    ctx: RunContext[Deps],
    chunk_id: str,
    before: Annotated[int, Field(ge=0, le=3)] = 1,
    after: Annotated[int, Field(ge=0, le=3)] = 1,
) -> str:
    """Read a passage with the chunks around it, in reading order.

    Args:
        chunk_id: The id of the passage in the middle.
        before: Chunks to read before it.
        after: Chunks to read after it.
    """
    return read(ctx, chunk_id, before, after)


def read(ctx: RunContext[Deps], reference: str, before: int, after: int) -> str:
    deps = ctx.deps
    if deps.reads >= app_agent.MAX_READS or ctx.usage.total_tokens >= app_agent.MAX_RETRIEVAL_TOKENS:
        return app_agent.OVER_BUDGET
    deps.reads += 1
    passage = find_passage(deps.ledger, reference)
    if passage is None:
        return recorded(deps, [])
    order = deps.store.order[deps.store.doc_of[passage.chunk_id]]
    at = order.index(passage.chunk_id)
    return recorded(deps, [deps.store.passages[c] for c in order[max(at - before, 0) : at + after + 1]])


def evidence_pages(question: dict) -> set[tuple[str, int]]:
    # FinanceBench pages are zero-based; Docling's are one-based (confirmed in phase 0).
    return {(e["doc_name"], e["evidence_page_num"] + 1) for e in question["evidence"]}


def hits_evidence(store: Store, chunk_ids, wanted: set[tuple[str, int]]) -> bool:
    return any((store.doc_of[c], page) in wanted for c in chunk_ids for page in store.pages[c])


def searches_in(messages: list[ModelMessage]) -> list[dict]:
    parts = [part for message in messages for part in message.parts]
    return [p.args_as_dict() for p in parts if isinstance(p, ToolCallPart) and p.tool_name == "search_documents"]


async def run_once(openai: AsyncOpenAI, store: Store, question: dict, model_name: str) -> dict:
    deps = Deps(openai, store)
    model = OpenAIChatModel(model_name, provider=OpenAIProvider(openai_client=openai))
    usage = RunUsage()
    started = time.monotonic()
    result: GroundedAnswer | None = None
    status = "answered"
    with capture_run_messages() as messages:
        try:
            run = await fb_agent.run(
                question["question"],
                deps=deps,
                model=model,
                usage_limits=app_agent.LIMITS,
                usage=usage,
                timeout=app_agent.RUN_TIMEOUT_SECONDS,
            )
            result = validate(run.output, deps.ledger, deps.searches)
        # Same failure buckets as app_agent.answer.
        except UsageLimitExceeded:
            status = "limit"
        except (ModelAPIError, RunTimedOut, OpenAIError):
            status = "upstream"
        except (UnexpectedModelBehavior, GroundingError):
            status = "grounding"
    wanted = evidence_pages(question)
    cited = [p.chunk_id for p in result.cited_passages] if result else []
    return {
        "id": question["financebench_id"],
        "doc_name": question["doc_name"],
        "question_type": question["question_type"],
        "question": question["question"],
        "gold": question["answer"],
        "status": status,
        "refused": bool(result) and (result.insufficient_evidence or not result.citations),
        "answer": result.answer if result else "",
        "calculations": result.calculations if result else [],
        # validate() puts the full id on each citation; cited_passages drops repeats, so don't zip.
        "citations": [
            {
                "number": c.number,
                "document": store.doc_of[uuid.UUID(c.chunk_id)],
                "pages": store.pages[uuid.UUID(c.chunk_id)],
                "quote": c.quote,
            }
            for c in result.citations
        ] if result else [],
        "evidence_pages": sorted(wanted),
        "evidence_retrieved": hits_evidence(store, deps.ledger, wanted),
        "evidence_cited": hits_evidence(store, cited, wanted),
        "searches": searches_in(messages),
        "retrieved": deps.retrieved,
        "seconds": round(time.monotonic() - started, 1),
        "input_tokens": usage.input_tokens,
        # Billed at about a tenth of the input price, so cost needs it separately.
        "cached_input_tokens": usage.cache_read_tokens,
        "output_tokens": usage.output_tokens,
    }


def count(records: list[dict], passes) -> str:
    hits = sum(1 for record in records if passes(record))
    return f"{hits}/{len(records)}"


def summary(records: list[dict]) -> list[str]:
    seconds = [r["seconds"] for r in records]
    return [
        f"Questions:          {len(records)}",
        f"Completed:          {count(records, lambda r: r['status'] == 'answered')}",
        f"Refused:            {count(records, lambda r: r['refused'])}",
        f"Evidence retrieved: {count(records, lambda r: r['evidence_retrieved'])}",
        f"Evidence cited:     {count(records, lambda r: r['evidence_cited'])}",
        f"Latency:            p50 {percentile(seconds, 0.5)}s, p95 {percentile(seconds, 0.95)}s",
        (
            f"Tokens per answer:  {sum(r['input_tokens'] for r in records) // len(records):,} in, "
            f"{sum(r['output_tokens'] for r in records) // len(records):,} out"
        ),
    ]


def save_query_embeddings(queries: dict[str, list[float]], model_key: tuple) -> None:
    # Merged and swapped in whole, so runs in parallel each add their queries instead of
    # clobbering the file or leaving it half-written for the next run's load.
    saved = pickle.loads(QUERY_EMBEDDINGS.read_bytes()) if QUERY_EMBEDDINGS.exists() else {}
    merged = {**(saved if saved.get("model") == model_key else {}), **queries, "model": model_key}
    temporary = QUERY_EMBEDDINGS.with_name(f"{QUERY_EMBEDDINGS.name}.{os.getpid()}.tmp")
    temporary.write_bytes(pickle.dumps(merged))
    temporary.replace(QUERY_EMBEDDINGS)


def write_grading_sheet(records: list[dict], path: Path) -> None:
    columns = ["id", "doc_name", "question", "gold", "answer", "correct", "note"]
    with path.open("w", encoding="utf-8", newline="") as sheet:
        writer = csv.DictWriter(sheet, columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({**r, "correct": "", "note": ""} for r in records)


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=int, help="only the first N questions")
    parser.add_argument("--yes", action="store_true", help="confirm the cost")
    parser.add_argument("--model", default=settings.OPENAI_CHAT_MODEL, help="answering model; the app's by default")
    parser.add_argument("--documents", nargs="+", help="only these converted documents; all by default")
    parser.add_argument("--exclude", nargs="+", type=Path, default=[], help="skip questions answered in these run files")
    parser.add_argument("--ids", nargs="+", help="only these question ids, e.g. financebench_id_00591")
    args = parser.parse_args()
    if not args.yes:
        parser.error("this spends money; add --yes to confirm")

    doc_names = args.documents or sorted(p.stem for p in GATE_DIR.glob("*.json") if p.stem != "pages")
    answered = {json.loads(line)["id"] for run in args.exclude for line in run.read_text(encoding="utf-8").splitlines()[1:]}
    lines = (DATA_DIR / "financebench_open_source.jsonl").read_text(encoding="utf-8").splitlines()
    questions = [
        q for q in map(json.loads, lines)
        if q["doc_name"] in doc_names and q["financebench_id"] not in answered
        and (not args.ids or q["financebench_id"] in args.ids)
    ][: args.limit]
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    store = await load_store(openai, doc_names)
    model_key = settings.OPENAI_EMBEDDING_MODEL, settings.OPENAI_EMBEDDING_DIMENSIONS
    saved = pickle.loads(QUERY_EMBEDDINGS.read_bytes()) if QUERY_EMBEDDINGS.exists() else {}
    if saved.get("model") == model_key:
        store.queries = {query: vector for query, vector in saved.items() if query != "model"}

    RUNS_DIR.mkdir(exist_ok=True)
    path = RUNS_DIR / f"financebench-preview-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}.jsonl"
    meta = {
        "setting": "preview: in-memory search, shared store",
        "documents": doc_names,
        "excluded_runs": [run.stem for run in args.exclude],
        "questions": len(questions),
        "model": args.model,
        "code": git_state(),
        **environment(),
    }
    records = []
    with path.open("w", encoding="utf-8") as output:
        output.write(json.dumps({"meta": meta}) + "\n")
        for question in questions:
            record = await run_once(openai, store, question, args.model)
            records.append(record)
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()
            print(f"{record['id']} {record['status']:<9} evidence {record['evidence_retrieved']!s:<5} {record['seconds']}s", flush=True)
    write_grading_sheet(records, path.with_name(f"{path.stem}_grading.csv"))
    save_query_embeddings(store.queries, model_key)
    print(f"\n{path.name}: {meta}\n" + "\n".join(summary(records)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
