import asyncio
import uuid
from datetime import date

import httpx
import pytest
from openai import APIConnectionError, AsyncOpenAI
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelResponse, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from structlog.testing import capture_logs

from app.assistant import agent as agent_module
from app.assistant.agent import OVER_BUDGET, UNKNOWN_TICKER, AnswerFailed, agent, answer
from app.database import uploads
from app.filings import corpus
from app.retrieval import retriever
from app.retrieval.queries import SourcePassage

ROW = "| North America | $14,877 | $24,967 |"
TABLE = f"|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |\n| - | - | - |\n{ROW}"
OPENAI = AsyncOpenAI(api_key="test")


def passage(content: str = TABLE) -> SourcePassage:
    return SourcePassage(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        chunk_index=1,
        ticker="AMZN",
        fiscal_year=2024,
        form="10-K",
        filing_date=date(2025, 2, 7),
        section="Item 7.",
        page=None,
        source_url="https://www.sec.gov/x.htm",
        content=content,
    )


SOURCE = passage()


def search(**args) -> ToolCallPart:
    return ToolCallPart("search_filings", {"query": "income", **args})


def draft(chunk_id: uuid.UUID, quote: str = ROW, text: str = "Income rose [1].") -> dict:
    citation = {"number": 1, "chunk_id": str(chunk_id), "quote": quote}
    return {"answer": text, "citations": [citation]}


REFUSAL = {"answer": "Not in the filings.", "citations": [], "insufficient_evidence": True}


class Script:
    """Plays one model turn per list; a dict is the final answer. The last turn repeats."""

    def __init__(self, *turns) -> None:
        self.turns = list(turns)
        self.seen = []

    def __call__(self, messages, info: AgentInfo) -> ModelResponse:
        self.seen = messages
        turn = self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]
        if isinstance(turn, Exception):
            raise turn
        if isinstance(turn, dict):
            return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, turn)])
        return ModelResponse(parts=turn)

    def parts(self, kind) -> list:
        return [p for message in self.seen for p in message.parts if isinstance(p, kind)]

    def retries(self) -> list[str]:
        return [p.content for p in self.parts(ToolReturnPart) if p.outcome == "retried"]


def run(script: Script, question: str = "How did income change?", user_id: uuid.UUID | None = None):
    async def go():
        with agent.override(model=FunctionModel(script)):
            return await answer(None, OPENAI, question, user_id=user_id)

    return asyncio.run(go())


@pytest.fixture
def calls(monkeypatch):
    """Fake retrieval: records each call and returns SOURCE."""
    made = []

    async def fake_search(engine, openai, query, tickers, fiscal_years, k, earlier_years=None, user_id=None,
                          kind="sec_10k", titles=None):
        searched_as.append(user_id)
        if kind == "upload":
            made.append(("uploads", titles))
            return [UPLOADED_SOURCE]
        made.append(("search", tickers, fiscal_years) + ((earlier_years,) if earlier_years else ()))
        return [SOURCE]

    async def fake_neighbors(engine, chunk_id, before, after, user_id=None):
        made.append(("neighbors", chunk_id, before, after))
        # As visible_to does in SQL: ALICE's private chunk is hers alone.
        visible = [SOURCE] + ([PRIVATE, UPLOADED_SOURCE] if user_id == ALICE else [])
        return [p for p in visible if p.chunk_id == chunk_id]

    async def coverage(engine, user_id):
        return corpus.merged(OWN.get(user_id, []))

    async def titles(engine, user_id):
        return UPLOADED.get(user_id, [])

    searched_as = []
    monkeypatch.setattr(retriever, "search", fake_search)
    monkeypatch.setattr(retriever, "neighbors", fake_neighbors)
    monkeypatch.setattr(corpus, "coverage", coverage)
    monkeypatch.setattr(uploads, "titles", titles)
    made_users.clear()
    made_users.extend([searched_as])
    return made


