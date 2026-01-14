"""
Pydantic models for API responses.
"""

from pydantic import BaseModel, Field
from typing import Optional, Any


class ResponseMessage(BaseModel):
    """Response message from the assistant."""
    content: str
    role: str = "assistant"


class ThoughtResponse(BaseModel):
    """Thought process step in the response."""
    title: str
    description: Any
    props: Optional[dict[str, Any]] = Field(default_factory=dict)


class ActivityDetail(BaseModel):
    """Activity detail for citations."""
    id: Optional[int] = None
    number: Optional[int] = None
    type: Optional[str] = None
    label: Optional[str] = None
    source: Optional[str] = None
    query: Optional[str] = None


class ExternalResultMetadata(BaseModel):
    """Metadata for external search results."""
    id: Optional[str] = None
    title: Optional[str] = None
    url: Optional[str] = None
    snippet: Optional[str] = None
    activity: Optional[ActivityDetail] = None


class CitationActivityDetail(BaseModel):
    """Citation activity details."""
    id: Optional[str] = None
    number: Optional[int] = None
    type: Optional[str] = None
    source: Optional[str] = None
    query: Optional[str] = None


class DataPointsResponse(BaseModel):
    """Data points containing sources and citations."""
    text: list[str] = Field(default_factory=list)
    images: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    citation_activity_details: Optional[dict[str, CitationActivityDetail]] = None
    external_results_metadata: Optional[list[ExternalResultMetadata]] = None


class ResponseContext(BaseModel):
    """Context information in the response."""
    data_points: DataPointsResponse
    followup_questions: Optional[list[str]] = None
    thoughts: list[ThoughtResponse] = Field(default_factory=list)
    answer: Optional[str] = None


class ChatAppResponse(BaseModel):
    """Complete chat/ask response."""
    message: Optional[ResponseMessage] = None
    delta: Optional[ResponseMessage] = None
    context: ResponseContext
    session_state: Optional[str] = None
    error: Optional[str] = None


class ConfigResponse(BaseModel):
    """Configuration/feature flags response."""
    showMultimodalOptions: bool = False
    showSemanticRankerOption: bool = True
    showQueryRewritingOption: bool = True
    showReasoningEffortOption: bool = False
    streamingEnabled: bool = True
    defaultReasoningEffort: Optional[str] = None
    defaultRetrievalReasoningEffort: Optional[str] = None
    showVectorOption: bool = True
    showUserUpload: bool = False
    showLanguagePicker: bool = True
    showSpeechInput: bool = False
    showSpeechOutputBrowser: bool = True
    showSpeechOutputAzure: bool = False
    showChatHistoryBrowser: bool = True
    showChatHistoryCosmos: bool = True
    showAgenticRetrievalOption: bool = False
    ragSearchTextEmbeddings: bool = True
    ragSearchImageEmbeddings: bool = False
    ragSendTextSources: bool = True
    ragSendImageSources: bool = False
    webSourceEnabled: bool = False
    sharepointSourceEnabled: bool = False


class HistoryMetadata(BaseModel):
    """Metadata for a chat history session."""
    id: str
    title: str
    timestamp: int


class HistoryListResponse(BaseModel):
    """Response for listing chat history sessions."""
    sessions: list[HistoryMetadata]
    continuation_token: Optional[str] = None


class HistoryResponse(BaseModel):
    """Response for retrieving a chat history session."""
    id: str
    answers: list[list[str]]  # List of [question, answer] pairs
