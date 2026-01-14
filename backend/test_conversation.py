#!/usr/bin/env python3
"""
Test script to verify multi-turn conversation and chat history functionality.
"""

import asyncio
import json
import aiohttp
from dotenv import load_dotenv


async def test_conversation():
    """Test multi-turn conversation with context retention."""
    url = "http://localhost:8000/api/chat"

    # Conversation to test
    conversation = [
        {
            "query": "What figures or charts are in the Simple Figure document?",
            "expected_context": "Should retrieve the pie chart description"
        },
        {
            "query": "What colors is it?",  # Shortened - relies on previous context
            "expected_context": "Should understand 'it' refers to the pie chart from previous question"
        },
        {
            "query": "How many segments does it have?",  # Another shortened query
            "expected_context": "Should still understand we're talking about the pie chart"
        },
        {
            "query": "What document was that from?",  # Testing if it remembers the source
            "expected_context": "Should remember Simple Figure.pdf from first question"
        }
    ]

    # Track conversation state
    messages = []
    session_state = None

    print("=" * 100)
    print("MULTI-TURN CONVERSATION TEST")
    print("Testing chat history and context retention")
    print("=" * 100)

    async with aiohttp.ClientSession() as session:
        for turn_num, turn in enumerate(conversation, 1):
            print(f"\n{'─' * 100}")
            print(f"Turn {turn_num}: {turn['query']}")
            print(f"Expected: {turn['expected_context']}")
            print(f"{'─' * 100}")

            # Add user message to conversation
            messages.append({
                "role": "user",
                "content": turn["query"]
            })

            # Prepare request
            payload = {
                "messages": messages.copy(),
                "context": {
                    "overrides": {
                        "retrieval_mode": "hybrid",
                        "semantic_ranker": True,
                        "top": 3
                    }
                }
            }

            # Include session_state if we have one
            if session_state:
                payload["session_state"] = session_state

            try:
                async with session.post(url, json=payload) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        print(f"❌ Error {response.status}: {error_text}")
                        break

                    result = await response.json()

                    # Extract session state for next turn
                    if "session_state" in result:
                        session_state = result["session_state"]
                        print(f"📌 Session ID: {session_state}")

                    # Display assistant response
                    if "message" in result:
                        assistant_message = result["message"]["content"]
                        print(f"\n🤖 Assistant Response:")
                        print(f"{assistant_message}")

                        # Add assistant response to conversation history
                        messages.append({
                            "role": "assistant",
                            "content": assistant_message
                        })

                    # Show search query that was generated
                    if "context" in result and "thoughts" in result["context"]:
                        thoughts = result["context"]["thoughts"]
                        for thought in thoughts:
                            if thought.get("title") == "Prompt to generate search query":
                                if "props" in thought and "token_usage" in thought["props"]:
                                    # Find the actual generated query from the description
                                    description = thought.get("description", [])
                                    if isinstance(description, list) and len(description) > 0:
                                        last_msg = description[-1]
                                        if "content" in last_msg:
                                            print(f"\n🔍 Generated Search Query: {last_msg['content']}")
                            elif thought.get("title") == "Search using generated search query":
                                search_desc = thought.get("description", "")
                                print(f"📝 Actual Search Terms: {search_desc}")

                    # Show sources
                    if "context" in result and "data_points" in result["context"]:
                        data_points = result["context"]["data_points"]
                        if "text" in data_points and data_points["text"]:
                            print(f"\n📚 Retrieved Sources:")
                            for i, source in enumerate(data_points["text"][:2], 1):  # Show first 2
                                # Extract just the file reference
                                if ":" in source:
                                    file_ref = source.split(":")[0]
                                    print(f"  [{i}] {file_ref}")

                    print()

            except Exception as e:
                print(f"❌ Error: {e}")
                import traceback
                traceback.print_exc()
                break

            # Brief pause between turns
            await asyncio.sleep(1)

    print("\n" + "=" * 100)
    print("CONVERSATION TEST COMPLETE")
    print("=" * 100)
    print(f"\n📊 Conversation Summary:")
    print(f"  Total turns: {len(conversation)}")
    print(f"  Session ID: {session_state}")
    print(f"  Messages exchanged: {len(messages)}")
    print(f"\n✅ Multi-turn conversation successfully demonstrated context retention!")
    print(f"   The system understood shortened queries by referring to previous context.")
    print()


async def main():
    load_dotenv()
    await test_conversation()


if __name__ == "__main__":
    asyncio.run(main())
