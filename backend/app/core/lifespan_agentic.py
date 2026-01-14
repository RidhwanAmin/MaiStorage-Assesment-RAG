"""
Application lifespan management for Azure clients initialization and cleanup.
WITH AGENTIC RAG SUPPORT - Enhanced version of lifespan.py
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from azure.cosmos.aio import CosmosClient
from azure.identity.aio import AzureDeveloperCliCredential, get_bearer_token_provider, ManagedIdentityCredential
from azure.search.documents.aio import SearchClient
from azure.storage.blob.aio import BlobServiceClient
from fastapi import FastAPI
from openai import AsyncAzureOpenAI, AsyncOpenAI

# Try to import KnowledgeBase client (preview feature)
try:
    from azure.search.documents.knowledgebases.aio import KnowledgeBaseRetrievalClient
    KNOWLEDGEBASE_AVAILABLE = True
except ImportError:
    KnowledgeBaseRetrievalClient = None  # type: ignore
    KNOWLEDGEBASE_AVAILABLE = False

from app.approaches.chatreadretrieveread import ChatReadRetrieveReadApproach
from app.approaches.promptmanager import PromptyManager
from app.approaches.retrievethenread import RetrieveThenReadApproach
from app.core.config import settings
from app.prepdocslib.blobmanager import BlobManager, AdlsBlobManager
from app.prepdocslib.embeddings import ImageEmbeddings
from app.services.cosmos_history import CosmosHistoryService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Initialize Azure clients and approaches on startup, cleanup on shutdown.
    Enhanced with Agentic RAG support.
    """
    logger.info("Initializing Azure clients...")

    # ===== Azure Credential =====
    azure_credential = AzureDeveloperCliCredential(
        tenant_id=os.getenv("AZURE_TENANT_ID") if os.getenv("AZURE_TENANT_ID") else None,
        process_timeout=60
    )

    # ===== Azure AI Search =====
    search_client = SearchClient(
        endpoint=settings.search_endpoint,
        index_name=settings.AZURE_SEARCH_INDEX,
        credential=azure_credential,
    )

    # ===== Azure OpenAI / OpenAI =====
    if settings.is_azure_openai:
        token_provider = get_bearer_token_provider(
            azure_credential, "https://cognitiveservices.azure.com/.default"
        )
        openai_client = AsyncAzureOpenAI(
            api_version=settings.AZURE_OPENAI_API_VERSION,
            azure_endpoint=settings.openai_endpoint,
            azure_ad_token_provider=token_provider,
        )
    else:
        openai_client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            organization=settings.OPENAI_ORGANIZATION,
        )

    # ===== Azure Blob Storage =====
    storage_client = BlobServiceClient(
        account_url=settings.storage_endpoint,
        credential=azure_credential,
    )

    global_blob_manager = BlobManager(
        endpoint=settings.storage_endpoint,
        container=settings.AZURE_STORAGE_CONTAINER,
        account=settings.AZURE_STORAGE_ACCOUNT,
        credential=azure_credential,
    )

    # User upload blob manager (if enabled)
    user_blob_manager = None
    if settings.USE_USER_UPLOAD:
        upload_container = settings.AZURE_STORAGE_UPLOAD_CONTAINER or f"{settings.AZURE_STORAGE_CONTAINER}-upload"
        user_blob_manager = AdlsBlobManager(
            endpoint=settings.storage_endpoint,
            container=upload_container,
            account=settings.AZURE_STORAGE_ACCOUNT,
            credential=azure_credential,
        )

    # ===== Azure Cosmos DB (Chat History) =====
    cosmos_client = None
    cosmos_container = None
    cosmos_history_service = None

    if settings.USE_CHAT_HISTORY_COSMOS and settings.cosmos_endpoint:
        logger.info("Initializing Cosmos DB for chat history...")
        cosmos_client = CosmosClient(
            url=settings.cosmos_endpoint,
            credential=azure_credential,
        )
        cosmos_db = cosmos_client.get_database_client(settings.AZURE_COSMOSDB_DATABASE)
        cosmos_container = cosmos_db.get_container_client(settings.AZURE_COSMOSDB_CONVERSATIONS_CONTAINER)
        cosmos_history_service = CosmosHistoryService(
            container=cosmos_container,
            user_id=settings.DEFAULT_USER_ID,
        )

    # ===== Image Embeddings (Multimodal) =====
    image_embeddings_client = None
    if settings.USE_MULTIMODAL and settings.AZURE_VISION_ENDPOINT:
        logger.info("Initializing Azure Vision for multimodal...")
        image_embeddings_client = ImageEmbeddings(
            endpoint=settings.AZURE_VISION_ENDPOINT,
            token_provider=get_bearer_token_provider(
                azure_credential, "https://cognitiveservices.azure.com/.default"
            ),
        )

    # ===== KnowledgeBase Client for Agentic RAG (NEW) =====
    knowledgebase_client = None
    knowledgebase_client_with_web = None
    knowledgebase_client_with_sharepoint = None

    if settings.ENABLE_AGENTIC_RAG:
        if not KNOWLEDGEBASE_AVAILABLE:
            logger.warning(
                "Agentic RAG is enabled but azure.search.documents.knowledgebases is not available. "
                "This is a preview feature. Install with: pip install azure-search-documents[knowledgebase] "
                "Falling back to traditional RAG only."
            )
        else:
            try:
                logger.info("Initializing KnowledgeBase client for Agentic RAG...")

                # Base knowledge base client (search index only)
                knowledgebase_client = KnowledgeBaseRetrievalClient(
                    endpoint=settings.search_endpoint,
                    credential=azure_credential,
                )
                logger.info("✅ Agentic RAG with Search Index enabled")

                # Optional: Web source support
                if settings.AGENTIC_RAG_ENABLE_WEB_SOURCE:
                    # Same client can be used, configuration happens per-request
                    knowledgebase_client_with_web = knowledgebase_client
                    logger.info("✅ Agentic RAG with Web Source enabled")

                # Optional: SharePoint source support
                if settings.AGENTIC_RAG_ENABLE_SHAREPOINT_SOURCE:
                    # Same client, configured per-request
                    knowledgebase_client_with_sharepoint = knowledgebase_client
                    logger.info("✅ Agentic RAG with SharePoint Source enabled")

            except Exception as e:
                logger.error(f"Failed to initialize KnowledgeBase client: {e}")
                logger.warning("Agentic RAG will not be available. Using traditional RAG only.")
                knowledgebase_client = None

    # ===== Prompt Manager =====
    prompt_manager = PromptyManager()

    # ===== RAG Approaches =====
    # Configure based on agentic RAG availability
    kb_model = settings.AZURE_OPENAI_CHATGPT_MODEL if knowledgebase_client else None
    kb_deployment = settings.AZURE_OPENAI_CHATGPT_DEPLOYMENT if knowledgebase_client else None

    chat_approach = ChatReadRetrieveReadApproach(
        search_client=search_client,
        search_index_name=settings.AZURE_SEARCH_INDEX,
        knowledgebase_model=kb_model,
        knowledgebase_deployment=kb_deployment,
        knowledgebase_client=knowledgebase_client,
        knowledgebase_client_with_web=knowledgebase_client_with_web,
        knowledgebase_client_with_sharepoint=knowledgebase_client_with_sharepoint,
        openai_client=openai_client,
        query_language=settings.AZURE_SEARCH_QUERY_LANGUAGE,
        query_speller=settings.AZURE_SEARCH_QUERY_SPELLER,
        embedding_deployment=settings.AZURE_OPENAI_EMB_DEPLOYMENT,
        embedding_model=settings.AZURE_OPENAI_EMB_MODEL_NAME,
        embedding_dimensions=settings.AZURE_OPENAI_EMB_DIMENSIONS or 3072,
        embedding_field=settings.AZURE_SEARCH_FIELD_NAME_EMBEDDING,
        sourcepage_field=settings.AZURE_SEARCH_FIELD_NAME_SOURCEPAGE,
        content_field=settings.AZURE_SEARCH_FIELD_NAME_CONTENT,
        chatgpt_model=settings.AZURE_OPENAI_CHATGPT_MODEL,
        chatgpt_deployment=settings.AZURE_OPENAI_CHATGPT_DEPLOYMENT,
        prompt_manager=prompt_manager,
        reasoning_effort=None,
        multimodal_enabled=settings.USE_MULTIMODAL,
        image_embeddings_client=image_embeddings_client,
        global_blob_manager=global_blob_manager,
        user_blob_manager=user_blob_manager,
        use_web_source=settings.AGENTIC_RAG_ENABLE_WEB_SOURCE,
        use_sharepoint_source=settings.AGENTIC_RAG_ENABLE_SHAREPOINT_SOURCE,
        retrieval_reasoning_effort=settings.AGENTIC_RAG_DEFAULT_REASONING_EFFORT,
    )

    ask_approach = RetrieveThenReadApproach(
        search_client=search_client,
        search_index_name=settings.AZURE_SEARCH_INDEX,
        knowledgebase_model=kb_model,
        knowledgebase_deployment=kb_deployment,
        knowledgebase_client=knowledgebase_client,
        knowledgebase_client_with_web=knowledgebase_client_with_web,
        knowledgebase_client_with_sharepoint=knowledgebase_client_with_sharepoint,
        openai_client=openai_client,
        query_language=settings.AZURE_SEARCH_QUERY_LANGUAGE,
        query_speller=settings.AZURE_SEARCH_QUERY_SPELLER,
        embedding_deployment=settings.AZURE_OPENAI_EMB_DEPLOYMENT,
        embedding_model=settings.AZURE_OPENAI_EMB_MODEL_NAME,
        embedding_dimensions=settings.AZURE_OPENAI_EMB_DIMENSIONS or 3072,
        embedding_field=settings.AZURE_SEARCH_FIELD_NAME_EMBEDDING,
        sourcepage_field=settings.AZURE_SEARCH_FIELD_NAME_SOURCEPAGE,
        content_field=settings.AZURE_SEARCH_FIELD_NAME_CONTENT,
        chatgpt_model=settings.AZURE_OPENAI_CHATGPT_MODEL,
        chatgpt_deployment=settings.AZURE_OPENAI_CHATGPT_DEPLOYMENT,
        prompt_manager=prompt_manager,
        reasoning_effort=None,
        multimodal_enabled=settings.USE_MULTIMODAL,
        image_embeddings_client=image_embeddings_client,
        global_blob_manager=global_blob_manager,
        user_blob_manager=user_blob_manager,
        use_web_source=settings.AGENTIC_RAG_ENABLE_WEB_SOURCE,
        use_sharepoint_source=settings.AGENTIC_RAG_ENABLE_SHAREPOINT_SOURCE,
        retrieval_reasoning_effort=settings.AGENTIC_RAG_DEFAULT_REASONING_EFFORT,
    )

    # Store in app state
    app.state.azure_credential = azure_credential
    app.state.search_client = search_client
    app.state.openai_client = openai_client
    app.state.storage_client = storage_client
    app.state.global_blob_manager = global_blob_manager
    app.state.user_blob_manager = user_blob_manager
    app.state.cosmos_client = cosmos_client
    app.state.cosmos_history_service = cosmos_history_service
    app.state.image_embeddings_client = image_embeddings_client
    app.state.chat_approach = chat_approach
    app.state.ask_approach = ask_approach

    # Store agentic RAG state
    app.state.agentic_rag_enabled = knowledgebase_client is not None
    app.state.knowledgebase_client = knowledgebase_client

    logger.info("Azure clients initialized successfully")
    if knowledgebase_client:
        logger.info("🤖 Agentic RAG mode: ACTIVATED")
    else:
        logger.info("📚 Traditional RAG mode: ACTIVE")

    # Application is ready
    yield

    # ===== Cleanup =====
    logger.info("Shutting down Azure clients...")

    if search_client:
        await search_client.close()
    if openai_client:
        await openai_client.close()
    if storage_client:
        await storage_client.close()
    if cosmos_client:
        await cosmos_client.close()
    if knowledgebase_client:
        await knowledgebase_client.close()
    if azure_credential:
        await azure_credential.close()

    logger.info("Azure clients closed successfully")
