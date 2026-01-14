"""
Application lifespan management for Azure clients initialization and cleanup.
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from azure.core.credentials import AzureKeyCredential
from azure.cosmos.aio import CosmosClient
from azure.identity.aio import AzureDeveloperCliCredential, get_bearer_token_provider, ManagedIdentityCredential
from azure.search.documents.aio import SearchClient
from azure.storage.blob.aio import BlobServiceClient
from fastapi import FastAPI
from openai import AsyncAzureOpenAI, AsyncOpenAI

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
    """
    logger.info("Initializing Azure clients...")

    # ===== Azure Credential =====
    # Use API keys if available (for Vercel), otherwise use managed identity or Azure CLI
    azure_credential = None
    use_api_keys = settings.AZURE_SEARCH_KEY or settings.AZURE_OPENAI_KEY

    if not use_api_keys:
        # Check if running on Azure App Service (WEBSITE_INSTANCE_ID is set)
        if os.getenv("WEBSITE_INSTANCE_ID"):
            # Use ManagedIdentityCredential on Azure App Service
            logger.info("Running on Azure App Service, using ManagedIdentityCredential")
            azure_credential = ManagedIdentityCredential()
        else:
            # Use AzureDeveloperCliCredential for local development
            logger.info("Running locally, using AzureDeveloperCliCredential")
            azure_credential = AzureDeveloperCliCredential(
                tenant_id=os.getenv("AZURE_TENANT_ID") if os.getenv("AZURE_TENANT_ID") else None,
                process_timeout=60
            )

    # ===== Azure AI Search =====
    search_credential = AzureKeyCredential(settings.AZURE_SEARCH_KEY) if settings.AZURE_SEARCH_KEY else azure_credential
    search_client = SearchClient(
        endpoint=settings.search_endpoint,
        index_name=settings.AZURE_SEARCH_INDEX,
        credential=search_credential,
    )

    # ===== Azure OpenAI / OpenAI =====
    if settings.is_azure_openai:
        # Azure OpenAI
        if settings.AZURE_OPENAI_KEY:
            # Use API key for Vercel deployment
            openai_client = AsyncAzureOpenAI(
                api_key=settings.AZURE_OPENAI_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                azure_endpoint=settings.openai_endpoint,
            )
        else:
            # Use Azure AD authentication for local/Azure deployment
            token_provider = get_bearer_token_provider(
                azure_credential, "https://cognitiveservices.azure.com/.default"
            )
            openai_client = AsyncAzureOpenAI(
                api_version=settings.AZURE_OPENAI_API_VERSION,
                azure_endpoint=settings.openai_endpoint,
                azure_ad_token_provider=token_provider,
            )
    else:
        # OpenAI
        openai_client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            organization=settings.OPENAI_ORGANIZATION,
        )

    # ===== Azure Blob Storage =====
    storage_credential = settings.AZURE_STORAGE_KEY if settings.AZURE_STORAGE_KEY else azure_credential
    storage_client = BlobServiceClient(
        account_url=settings.storage_endpoint,
        credential=storage_credential,
    )

    global_blob_manager = BlobManager(
        endpoint=settings.storage_endpoint,
        container=settings.AZURE_STORAGE_CONTAINER,
        account=settings.AZURE_STORAGE_ACCOUNT,
        credential=storage_credential,
    )

    # User upload blob manager (if enabled)
    user_blob_manager = None
    if settings.USE_USER_UPLOAD:
        upload_container = settings.AZURE_STORAGE_UPLOAD_CONTAINER or f"{settings.AZURE_STORAGE_CONTAINER}-upload"
        user_blob_manager = AdlsBlobManager(
            endpoint=settings.storage_endpoint,
            container=upload_container,
            account=settings.AZURE_STORAGE_ACCOUNT,
            credential=storage_credential,
        )

    # ===== Azure Cosmos DB (Chat History) =====
    cosmos_client = None
    cosmos_container = None
    cosmos_history_service = None

    if settings.USE_CHAT_HISTORY_COSMOS and settings.cosmos_endpoint and azure_credential:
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
    if settings.USE_MULTIMODAL and settings.AZURE_VISION_ENDPOINT and azure_credential:
        logger.info("Initializing Azure Vision for multimodal...")
        image_embeddings_client = ImageEmbeddings(
            endpoint=settings.AZURE_VISION_ENDPOINT,
            token_provider=get_bearer_token_provider(
                azure_credential, "https://cognitiveservices.azure.com/.default"
            ),
        )

    # ===== Prompt Manager =====
    prompt_manager = PromptyManager()

    # ===== RAG Approaches =====
    chat_approach = ChatReadRetrieveReadApproach(
        search_client=search_client,
        search_index_name=settings.AZURE_SEARCH_INDEX,
        knowledgebase_model=None,  # Optional agentic retrieval
        knowledgebase_deployment=None,
        knowledgebase_client=None,  # Optional agentic retrieval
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
    )

    ask_approach = RetrieveThenReadApproach(
        search_client=search_client,
        search_index_name=settings.AZURE_SEARCH_INDEX,
        knowledgebase_model=None,
        knowledgebase_deployment=None,
        knowledgebase_client=None,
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

    logger.info("Azure clients initialized successfully")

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
    if azure_credential:
        await azure_credential.close()

    logger.info("Azure clients closed successfully")
