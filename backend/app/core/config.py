"""
Configuration management using Pydantic Settings.
Environment variables are loaded from .env file or system environment.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="allow"
    )

    # ===== Azure AI Search =====
    AZURE_SEARCH_SERVICE: str
    AZURE_SEARCH_INDEX: str = "gptkbindex"
    AZURE_SEARCH_KEY: Optional[str] = None  # For API key auth (Vercel deployment)
    AZURE_SEARCH_SEMANTIC_RANKER: str = "default"
    AZURE_SEARCH_QUERY_TYPE: str = "simple"
    AZURE_SEARCH_QUERY_LANGUAGE: str = "en-us"
    AZURE_SEARCH_QUERY_SPELLER: str = "lexicon"
    AZURE_SEARCH_FIELD_NAME_CONTENT: str = "content"
    AZURE_SEARCH_FIELD_NAME_SOURCEPAGE: str = "sourcepage"
    AZURE_SEARCH_FIELD_NAME_SOURCEFILE: str = "sourcefile"
    AZURE_SEARCH_FIELD_NAME_CATEGORY: str = "category"
    AZURE_SEARCH_FIELD_NAME_EMBEDDING: str = "embedding"
    AZURE_SEARCH_FIELD_NAME_IMAGEEMBEDDING: str = "imageEmbedding"

    # ===== Azure Storage =====
    AZURE_STORAGE_ACCOUNT: str
    AZURE_STORAGE_CONTAINER: str = "content"
    AZURE_STORAGE_KEY: Optional[str] = None  # For API key auth (Vercel deployment)
    AZURE_STORAGE_UPLOAD_CONTAINER: Optional[str] = None

    # ===== Azure OpenAI =====
    OPENAI_HOST: str = "azure"  # "azure", "openai", or "azure_custom"
    AZURE_OPENAI_SERVICE: Optional[str] = None
    AZURE_OPENAI_KEY: Optional[str] = None  # For API key auth (Vercel deployment)
    AZURE_OPENAI_CHATGPT_DEPLOYMENT: Optional[str] = None
    AZURE_OPENAI_CHATGPT_MODEL: str = "gpt-4o-mini"
    AZURE_OPENAI_EMB_DEPLOYMENT: Optional[str] = None
    AZURE_OPENAI_EMB_MODEL_NAME: str = "text-embedding-3-large"
    AZURE_OPENAI_EMB_DIMENSIONS: Optional[int] = None
    AZURE_OPENAI_API_VERSION: str = "2024-06-01"

    # OpenAI (non-Azure)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_ORGANIZATION: Optional[str] = None

    # ===== Azure Cosmos DB (Chat History) =====
    AZURE_COSMOSDB_ACCOUNT: Optional[str] = None
    AZURE_COSMOSDB_DATABASE: str = "chat_history"
    AZURE_COSMOSDB_CONVERSATIONS_CONTAINER: str = "conversations"

    # ===== Azure AI Vision (Multimodal) =====
    AZURE_VISION_ENDPOINT: Optional[str] = None

    # ===== Azure Document Intelligence =====
    AZURE_DOCUMENTINTELLIGENCE_SERVICE: Optional[str] = None

    # ===== Feature Flags =====
    USE_VECTORS: bool = True
    USE_MULTIMODAL: bool = False
    USE_USER_UPLOAD: bool = False
    USE_CHAT_HISTORY_COSMOS: bool = True
    USE_CHAT_HISTORY_BROWSER: bool = True

    # Search configuration
    RAG_SEARCH_TEXT_EMBEDDINGS: bool = True
    RAG_SEARCH_IMAGE_EMBEDDINGS: bool = False
    RAG_SEND_TEXT_SOURCES: bool = True
    RAG_SEND_IMAGE_SOURCES: bool = False

    # ===== Agentic RAG Configuration (NEW) =====
    ENABLE_AGENTIC_RAG: bool = False  # Master switch for agentic RAG
    AGENTIC_RAG_AUTO_MODE: bool = True  # Auto-detect when to use agentic RAG
    AGENTIC_RAG_DEFAULT_REASONING_EFFORT: str = "low"  # minimal | low | medium
    AGENTIC_RAG_ENABLE_WEB_SOURCE: bool = False  # Enable web search in agentic mode
    AGENTIC_RAG_ENABLE_SHAREPOINT_SOURCE: bool = False  # Enable SharePoint search
    AGENTIC_RAG_COMPLEXITY_THRESHOLD: int = 35  # Complexity score threshold for auto mode

    # ===== Model Configuration =====
    AZURE_OPENAI_TEMPERATURE: float = 0.7
    AZURE_OPENAI_TOP_P: float = 1.0
    AZURE_OPENAI_MAX_TOKENS: int = 1024
    AZURE_OPENAI_SEED: Optional[int] = None

    # Retrieval configuration
    AZURE_SEARCH_TOP_K: int = 5
    AZURE_SEARCH_ENABLE_IN_DOMAIN: bool = True
    AZURE_SEARCH_STRICTNESS: int = 3

    # Streaming
    AZURE_OPENAI_STREAM: bool = True

    # ===== Application Settings =====
    ALLOWED_ORIGIN: str = "*"

    # Single user ID (since no authentication)
    DEFAULT_USER_ID: str = "default_user"

    @property
    def is_azure_openai(self) -> bool:
        """Check if using Azure OpenAI."""
        return self.OPENAI_HOST.startswith("azure")

    @property
    def openai_endpoint(self) -> Optional[str]:
        """Get OpenAI endpoint URL."""
        if self.is_azure_openai and self.AZURE_OPENAI_SERVICE:
            return f"https://{self.AZURE_OPENAI_SERVICE}.openai.azure.com"
        return None

    @property
    def search_endpoint(self) -> str:
        """Get Azure Search endpoint URL."""
        return f"https://{self.AZURE_SEARCH_SERVICE}.search.windows.net"

    @property
    def storage_endpoint(self) -> str:
        """Get Azure Storage endpoint URL."""
        return f"https://{self.AZURE_STORAGE_ACCOUNT}.blob.core.windows.net"

    @property
    def cosmos_endpoint(self) -> Optional[str]:
        """Get Cosmos DB endpoint URL."""
        if self.AZURE_COSMOSDB_ACCOUNT:
            return f"https://{self.AZURE_COSMOSDB_ACCOUNT}.documents.azure.com:443/"
        return None


# Global settings instance
settings = Settings()
