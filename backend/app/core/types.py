"""
Type definitions for the RAG application.
These types are used across the application for type safety and documentation.
"""

from dataclasses import dataclass, field
from typing import Any, Optional
from enum import Enum


class RetrievalMode(str, Enum):
    """Document retrieval modes."""
    HYBRID = "hybrid"
    VECTORS = "vectors"
    TEXT = "text"


class VectorFieldOptions(str, Enum):
    """Vector field options for search."""
    EMBEDDING = "embedding"
    IMAGE_EMBEDDING = "imageEmbedding"
    BOTH = "both"


@dataclass
class Document:
    """Represents a document from search results."""
    id: Optional[str]
    content: Optional[str]
    sourcepage: Optional[str]
    sourcefile: Optional[str]
    oids: Optional[list[str]]
    groups: Optional[list[str]]
    captions: list[str] = field(default_factory=list)
    score: Optional[float] = None
    reranker_score: Optional[float] = None
    images: list[str] = field(default_factory=list)
    activity: Optional[str] = None


@dataclass
class DataPoints:
    """Data points containing sources and citations."""
    text: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    external_results_metadata: list[dict] = field(default_factory=list)
    citation_activity_details: dict = field(default_factory=dict)


@dataclass
class ThoughtStep:
    """Represents a step in the thought process."""
    title: str
    description: Any
    props: dict = field(default_factory=dict)


@dataclass
class ExtraInfo:
    """Extra information about the response."""
    data_points: DataPoints
    thoughts: list[ThoughtStep]
    followup_questions: list[str] = field(default_factory=list)
    answer: Optional[str] = None
