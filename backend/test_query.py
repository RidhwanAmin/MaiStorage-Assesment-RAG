#!/usr/bin/env python3
"""
Test script to query the RAG system and display results with citations.
"""

import asyncio
import json
import sys
from dotenv import load_dotenv
import aiohttp

async def test_query(query: str):
    """Send a query to the RAG system and display results."""
    url = "http://localhost:8000/api/chat"

    payload = {
        "messages": [
            {
                "role": "user",
                "content": query
            }
        ],
        "context": {
            "overrides": {
                "retrieval_mode": "hybrid",
                "semantic_ranker": True,
                "top": 3
            }
        }
    }

    print(f"\n{'='*80}")
    print(f"Query: {query}")
    print(f"{'='*80}\n")

    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(url, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    print(f"❌ Error {response.status}: {error_text}")
                    return

                result = await response.json()

                # Display response
                print("📝 Response:")
                print("-" * 80)
                if "message" in result:
                    print(result["message"]["content"])
                print()

                # Display data points (sources/citations)
                if "context" in result and "data_points" in result["context"]:
                    data_points = result["context"]["data_points"]
                    print("\n📚 Sources and Citations:")
                    print("-" * 80)

                    if "text" in data_points and data_points["text"]:
                        print("\n🔤 Text Sources:")
                        for i, source in enumerate(data_points["text"], 1):
                            print(f"\n  [{i}] {source}")

                    if "images" in data_points and data_points["images"]:
                        print("\n🖼️  Image Sources:")
                        for i, image in enumerate(data_points["images"], 1):
                            print(f"\n  [{i}] {image}")

                # Display thoughts (retrieval process)
                if "context" in result and "thoughts" in result["context"]:
                    thoughts = result["context"]["thoughts"]
                    print("\n💭 Retrieval Process:")
                    print("-" * 80)
                    if isinstance(thoughts, str):
                        print(thoughts)
                    elif isinstance(thoughts, list):
                        for thought in thoughts:
                            print(f"  - {thought}")

                print(f"\n{'='*80}\n")

        except aiohttp.ClientError as e:
            print(f"❌ Connection error: {e}")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()


async def main():
    """Run test queries."""
    load_dotenv()

    # Test queries
    queries = [
        "What figures or charts are in the Simple Figure document? Describe what you see in detail.",
        "Describe the pie chart in the document.",
        "What does the figure show about data distribution?",
    ]

    if len(sys.argv) > 1:
        # Use query from command line
        queries = [" ".join(sys.argv[1:])]

    for query in queries:
        await test_query(query)
        await asyncio.sleep(1)  # Brief pause between queries


if __name__ == "__main__":
    asyncio.run(main())