ALICE, BOB = uuid.uuid4(), uuid.uuid4()
# ALICE added Tesla's FY2019 10-K; BOB added nothing.
OWN = {ALICE: [("TSLA", 2019)]}
# Nobody has uploads unless a test adds some.
UPLOADED: dict = {}
PRIVATE = passage("Tesla private passage.")
made_users: list = []


def test_answer_cites_a_searched_passage(calls):
    script = Script([search()], draft(SOURCE.chunk_id))
    result = run(script)
    assert result.answer == "Income rose [1]."
    assert result.cited_passages == [SOURCE]


def test_tool_output_keeps_content_unmodified_and_names_the_location(calls):
    script = Script([search()], draft(SOURCE.chunk_id))
    run(script)
    [returned] = script.parts(ToolReturnPart)
    assert TABLE in returned.content
    assert f"chunk_id: {str(SOURCE.chunk_id)[:8]}" in returned.content
    assert "AMZN FY2024 10-K, filed 2025-02-07, Item 7." in returned.content


def test_search_filters_reach_the_retriever(calls):
    run(Script([search(ticker="AMZN", fiscal_years=[2024])], draft(SOURCE.chunk_id)))
    assert calls == [("search", ["AMZN"], [2024])]


def test_repeat_search_of_the_same_year_adds_the_year_before(calls):
    again = search(ticker="GOOGL", fiscal_years=[2023])
    script = Script([again], [search(ticker="GOOGL", fiscal_years=[2023])], draft(SOURCE.chunk_id))
    run(script)
    assert calls == [("search", ["GOOGL"], [2023]), ("search", ["GOOGL"], [2023], [2022])]
    assert "FY2022 was searched too" in script.parts(ToolReturnPart)[1].content


def test_a_different_company_or_year_is_not_a_repeat(calls):
    first = search(ticker="GOOGL", fiscal_years=[2023])
    script = Script([first], [search(ticker="MSFT", fiscal_years=[2023])], [search(ticker="GOOGL", fiscal_years=[2024])], draft(SOURCE.chunk_id))
    run(script)
    assert all(len(call) == 3 for call in calls)


def test_unknown_ticker_lists_the_valid_ones_without_touching_retrieval(calls):
    script = Script([search(ticker="Apple")], [search(ticker="AAPL")], draft(SOURCE.chunk_id))
    run(script)
    assert calls == [("search", ["AAPL"], None)]
    listed = UNKNOWN_TICKER.format(tickers="AAPL, AMZN, GOOGL, MSFT, NVDA")
    assert listed in [part.content for part in script.parts(ToolReturnPart)]
    assert not script.retries()


@pytest.fixture
def tesla_added(monkeypatch):
    """The corpus after a user added Tesla's FY2019 10-K."""
    monkeypatch.setattr(corpus, "COMPANY_NAMES", {**corpus.COMPANY_NAMES, "TSLA": "Tesla, Inc."})
    monkeypatch.setattr(corpus, "YEARS", {**corpus.YEARS, "TSLA": [2019]})


def test_an_added_company_is_searchable_and_named_to_the_model(calls, tesla_added):
    script = Script([search(ticker="TSLA", fiscal_years=[2019])], draft(SOURCE.chunk_id))
    seen = {}

    def model(messages, info: AgentInfo) -> ModelResponse:
        seen["instructions"] = messages[0].instructions
        [tool] = [tool for tool in info.function_tools if tool.name == "search_filings"]
        seen["ticker"] = tool.parameters_json_schema["properties"]["ticker"]["description"]
        return script(messages, info)

    async def go():
        with agent.override(model=FunctionModel(model)):
            return await answer(None, OPENAI, "Tesla revenue?")

    asyncio.run(go())
    assert calls == [("search", ["TSLA"], [2019])]
    assert "Microsoft (MSFT), NVIDIA (NVDA) and Tesla, Inc. (TSLA), fiscal years 2019 to 2025" in seen["instructions"]
    assert "outside these six" in seen["instructions"]
    assert seen["ticker"] == "Limit the search to one company: AAPL, AMZN, GOOGL, MSFT, NVDA or TSLA."


