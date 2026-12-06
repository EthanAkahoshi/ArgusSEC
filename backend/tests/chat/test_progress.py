from pydantic_ai.messages import (
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    OutputToolCallEvent,
    OutputToolResultEvent,
    PartEndEvent,
    PartStartEvent,
    ToolCallPart,
    ToolReturnPart,
)

from app.chat.progress import Progress, search_label


def tool_call(name, args, call_id, valid=True):
    return FunctionToolCallEvent(ToolCallPart(name, args, call_id), args_valid=valid)


def tool_done(name, call_id):
    return FunctionToolResultEvent(ToolReturnPart(name, "ok", call_id))


def output_part():
    return ToolCallPart("final_result", "{}", "out")


def output_checked(outcome="success"):
    return OutputToolResultEvent(ToolReturnPart("final_result", "x", "out", outcome=outcome))


def states(parts):
    return [(part["id"], part["data"]["state"]) for part in parts]


def test_search_labels_name_the_company_and_years():
    assert search_label({"ticker": "AMZN", "fiscal_years": [2024, 2023]}) == (
        "Searching Amazon filings, FY2023–FY2024"
    )
    assert search_label({"ticker": "NVDA", "fiscal_years": [2024]}) == (
        "Searching NVIDIA filings, FY2024"
    )
    assert search_label({"query": "tesla"}) == "Searching all filings"


def test_parallel_searches_finish_out_of_order():
    progress = Progress()
    apple = tool_call("search_filings", {"query": "x", "ticker": "AAPL"}, "a")
    amazon = tool_call("search_filings", {"query": "x", "ticker": "AMZN"}, "b")

    assert states(progress.update(apple)) == [("Searching Apple filings", "active")]
    assert states(progress.update(amazon)) == [("Searching Amazon filings", "active")]
    assert states(progress.update(tool_done("search_filings", "b"))) == [
        ("Searching Amazon filings", "done")
    ]
    assert progress.rows["Searching Apple filings"] == "active"


def test_repeated_reads_share_a_row_until_the_last_returns():
    progress = Progress()
    progress.update(tool_call("read_chunk", {"chunk_id": "a"}, "1"))
    progress.update(tool_call("read_surrounding_chunks", {"chunk_id": "b"}, "2"))

    assert progress.update(tool_done("read_chunk", "1")) == []
    assert states(progress.update(tool_done("read_surrounding_chunks", "2"))) == [
        ("Reading surrounding passages", "done")
    ]
    assert len(progress.rows) == 1


def test_rejected_tool_call_gets_no_row():
    progress = Progress()
    rejected = tool_call("search_filings", {"query": "x", "ticker": "TSLA"}, "a", valid=False)

    assert progress.update(rejected) == []
    assert progress.update(tool_done("search_filings", "a")) == []


def test_writing_checking_and_fixing_a_citation():
    progress = Progress()
    part = output_part()

    assert states(progress.update(PartStartEvent(index=0, part=part))) == [("Writing the answer", "active")]
    assert states(progress.update(PartEndEvent(index=0, part=part))) == [
        ("Writing the answer", "done"),
        ("Checking citations", "active"),
    ]
    assert states(progress.update(OutputToolCallEvent(part))) == []
    assert states(progress.update(output_checked("retried"))) == [
        ("Checking citations", "done"),
        ("Fixing a citation", "active"),
    ]
    assert states(progress.update(PartStartEvent(index=0, part=part))) == [("Fixing a citation", "active")]
    assert states(progress.update(PartEndEvent(index=0, part=part))) == [
        ("Fixing a citation", "done"),
        ("Checking citations", "active"),
    ]
    assert states(progress.update(output_checked())) == [("Checking citations", "done")]
    assert {state for _, state in states(progress.finished())} == {"done"}
    assert list(progress.rows) == ["Writing the answer", "Checking citations", "Fixing a citation"]


def test_other_tool_parts_are_ignored():
    assert Progress().update(PartStartEvent(index=0, part=ToolCallPart("search_filings", "{}", "a"))) == []


def test_searching_uploads_has_its_own_row():
    progress = Progress()
    assert progress.update(tool_call("search_uploads", {"query": "rent"}, "a"))[0]["id"] == "Searching your uploads"
