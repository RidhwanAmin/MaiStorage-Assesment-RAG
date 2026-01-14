"""
Pydantic models for API requests.
"""

from pydantic import BaseModel, Field
from typing import Optional, Any
from app.core.types import RetrievalMode


class ChatMessage(BaseModel):
    """Represents a chat message."""
    role: str
    content: str


class ChatRequestOverrides(BaseModel):
    """Override settings for chat/ask requests."""
    retrieval_mode: Optional[RetrievalMode] = RetrievalMode.HYBRID
    semantic_ranker: Optional[bool] = True
    semantic_captions: Optional[bool] = False
    query_rewriting: Optional[bool] = True
    reasoning_effort: Optional[str] = None
    include_category: Optional[str] = None
    exclude_category: Optional[str] = None
    seed: Optional[int] = None
    top: Optional[int] = 5
    retrieval_reasoning_effort: Optional[str] = None
    temperature: Optional[float] = 0.7
    minimum_search_score: Optional[float] = None
    minimum_reranker_score: Optional[float] = None
    prompt_template: Optional[str] = None
    prompt_template_prefix: Optional[str] = None
    prompt_template_suffix: Optional[str] = None
    suggest_followup_questions: Optional[bool] = False
    send_text_sources: bool = True
    send_image_sources: bool = False
    search_text_embeddings: bool = True
    search_image_embeddings: bool = False
    language: str = "en"
    use_agentic_knowledgebase: bool = False
    use_web_source: Optional[bool] = False
    use_sharepoint_source: Optional[bool] = False


class ChatAppRequest(BaseModel):
    """Request model for chat/ask endpoints."""
    messages: list[ChatMessage]
    context: Optional[dict[str, Any]] = Field(default_factory=dict)
    session_state: Optional[str] = None

    @property
    def overrides(self) -> ChatRequestOverrides:
        """Get overrides from context."""
        overrides_dict = self.context.get("overrides", {})
        return ChatRequestOverrides(**overrides_dict)


class FileUploadRequest(BaseModel):
    """Request model for file upload."""
    filename: str
    content_type: str


class ChatHistorySaveRequest(BaseModel):
    """Request model for saving chat history."""
    id: str
    answers: list[list[str]]  # List of [question, answer] pairs