def test_the_original_corpus_keeps_the_original_tool_description(calls):
    script = Script([search()], draft(SOURCE.chunk_id))
    seen = {}

    def model(messages, info: AgentInfo) -> ModelResponse:
        [tool] = [tool for tool in info.function_tools if tool.name == "search_filings"]
        seen["ticker"] = tool.parameters_json_schema["properties"]["ticker"]["description"]
        return script(messages, info)

    async def go():
        with agent.override(model=FunctionModel(model)):
            return await answer(None, OPENAI, "?")

    asyncio.run(go())
    assert seen["ticker"] == "Limit the search to one company: AAPL, AMZN, GOOGL, MSFT or NVDA."


def test_company_outside_the_filings_can_be_refused_after_one_search(calls):
    result = run(Script([search(ticker="TSLA")], REFUSAL))
    assert result.insufficient_evidence
    assert calls == []


def test_year_after_the_filings_is_refused_without_touching_retrieval(calls):
    script = Script([search(ticker="MSFT", fiscal_years=[2030])], [search(ticker="MSFT", fiscal_years=[2030])], REFUSAL)
    assert run(script).insufficient_evidence
    assert calls == []
    returned = [part.content for part in script.parts(ToolReturnPart)]
    assert returned[0] == returned[1]
    assert "No filings for FY2030" in returned[0] and "isn't in the filings" in returned[0]


def test_years_after_the_filings_are_dropped_and_named(calls):
    script = Script([search(ticker="NVDA", fiscal_years=[2027, 2025, 2026])], draft(SOURCE.chunk_id))
    run(script)
    assert calls == [("search", ["NVDA"], [2025])]
    [returned] = script.parts(ToolReturnPart)
    assert returned.content.startswith("No filings for FY2026, FY2027:")
    assert TABLE in returned.content


def test_years_before_the_filings_search_the_first_filing(calls):
    script = Script([search(ticker="AAPL", fiscal_years=[2019, 2020, 2022])], draft(SOURCE.chunk_id))
    run(script)
    assert calls == [("search", ["AAPL"], [2021, 2022])]
    assert "No filing for FY2019, FY2020; searched FY2021" in script.parts(ToolReturnPart)[0].content


def test_repeat_search_of_the_first_year_adds_no_earlier_year(calls):
    again = search(ticker="GOOGL", fiscal_years=[2021])
    run(Script([again], [again], draft(SOURCE.chunk_id)))
    assert calls == [("search", ["GOOGL"], [2021]), ("search", ["GOOGL"], [2021])]


def test_read_chunk_adds_to_the_ledger(calls):
    chunk_id = str(SOURCE.chunk_id)
    run(Script([ToolCallPart("read_chunk", {"chunk_id": chunk_id})], draft(SOURCE.chunk_id)))
    assert calls == [("neighbors", SOURCE.chunk_id, 0, 0)]


def test_surrounding_chunks_are_read_and_their_range_is_bounded(calls):
    chunk_id = str(SOURCE.chunk_id)
    too_wide = ToolCallPart("read_surrounding_chunks", {"chunk_id": chunk_id, "before": 9})
    fine = ToolCallPart("read_surrounding_chunks", {"chunk_id": chunk_id, "before": 2})
    run(Script([too_wide], [fine], draft(SOURCE.chunk_id)))
    assert calls == [("neighbors", SOURCE.chunk_id, 2, 1)]


def test_unknown_chunk_reports_nothing_found(calls):
    script = Script([ToolCallPart("read_chunk", {"chunk_id": str(uuid.uuid4())})], [search()], REFUSAL)
    run(script)
    assert script.parts(ToolReturnPart)[0].content == "No passages found."


def test_soft_cap_stops_retrieval_and_tells_the_model_to_answer(calls, monkeypatch):
    monkeypatch.setattr(agent_module, "MAX_SEARCHES", 1)
    script = Script([search()], [search()], draft(SOURCE.chunk_id))
    run(script)
    assert len(calls) == 1
    assert script.parts(ToolReturnPart)[1].content == OVER_BUDGET


