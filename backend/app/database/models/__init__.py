# Import every model so Base.metadata knows all tables (Alembic autogenerate reads it).
from app.database.models.base import Base
from app.database.models.chat_message import ChatMessage
from app.database.models.chat_thread import ChatThread
from app.database.models.document_chunk import DocumentChunk
from app.database.models.filing_request import FilingRequest
from app.database.models.message_citation import MessageCitation
from app.database.models.profile import Profile
from app.database.models.project import Project
from app.database.models.project_chart_pin import ProjectChartPin
from app.database.models.project_pin import ProjectPin
from app.database.models.source_document import SourceDocument

__all__ = [
    "Base",
    "ChatMessage",
    "ChatThread",
    "DocumentChunk",
    "FilingRequest",
    "MessageCitation",
    "Profile",
    "Project",
    "ProjectChartPin",
    "ProjectPin",
    "SourceDocument",
]
