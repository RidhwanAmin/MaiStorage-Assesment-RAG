"""
Test script to verify citation format with chunk IDs.
"""

import asyncio
import sys
import json
from azure.search.documents.aio import SearchClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv
import os

load_dotenv()

async def test_citations():
    """Test citation format by querying the search index directly."""

    # Get credentials from environment
    search_service = os.getenv("AZURE_SEARCH_SERVICE")
    search_key = os.getenv("AZURE_SEARCH_KEY")
    index_name = os.getenv("AZURE_SEARCH_INDEX")

    if not search_service:
        print("❌ AZURE_SEARCH_SERVICE not found")
        return

    search_endpoint = f"https://{search_service}.search.windows.net"

    if not all([search_endpoint, search_key, index_name]):
        print("❌ Missing required environment variables")
        return

    # Create search client
    credential = AzureKeyCredential(search_key)
    search_client = SearchClient(
        endpoint=search_endpoint,
        index_name=index_name,
        credential=credential
    )

    try:
        # Query for vision benefits
        query = "vision benefits"

        print(f"🔍 Searching for: '{query}'")
        print("=" * 80)

        results = await search_client.search(
            search_text=query,
            top=3,
            select=["id", "sourcepage", "content", "category"]
        )

        print("\n📄 SEARCH RESULTS WITH CITATIONS:\n")

        async for idx, result in enumerate(results, 1):
            chunk_id = result.get("id", "")
            sourcepage = result.get("sourcepage", "")
            content = result.get("content", "")

            # Simulate the citation format
            if chunk_id:
                short_chunk = chunk_id[-8:] if len(chunk_id) > 8 else chunk_id
                citation = f"{sourcepage}#{short_chunk}"
            else:
                citation = sourcepage

            print(f"{idx}. CITATION: {citation}")
            print(f"   Full Chunk ID: {chunk_id}")
            print(f"   Source Page: {sourcepage}")
            print(f"   Content Preview: {content[:150]}...")
            print()

        await search_client.close()

        print("✅ Citation test completed!")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        await search_client.close()

if __name__ == "__main__":
    asyncio.run(test_citations())
