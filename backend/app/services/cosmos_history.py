"""
Cosmos DB chat history service for single-user application.
Simplified version without authentication (uses fixed user ID).
"""

import time
from typing import Optional
from azure.cosmos.aio import ContainerProxy


class CosmosHistoryService:
    """Service for managing chat history in Cosmos DB."""

    HISTORY_VERSION = "1"

    def __init__(self, container: Optional[ContainerProxy], user_id: str = "default_user"):
        """
        Initialize the Cosmos history service.

        Args:
            container: Cosmos DB container proxy
            user_id: Fixed user ID for single-user application
        """
        self.container = container
        self.user_id = user_id
        self.enabled = container is not None

    async def save_session(self, session_id: str, message_pairs: list[list[str]]) -> None:
        """
        Save a chat session with message pairs.

        Args:
            session_id: Unique session identifier
            message_pairs: List of [question, answer] pairs

        Raises:
            ValueError: If chat history is not enabled
        """
        if not self.enabled or not self.container:
            raise ValueError("Chat history not enabled")

        if not message_pairs:
            raise ValueError("Message pairs cannot be empty")

        # Create title from first question
        first_question = message_pairs[0][0]
        title = first_question[:50] + "..." if len(first_question) > 50 else first_question
        timestamp = int(time.time() * 1000)

        # Session item
        session_item = {
            "id": session_id,
            "version": self.HISTORY_VERSION,
            "session_id": session_id,
            "user_id": self.user_id,
            "type": "session",
            "title": title,
            "timestamp": timestamp,
        }

        # Message pair items
        message_pair_items = []
        for ind, message_pair in enumerate(message_pairs):
            message_pair_items.append({
                "id": f"{session_id}-{ind}",
                "version": self.HISTORY_VERSION,
                "session_id": session_id,
                "user_id": self.user_id,
                "type": "message_pair",
                "question": message_pair[0],
                "response": message_pair[1],
            })

        # Batch upsert
        batch_operations = [("upsert", (session_item,))] + [
            ("upsert", (item,)) for item in message_pair_items
        ]

        await self.container.execute_item_batch(
            batch_operations=batch_operations,
            partition_key=[self.user_id, session_id]
        )

    async def get_sessions(
        self,
        count: int = 10,
        continuation_token: Optional[str] = None
    ) -> tuple[list[dict], Optional[str]]:
        """
        Get list of chat sessions.

        Args:
            count: Number of sessions to retrieve
            continuation_token: Token for pagination

        Returns:
            Tuple of (sessions list, next continuation token)

        Raises:
            ValueError: If chat history is not enabled
        """
        if not self.enabled or not self.container:
            raise ValueError("Chat history not enabled")

        query = """
            SELECT c.id, c.user_id, c.title, c.timestamp
            FROM c
            WHERE c.user_id = @user_id AND c.type = @type
            ORDER BY c.timestamp DESC
        """

        res = self.container.query_items(
            query=query,
            parameters=[
                {"name": "@user_id", "value": self.user_id},
                {"name": "@type", "value": "session"}
            ],
            partition_key=[self.user_id],
            max_item_count=count,
        )

        pager = res.by_page(continuation_token)

        sessions = []
        try:
            page = await pager.__anext__()
            next_token = pager.continuation_token

            async for item in page:
                sessions.append({
                    "id": item.get("id"),
                    "title": item.get("title", "untitled"),
                    "timestamp": item.get("timestamp"),
                })
        except StopAsyncIteration:
            next_token = None

        return sessions, next_token

    async def get_session(self, session_id: str) -> dict:
        """
        Get a specific chat session with all message pairs.

        Args:
            session_id: Session identifier

        Returns:
            Dictionary with id and answers (message pairs)

        Raises:
            ValueError: If chat history is not enabled
        """
        if not self.enabled or not self.container:
            raise ValueError("Chat history not enabled")

        query = """
            SELECT * FROM c
            WHERE c.session_id = @session_id AND c.type = @type
        """

        res = self.container.query_items(
            query=query,
            parameters=[
                {"name": "@session_id", "value": session_id},
                {"name": "@type", "value": "message_pair"}
            ],
            partition_key=[self.user_id, session_id],
        )

        message_pairs = []
        async for page in res.by_page():
            async for item in page:
                message_pairs.append([item["question"], item["response"]])

        return {
            "id": session_id,
            "answers": message_pairs,
        }

    async def delete_session(self, session_id: str) -> None:
        """
        Delete a chat session and all its message pairs.

        Args:
            session_id: Session identifier

        Raises:
            ValueError: If chat history is not enabled
        """
        if not self.enabled or not self.container:
            raise ValueError("Chat history not enabled")

        # Query all items for this session
        query = "SELECT c.id FROM c WHERE c.session_id = @session_id"

        res = self.container.query_items(
            query=query,
            parameters=[{"name": "@session_id", "value": session_id}],
            partition_key=[self.user_id, session_id],
        )

        # Collect IDs to delete
        ids_to_delete = []
        async for page in res.by_page():
            async for item in page:
                ids_to_delete.append(item["id"])

        # Batch delete
        if ids_to_delete:
            batch_operations = [("delete", (item_id,)) for item_id in ids_to_delete]
            await self.container.execute_item_batch(
                batch_operations=batch_operations,
                partition_key=[self.user_id, session_id]
            )