def test_token_soft_cap_stops_retrieval(calls, monkeypatch):
    monkeypatch.setattr(agent_module, "MAX_RETRIEVAL_TOKENS", 0)
    script = Script([search()])
    with pytest.raises(AnswerFailed):
        run(script)
    assert calls == []
    assert script.parts(ToolReturnPart)[0].content == OVER_BUDGET


def test_invented_chunk_is_corrected_on_retry(calls):
    script = Script([search()], draft(uuid.uuid4()), draft(SOURCE.chunk_id))
    assert run(script).cited_passages == [SOURCE]
    assert "not retrieved" in script.retries()[0]


def test_chunk_from_an_earlier_turn_must_be_read_again(calls):
    earlier = passage("Earlier answer passage that was not retrieved in this run.")
    script = Script(
        [search()],
        draft(earlier.chunk_id, earlier.content),
        draft(SOURCE.chunk_id),
    )
    assert run(script).cited_passages == [SOURCE]


def test_exhausted_retries_fail_without_leaking_the_draft(calls):
    invented = "Income tripled because of AI [1]."
    with pytest.raises(AnswerFailed) as failure:
        run(Script([search()], draft(uuid.uuid4(), text=invented)))
    assert failure.value.reason == "grounding"
    assert "tripled" not in str(failure.value)


def test_rejected_draft_is_logged_for_diagnosis(calls):
    with capture_logs() as logs:
        run(Script([search()], draft(uuid.uuid4(), text="Income tripled [1]."), draft(SOURCE.chunk_id)))
    [rejected] = [log for log in logs if log["event"] == "citations_rejected"]
    assert rejected["answer"] == "Income tripled [1]." and rejected["citations"] == [1]


FIGURE_REFUSAL = {
    "answer": "Apple doesn't report App Store revenue. Services were $96,169 million.",
    "citations": [],
    "insufficient_evidence": True,
}


def test_refusal_keeping_an_unsourced_figure_loses_that_sentence_on_the_last_retry(calls):
    script = Script([search()], FIGURE_REFUSAL)
    result = run(script)
    assert result.answer == "Apple doesn't report App Store revenue." and result.insufficient_evidence
    assert len(script.retries()) == 3


def test_answer_keeping_an_unsourced_figure_still_fails(calls):
    with pytest.raises(AnswerFailed):
        run(Script([search()], draft(SOURCE.chunk_id, text="Income rose [1]. Sales were $271,883 million [1].")))


def test_refusal_without_a_search_fails(calls):
    with pytest.raises(AnswerFailed) as failure:
        run(Script(REFUSAL))
    assert failure.value.reason == "grounding"


def test_refusal_after_a_search_is_an_answer(calls):
    result = run(Script([search()], REFUSAL))
    assert result.insufficient_evidence and result.cited_passages == []


def test_usage_limit_is_a_controlled_failure(calls):
    with pytest.raises(AnswerFailed) as failure:
        run(Script([search()]))
    assert failure.value.reason == "limit"


def test_model_outage_is_a_controlled_failure(calls):
    with pytest.raises(AnswerFailed) as failure:
        run(Script(ModelHTTPError(status_code=500, model_name="test")))
    assert failure.value.reason == "upstream"


def test_runs_share_no_ledger(calls):
    run(Script([search()], draft(SOURCE.chunk_id)))
    with pytest.raises(AnswerFailed):
        run(Script([search(query="other")], draft(uuid.uuid4())))
    script = Script(draft(SOURCE.chunk_id))
    with pytest.raises(AnswerFailed):
        run(script)
    assert "not retrieved" in script.retries()[0]


def test_short_ids_from_tool_output_work_end_to_end(calls):
    short_id = str(SOURCE.chunk_id)[:8]
    script = Script(
        [search()],
        [ToolCallPart("read_chunk", {"chunk_id": short_id})],
        draft(short_id),
    )
    result = run(script)
    assert result.citations[0].chunk_id == str(SOURCE.chunk_id)
    assert calls[1] == ("neighbors", SOURCE.chunk_id, 0, 0)


