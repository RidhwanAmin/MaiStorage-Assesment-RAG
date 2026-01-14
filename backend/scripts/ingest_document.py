#!/usr/bin/env python3
"""
Simplified document ingestion script for testing.
Processes a single PDF and indexes it into Azure AI Search.

Usage:
    python scripts/ingest_document.py path/to/document.pdf
    python scripts/ingest_document.py path/to/document.pdf --category "financial"
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.identity.aio import AzureDeveloperCliCredential
from dotenv import load_dotenv

from app.prepdocslib.filestrategy import FileStrategy
from app.prepdocslib.listfilestrategy import LocalListFileStrategy
from app.prepdocslib.servicesetup import (
    setup_blob_manager,
    setup_embeddings_service,
    setup_search_info,
    build_file_processors,
    setup_openai_client,
    OpenAIHost,
)
from app.prepdocslib.strategy import DocumentAction, Strategy
from app.prepdocslib.integratedvectorizerstrategy import IntegratedVectorizerStrategy

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)


async def ingest_document(
    file_path: str,
    category: str = None,
    remove: bool = False,
    verbose: bool = True
):
    """
    Ingest a single document into Azure AI Search.

    Args:
        file_path: Path to the document file
        category: Optional category tag for the document
        remove: If True, remove the document instead of adding it
        verbose: Enable verbose logging
    """
    # Load environment variables
    load_dotenv()

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Validate file exists
    if not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        return False

    logger.info(f"{'Removing' if remove else 'Ingesting'} document: {file_path}")

    # Get configuration from environment
    search_service = os.getenv("AZURE_SEARCH_SERVICE")
    search_index = os.getenv("AZURE_SEARCH_INDEX", "gptkbindex")
    storage_account = os.getenv("AZURE_STORAGE_ACCOUNT")
    storage_container = os.getenv("AZURE_STORAGE_CONTAINER", "content")
    openai_service = os.getenv("AZURE_OPENAI_SERVICE")
    openai_host = os.getenv("OPENAI_HOST", "azure")
    embedding_deployment = os.getenv("AZURE_OPENAI_EMB_DEPLOYMENT")
    embedding_model = os.getenv("AZURE_OPENAI_EMB_MODEL_NAME", "text-embedding-3-large")
    doc_intelligence_service = os.getenv("AZURE_DOCUMENTINTELLIGENCE_SERVICE")
    use_vectors = os.getenv("USE_VECTORS", "true").lower() == "true"

    # Validate required configuration
    required_vars = {
        "AZURE_SEARCH_SERVICE": search_service,
        "AZURE_STORAGE_ACCOUNT": storage_account,
    }

    missing_vars = [k for k, v in required_vars.items() if not v]
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please ensure .env file is configured correctly")
        return False

    # Initialize variables at function scope for finally block
    azure_credential = None
    openai_client = None

    try:
        # Initialize Azure credential
        logger.info("Initializing Azure credentials...")
        azure_credential = AzureDeveloperCliCredential()

        # Setup blob storage
        logger.info(f"Setting up blob storage: {storage_account}/{storage_container}")
        blob_manager = setup_blob_manager(
            azure_credential=azure_credential,
            storage_account=storage_account,
            storage_container=storage_container,
            storage_resource_group=os.getenv("AZURE_RESOURCE_GROUP"),
            subscription_id=os.getenv("AZURE_SUBSCRIPTION_ID"),
            image_storage_container=None,
        )

        # Setup search service
        logger.info(f"Setting up search service: {search_service}/{search_index}")
        search_info = setup_search_info(
            azure_credential=azure_credential,
            search_service=search_service,
            index_name=search_index,
        )

        # Setup OpenAI client for embeddings (if using vectors)
        embeddings_service = None

        if use_vectors:
            logger.info(f"Setting up OpenAI client for embeddings...")
            openai_client, _ = setup_openai_client(
                openai_host=OpenAIHost(openai_host),
                azure_credential=azure_credential,
                azure_openai_service=openai_service,
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                openai_organization=os.getenv("OPENAI_ORGANIZATION"),
            )

            # Construct Azure OpenAI endpoint if using Azure
            azure_openai_endpoint = None
            if openai_host == "azure" and openai_service:
                azure_openai_endpoint = f"https://{openai_service}.openai.azure.com"

            embeddings_service = setup_embeddings_service(
                openai_host=OpenAIHost(openai_host),
                open_ai_client=openai_client,
                emb_model_name=embedding_model,
                emb_model_dimensions=int(os.getenv("AZURE_OPENAI_EMB_DIMENSIONS", "1536")),
                azure_openai_deployment=embedding_deployment,
                azure_openai_endpoint=azure_openai_endpoint,
                disable_batch=True,  # Disable batch for single file
            )

        # Setup list file strategy for local file
        logger.info(f"Setting up file strategy for: {file_path}")
        list_file_strategy = LocalListFileStrategy(
            path_pattern=file_path,
            enable_global_documents=True,  # Make document accessible to all users
        )

        # Use integrated vectorizer strategy for Azure AI Search
        strategy = IntegratedVectorizerStrategy(
            list_file_strategy=list_file_strategy,
            blob_manager=blob_manager,
            search_info=search_info,
            embeddings=embeddings_service,
            search_field_name_embedding=os.getenv("AZURE_SEARCH_FIELD_NAME_EMBEDDING", "embedding"),
            subscription_id=os.getenv("AZURE_SUBSCRIPTION_ID", ""),
            document_action=DocumentAction.Remove if remove else DocumentAction.Add,
            use_acls=False,  # Disable ACLs for single-user mode
            category=category,
        )

        # Setup search index
        logger.info("Setting up search index...")
        await strategy.setup()

        # Process the document
        logger.info(f"Processing document...")
        await strategy.run()

        logger.info(f"✅ Document {'removed' if remove else 'ingested'} successfully!")
        logger.info(f"   - Search Index: {search_index}")
        logger.info(f"   - Blob Container: {storage_container}")

        if not remove:
            logger.info(f"\nYou can now query this document via the API:")
            logger.info(f"  POST http://localhost:8000/api/ask")
            logger.info(f'  {{"messages": [{{"role": "user", "content": "Summarize the document"}}]}}')

        return True

    except Exception as e:
        logger.error(f"❌ Error during ingestion: {e}", exc_info=verbose)
        return False

    finally:
        # Cleanup
        if azure_credential:
            await azure_credential.close()
        if openai_client:
            await openai_client.close()


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Ingest a document into Azure AI Search for RAG testing"
    )
    parser.add_argument(
        "file",
        help="Path to the document file (PDF, DOCX, HTML, etc.)"
    )
    parser.add_argument(
        "--category",
        help="Category tag for the document (optional)",
        default=None
    )
    parser.add_argument(
        "--remove",
        action="store_true",
        help="Remove the document instead of adding it"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    # Run async ingestion
    success = asyncio.run(ingest_document(
        file_path=args.file,
        category=args.category,
        remove=args.remove,
        verbose=args.verbose
    ))

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
