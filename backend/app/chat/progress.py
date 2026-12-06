from typing import Any

from pydantic_ai.messages import (
    AgentStreamEvent,
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    OutputToolResultEvent,
    PartEndEvent,
    PartStartEvent,
    ToolCallPart,
)

from app.chat.messages import COMPANY_NAMES

OUTPUT_TOOL = "final_result"
READING = "Reading surrounding passages"
SEARCHING_UPLOADS = "Searching your uploads"
WRITING = "Writing the answer"
CHECKING = "Checking citations"
FIXING = "Fixing a citation"


def search_label(args: dict[str, Any]) -> str:
    company = COMPANY_NAMES.get(args.get("ticker") or "")
    subject = f"Searching {company} filings" if company else "Searching all filings"
    years = sorted(args.get("fiscal_years") or [])
    if not years:
        return subject
    span = f"FY{years[0]}" if len(years) == 1 else f"FY{years[0]}–FY{years[-1]}"
    return f"{subject}, {span}"


def tool_label(call: ToolCallPart) -> str:
    if call.tool_name == "search_uploads":
        return SEARCHING_UPLOADS
    return search_label(call.args_as_dict()) if call.tool_name == "search_filings" else READING


class Progress:
    """Turns agent events into `data-status` parts. A row's label is its id, so repeats merge."""

    def __init__(self) -> None:
        self.rows: dict[str, str] = {}
        # Parallel calls finish out of order, so a row stays active until all its calls return.
        self.running: dict[str, str] = {}

    def part(self, label: str, state: str) -> dict[str, Any]:
        self.rows[label] = state
        return {"type": "data-status", "id": label, "data": {"label": label, "state": state}}

    def drafting(self) -> str:
        return FIXING if FIXING in self.rows else WRITING

    def update(self, event: AgentStreamEvent) -> list[dict[str, Any]]:
        match event:
            # A rejected call, such as an unknown ticker, never ran, so it gets no row.
            case FunctionToolCallEvent(part=call) if event.args_valid is not False:
                label = tool_label(call)
                self.running[call.tool_call_id] = label
                return [self.part(label, "active")]
            case FunctionToolResultEvent():
                label = self.running.pop(event.tool_call_id, None)
                if label is None or label in self.running.values():
                    return []
                return [self.part(label, "done")]
            case PartStartEvent(part=ToolCallPart(tool_name=name)) if name == OUTPUT_TOOL:
                return [self.part(self.drafting(), "active")]
            case PartEndEvent(part=ToolCallPart(tool_name=name)) if name == OUTPUT_TOOL:
                return [self.part(self.drafting(), "done"), self.part(CHECKING, "active")]
            case OutputToolResultEvent(part=result):
                checked = self.part(CHECKING, "done")
                if result.outcome == "retried":
                    return [checked, self.part(FIXING, "active")]
                return [checked]
        return []

    def finished(self) -> list[dict[str, Any]]:
        return [self.part(label, "done") for label in self.rows]