def test_malformed_chunk_id_reports_nothing_found(calls):
    script = Script([ToolCallPart("read_chunk", {"chunk_id": "nonsense"})], [search()], REFUSAL)
    run(script)
    assert script.parts(ToolReturnPart)[0].content == "No passages found."
    assert calls == [("search", None, None)]


def test_retrieval_outage_is_a_controlled_failure(monkeypatch):
    async def failing_search(*args, **kwargs):
        raise APIConnectionError(request=httpx.Request("POST", "https://api.openai.com"))

    monkeypatch.setattr(retriever, "search", failing_search)
    with pytest.raises(AnswerFailed) as failure:
        run(Script([search()]))
    assert failure.value.reason == "upstream"


def seen_by(user_id, question="?"):
    """What the model is told: its instructions and the search tool's ticker description."""
    seen = {}

    def model(messages, info: AgentInfo) -> ModelResponse:
        seen["instructions"] = messages[0].instructions
        [tool] = [tool for tool in info.function_tools if tool.name == "search_filings"]
        seen["ticker"] = tool.parameters_json_schema["properties"]["ticker"]["description"]
        seen["tools"] = {tool.name: tool.description for tool in info.function_tools}
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, REFUSAL)])

    async def go():
        with agent.override(model=FunctionModel(model)), pytest.raises(AnswerFailed):
            await answer(None, OPENAI, question, user_id=user_id)

    asyncio.run(go())
    return seen


ORIGINAL_INSTRUCTIONS = agent_module.INSTRUCTIONS.format(
    companies="Apple (AAPL), Amazon (AMZN), Alphabet (GOOGL), Microsoft (MSFT) and NVIDIA (NVDA)",
    names="Apple, Amazon, Alphabet, Microsoft and NVIDIA",
    count="five",
    first_year=2021,
    last_year=2025,
)


def test_a_user_without_added_filings_gets_the_original_prompt_byte_for_byte(calls):
    for user_id in (None, BOB):
        seen = seen_by(user_id)
        # The model sees the rendered text with its final newline stripped, as before.
        assert seen["instructions"] == ORIGINAL_INSTRUCTIONS.strip()
        assert seen["ticker"] == "Limit the search to one company: AAPL, AMZN, GOOGL, MSFT or NVDA."
        assert set(seen["tools"]) == {"search_filings", "read_chunk", "read_surrounding_chunks"}


def test_only_the_owner_is_told_about_an_added_filing(calls, monkeypatch):
    monkeypatch.setattr(corpus, "COMPANY_NAMES", {**corpus.COMPANY_NAMES, "TSLA": "Tesla, Inc."})
    alice = seen_by(ALICE)
    assert "NVIDIA (NVDA) and Tesla, Inc. (TSLA), fiscal years 2019 to 2025" in alice["instructions"]
    assert alice["ticker"].endswith("NVDA or TSLA.")
    assert "TSLA" not in seen_by(BOB)["instructions"]


def test_another_users_ticker_is_unknown(calls):
    script = Script([search(ticker="TSLA")], [search(ticker="TSLA")], REFUSAL)
    run(script, user_id=BOB)
    unknown = UNKNOWN_TICKER.format(tickers="AAPL, AMZN, GOOGL, MSFT, NVDA")
    assert script.parts(ToolReturnPart)[0].content == unknown
    assert calls == []
    run(Script([search(ticker="TSLA", fiscal_years=[2019])], draft(SOURCE.chunk_id)), user_id=ALICE)
    assert calls == [("search", ["TSLA"], [2019])]


def test_search_runs_as_the_asking_user(calls):
    run(Script([search()], draft(SOURCE.chunk_id)), user_id=BOB)
    assert made_users[0] == [BOB]


