#!/usr/bin/env python3
"""
Simple document ingestion script using direct upload approach.
This bypasses the complex indexer setup and directly uploads chunks to Azure AI Search.
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.identity.aio import AzureDeveloperCliCredential
from azure.search.documents.aio import SearchClient
from dotenv import load_dotenv
import pymupdf  # PyMuPDF for PDF parsing

from app.prepdocslib.embeddings import OpenAIEmbeddings
from app.prepdocslib.servicesetup import (
    setup_openai_client,
    setup_embeddings_service,
    OpenAIHost,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 100) -> list[str]:
    """Simple text chunking with overlap."""
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap

    return chunks


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from PDF using PyMuPDF."""
    doc = pymupdf.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text


async def ingest_document(
    file_path: str,
    category: str = None,
    verbose: bool = False
):
    """
    Ingest a document using direct upload to Azure AI Search.
    """
    load_dotenv()

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Validate file exists
    if not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        return False

    # Get configuration
    search_service = os.getenv("AZURE_SEARCH_SERVICE")
    search_index = os.getenv("AZURE_SEARCH_INDEX", "gptkbindex")
    openai_service = os.getenv("AZURE_OPENAI_SERVICE")
    openai_host = os.getenv("OPENAI_HOST", "azure")
    embedding_deployment = os.getenv("AZURE_OPENAI_EMB_DEPLOYMENT")
    embedding_model = os.getenv("AZURE_OPENAI_EMB_MODEL_NAME", "text-embedding-3-large")
    embedding_dimensions = int(os.getenv("AZURE_OPENAI_EMB_DIMENSIONS", "1536"))

    if not search_service:
        logger.error("AZURE_SEARCH_SERVICE not configured")
        return False

    azure_credential = None
    openai_client = None
    search_client = None

    try:
        logger.info(f"Ingesting document: {file_path}")

        # Initialize credentials
        azure_credential = AzureDeveloperCliCredential()

        # Setup OpenAI client
        logger.info("Setting up OpenAI client...")
        openai_client, _ = setup_openai_client(
            openai_host=OpenAIHost(openai_host),
            azure_credential=azure_credential,
            azure_openai_service=openai_service,
        )

        # Setup embeddings service
        azure_openai_endpoint = f"https://{openai_service}.openai.azure.com" if openai_host == "azure" else None
        embeddings_service = setup_embeddings_service(
            openai_host=OpenAIHost(openai_host),
            open_ai_client=openai_client,
            emb_model_name=embedding_model,
            emb_model_dimensions=embedding_dimensions,
            azure_openai_deployment=embedding_deployment,
            azure_openai_endpoint=azure_openai_endpoint,
            disable_batch=True,
        )

        # Extract text from PDF
        logger.info("Extracting text from PDF...")
        text = extract_text_from_pdf(file_path)
        logger.info(f"Extracted {len(text)} characters")

        # Chunk the text
        logger.info("Chunking text...")
        chunks = chunk_text(text, chunk_size=1000, overlap=100)
        logger.info(f"Created {len(chunks)} chunks")

        # Generate embeddings
        logger.info("Generating embeddings...")
        embeddings = await embeddings_service.create_embeddings(chunks)
        logger.info(f"Generated {len(embeddings)} embeddings")

        # Create documents for search index
        filename = os.path.basename(file_path)
        # Create a safe document ID by replacing spaces and special characters with underscores
        safe_filename = filename.replace(" ", "_").replace(".", "_")
        documents = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            doc = {
                "id": f"{safe_filename}-chunk-{i}",
                "content": chunk,
                "category": category or "general",
                "sourcepage": f"{filename}#page={i // 3 + 1}",  # Rough estimate
                "sourcefile": filename,
                "embedding": embedding,
            }
            documents.append(doc)

        # Upload to Azure AI Search
        logger.info(f"Uploading {len(documents)} documents to Azure AI Search...")
        search_endpoint = f"https://{search_service}.search.windows.net"
        search_client = SearchClient(
            endpoint=search_endpoint,
            index_name=search_index,
            credential=azure_credential,
        )

        result = await search_client.upload_documents(documents)
        logger.info(f"✅ Successfully uploaded {len(result)} documents!")

        logger.info(f"\nDocument indexed successfully!")
        logger.info(f"   - Search Index: {search_index}")
        logger.info(f"   - Chunks: {len(documents)}")
        logger.info(f"\nYou can now query via the FastAPI backend:")
        logger.info(f'  curl -X POST http://localhost:8000/api/ask \\')
        logger.info(f'       -H "Content-Type: application/json" \\')
        logger.info(f'       -d \'{{"messages": [{{"role": "user", "content": "Summarize the document"}}]}}\'')

        return True

    except Exception as e:
        logger.error(f"❌ Error during ingestion: {e}", exc_info=verbose)
        return False

    finally:
        if azure_credential:
            await azure_credential.close()
        if openai_client:
            await openai_client.close()
        if search_client:
            await search_client.close()


def main():
    parser = argparse.ArgumentParser(
        description="Simple document ingestion script for Azure AI Search"
    )
    parser.add_argument(
        "file",
        help="Path to the PDF file"
    )
    parser.add_argument(
        "--category",
        help="Category tag for the document",
        default=None
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    success = asyncio.run(ingest_document(
        file_path=args.file,
        category=args.category,
        verbose=args.verbose
    ))

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
