#!/usr/bin/env python3
"""
Enhanced document ingestion script with multimodal support.
Supports both GPT-4 Vision (priority 1) and Azure Content Understanding (priority 2)
for describing images/charts in documents.
"""

import argparse
import asyncio
import io
import logging
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.identity.aio import AzureDeveloperCliCredential
from azure.search.documents.aio import SearchClient
from dotenv import load_dotenv

from app.prepdocslib.blobmanager import BlobManager
from app.prepdocslib.embeddings import OpenAIEmbeddings, ImageEmbeddings
from app.prepdocslib.figureprocessor import (
    FigureProcessor,
    MediaDescriptionStrategy,
    build_figure_markup,
    process_page_image,
)
from app.prepdocslib.page import Chunk
from app.prepdocslib.pdfparser import DocumentAnalysisParser
from app.prepdocslib.servicesetup import (
    setup_openai_client,
    setup_embeddings_service,
    setup_blob_manager,
    setup_figure_processor,
    setup_image_embeddings_service,
    OpenAIHost,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def ingest_document_multimodal(
    file_path: str,
    category: str = None,
    verbose: bool = False,
    use_multimodal: bool = False,
    use_content_understanding: bool = False,
):
    """
    Ingest a document with multimodal support (images, charts, graphs).

    Priority for image description:
      1. use_multimodal=True -> GPT-4 Vision (MediaDescriptionStrategy.OPENAI)
      2. use_content_understanding=True -> Azure Content Understanding
      3. Neither -> No image descriptions (text-only ingestion)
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
    chatgpt_model = os.getenv("AZURE_OPENAI_CHATGPT_MODEL", "gpt-4o-mini")
    chatgpt_deployment = os.getenv("AZURE_OPENAI_CHATGPT_DEPLOYMENT")
    document_intelligence_service = os.getenv("AZURE_DOCUMENTINTELLIGENCE_SERVICE")
    content_understanding_endpoint = os.getenv("AZURE_CONTENTUNDERSTANDING_ENDPOINT")
    vision_endpoint = os.getenv("AZURE_VISION_ENDPOINT")
    storage_account = os.getenv("AZURE_STORAGE_ACCOUNT")
    storage_container = os.getenv("AZURE_STORAGE_CONTAINER", "content")
    image_storage_container = os.getenv("AZURE_IMAGESTORAGE_CONTAINER", "images")
    subscription_id = os.getenv("AZURE_SUBSCRIPTION_ID")
    resource_group = os.getenv("AZURE_RESOURCE_GROUP")

    if not search_service:
        logger.error("AZURE_SEARCH_SERVICE not configured")
        return False

    if not document_intelligence_service:
        logger.error("AZURE_DOCUMENTINTELLIGENCE_SERVICE not configured (required for multimodal)")
        return False

    azure_credential = None
    openai_client = None
    search_client = None
    blob_manager = None
    pdf_parser = None

    try:
        logger.info(f"Ingesting document with multimodal support: {file_path}")
        if use_multimodal:
            logger.info("  - Image description: GPT-4 Vision (Priority 1)")
        elif use_content_understanding:
            logger.info("  - Image description: Azure Content Understanding (Priority 2)")
        else:
            logger.info("  - Image description: Disabled (text-only)")

        # Initialize credentials
        azure_credential = AzureDeveloperCliCredential()

        # Setup OpenAI client
        logger.info("Setting up OpenAI client...")
        openai_client, _ = setup_openai_client(
            openai_host=OpenAIHost(openai_host),
            azure_credential=azure_credential,
            azure_openai_service=openai_service,
        )

        # Setup embeddings service for text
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

        # Setup blob manager for image storage
        logger.info("Setting up blob manager...")
        blob_manager = setup_blob_manager(
            azure_credential=azure_credential,
            storage_account=storage_account,
            storage_container=storage_container,
            storage_resource_group=resource_group,
            subscription_id=subscription_id,
            image_storage_container=image_storage_container,
        )

        # Setup figure processor with priority logic
        logger.info("Setting up figure processor...")
        figure_processor = setup_figure_processor(
            credential=azure_credential,
            use_multimodal=use_multimodal,
            use_content_understanding=use_content_understanding,
            content_understanding_endpoint=content_understanding_endpoint,
            openai_client=openai_client,
            openai_model=chatgpt_model,
            openai_deployment=chatgpt_deployment,
        )

        # Setup image embeddings service (optional)
        image_embeddings_service = None
        if use_multimodal and vision_endpoint:
            logger.info("Setting up image embeddings service...")
            image_embeddings_service = setup_image_embeddings_service(
                azure_credential=azure_credential,
                vision_endpoint=vision_endpoint,
                use_multimodal=use_multimodal,
            )

        # Setup Document Intelligence parser with figure extraction
        logger.info("Setting up Document Intelligence parser...")
        doc_intel_endpoint = f"https://{document_intelligence_service}.cognitiveservices.azure.com/"
        pdf_parser = DocumentAnalysisParser(
            endpoint=doc_intel_endpoint,
            credential=azure_credential,
            model_id="prebuilt-layout",
            process_figures=use_multimodal or use_content_understanding,  # Enable figure extraction
        )

        # Parse the PDF with figure extraction
        logger.info("Parsing PDF and extracting figures...")
        pages = []
        # Read file into BytesIO to avoid file handle issues
        with open(file_path, 'rb') as f:
            file_content = f.read()

        # Create a BytesIO object with a name attribute
        file_io = io.BytesIO(file_content)
        file_io.name = os.path.basename(file_path)

        async for page in pdf_parser.parse(file_io):
            pages.append(page)

        logger.info(f"Extracted {len(pages)} pages")
        total_images = sum(len(page.images) for page in pages)
        logger.info(f"Found {total_images} images/figures")

        # Process all images (generate descriptions, upload to blob, generate embeddings)
        if total_images > 0 and figure_processor:
            logger.info("Processing images (generating descriptions, uploading to blob storage)...")
            filename = os.path.basename(file_path)
            for page in pages:
                for image in page.images:
                    await process_page_image(
                        image=image,
                        document_filename=filename,
                        blob_manager=blob_manager,
                        image_embeddings_client=image_embeddings_service,
                        figure_processor=figure_processor,
                    )
            logger.info(f"Processed {total_images} images")

        # Create chunks from pages (one chunk per page for simplicity)
        logger.info("Creating chunks from pages...")
        chunks = []
        for page in pages:
            # Create a Chunk object for each page
            chunk = Chunk(
                page_num=page.page_num,
                text=page.text,
                images=page.images,
            )
            chunks.append(chunk)
        logger.info(f"Created {len(chunks)} chunks")

        # Generate embeddings for text chunks
        logger.info("Generating text embeddings...")
        chunk_texts = [chunk.text for chunk in chunks]
        embeddings = await embeddings_service.create_embeddings(chunk_texts)
        logger.info(f"Generated {len(embeddings)} embeddings")

        # Create documents for search index
        filename = os.path.basename(file_path)
        safe_filename = filename.replace(" ", "_").replace(".", "_")
        documents = []

        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            # Build content with image descriptions embedded
            content_parts = [chunk.text]

            # Add image descriptions using build_figure_markup
            for image in chunk.images:
                if image.description:
                    figure_markup = build_figure_markup(image, image.description)
                    content_parts.append(figure_markup)

            content = "\n\n".join(content_parts)

            doc = {
                "id": f"{safe_filename}-chunk-{i}",
                "content": content,
                "category": category or "general",
                "sourcepage": f"{filename}#page={chunk.page_num + 1}",
                "sourcefile": filename,
                "embedding": embedding,
            }

            # Add image embeddings if available
            if chunk.images and chunk.images[0].embedding:
                doc["imageEmbedding"] = chunk.images[0].embedding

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
        logger.info(f"   - Images processed: {total_images}")
        if use_multimodal:
            logger.info(f"   - Image description method: GPT-4 Vision")
        elif use_content_understanding:
            logger.info(f"   - Image description method: Azure Content Understanding")
        logger.info(f"\nDocument indexed successfully!")
        logger.info(f"You can now query via the FastAPI backend")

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
        if blob_manager:
            await blob_manager.close_clients()


def main():
    parser = argparse.ArgumentParser(
        description="Enhanced document ingestion script with multimodal support (images, charts, graphs)"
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
        "--use-multimodal",
        action="store_true",
        help="Enable GPT-4 Vision for image descriptions (Priority 1)"
    )
    parser.add_argument(
        "--use-content-understanding",
        action="store_true",
        help="Enable Azure Content Understanding for image descriptions (Priority 2)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    # If neither flag is set, check environment variables
    use_multimodal = args.use_multimodal or os.getenv("USE_MULTIMODAL", "").lower() == "true"
    use_content_understanding = args.use_content_understanding or os.getenv("USE_MEDIA_DESCRIBER_AZURE_CU", "").lower() == "true"

    success = asyncio.run(ingest_document_multimodal(
        file_path=args.file,
        category=args.category,
        verbose=args.verbose,
        use_multimodal=use_multimodal,
        use_content_understanding=use_content_understanding,
    ))

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