def test_another_users_private_chunk_reads_exactly_like_an_unknown_one(calls):
    reads = [
        ToolCallPart("read_chunk", {"chunk_id": str(PRIVATE.chunk_id)}),
        ToolCallPart("read_surrounding_chunks", {"chunk_id": str(PRIVATE.chunk_id), "before": 3, "after": 3}),
        ToolCallPart("read_chunk", {"chunk_id": str(uuid.uuid4())}),
    ]
    script = Script(reads, [search()], REFUSAL)
    result = run(script, user_id=BOB)
    assert [part.content for part in script.parts(ToolReturnPart)][:3] == ["No passages found."] * 3
    assert result.cited_passages == []


def test_bob_cannot_cite_alices_private_chunk(calls):
    script = Script([ToolCallPart("read_chunk", {"chunk_id": str(PRIVATE.chunk_id)})],
                    draft(PRIVATE.chunk_id, PRIVATE.content, "Tesla said so [1]."))
    with pytest.raises(AnswerFailed):
        run(script, user_id=BOB)
    script = Script([ToolCallPart("read_chunk", {"chunk_id": str(PRIVATE.chunk_id)})],
                    [search()], draft(PRIVATE.chunk_id, PRIVATE.content, "Tesla said so [1]."))
    assert run(script, user_id=ALICE).cited_passages == [PRIVATE]


UPLOADED_SOURCE = SourcePassage(
    chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), chunk_index=0, kind="upload", title="Lease 2024",
    ticker=None, fiscal_year=None, form=None, filing_date=None, section=None, page=3, source_url=None,
    content="The monthly rent is $4,200, payable on the first of each month.",
)
RENT_QUOTE = "The monthly rent is $4,200, payable on the first of each month."


@pytest.fixture
def alice_uploaded(monkeypatch):
    monkeypatch.setitem(UPLOADED, ALICE, ["Lease 2024", "Board minutes"])


def test_only_the_uploader_is_told_about_their_uploads(calls, alice_uploaded):
    alice = seen_by(ALICE)
    assert alice["instructions"].endswith(agent_module.UPLOADS_INSTRUCTIONS)
    assert alice["tools"]["search_uploads"].endswith('The user\'s uploads: "Lease 2024"; "Board minutes".')
    bob = seen_by(BOB)
    assert "search_uploads" not in bob["tools"] and "Uploaded documents" not in bob["instructions"]


def test_an_upload_is_searched_as_its_owner_rendered_by_title_and_page_and_cited(calls, alice_uploaded):
    script = Script([ToolCallPart("search_uploads", {"query": "rent"})],
                    draft(UPLOADED_SOURCE.chunk_id, RENT_QUOTE, "Rent is $4,200 [1]."))
    result = run(script, user_id=ALICE)
    [returned] = script.parts(ToolReturnPart)
    assert f'Uploaded document "Lease 2024", p. 3\n{UPLOADED_SOURCE.content}' in returned.content
    assert result.cited_passages == [UPLOADED_SOURCE]
    assert calls == [("uploads", None)] and made_users[0] == [ALICE]


def test_an_upload_search_can_name_one_upload_but_not_an_unknown_one(calls, alice_uploaded):
    script = Script([ToolCallPart("search_uploads", {"query": "rent", "document": "Someone else's"})],
                    [ToolCallPart("search_uploads", {"query": "rent", "document": "Lease 2024"})], REFUSAL)
    run(script, user_id=ALICE)
    unknown = agent_module.UNKNOWN_DOCUMENT.format(titles='"Lease 2024"; "Board minutes"')
    assert script.parts(ToolReturnPart)[0].content == unknown
    assert calls == [("uploads", ["Lease 2024"])]


def test_another_user_can_neither_read_nor_cite_an_upload(calls):
    read = ToolCallPart("read_chunk", {"chunk_id": str(UPLOADED_SOURCE.chunk_id)})
    script = Script([read], draft(UPLOADED_SOURCE.chunk_id, RENT_QUOTE, "Rent is $4,200 [1]."))
    with pytest.raises(AnswerFailed):
        run(script, user_id=BOB)
    assert script.parts(ToolReturnPart)[0].content == "No passages found."
