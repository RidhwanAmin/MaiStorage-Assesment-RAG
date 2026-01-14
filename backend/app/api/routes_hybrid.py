"""
API routes for chat, Q&A, and history management.
ENHANCED WITH HYBRID RAG MODE SUPPORT
"""

import json
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from pydantic import BaseModel
import os

from app.core.config import settings
from app.core.hybrid_rag import hybrid_rag_decision_maker
from app.models.requests import ChatAppRequest, ChatHistorySaveRequest
from app.models.responses import (
    ConfigResponse,
    ChatAppResponse,
    ResponseMessage,
    ResponseContext,
    DataPointsResponse,
    HistoryListResponse,
    HistoryResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()


# ===== Helper Functions =====

def create_session_id_if_needed() -> Optional[str]:
    """Create a new session ID if chat history is enabled."""
    if settings.USE_CHAT_HISTORY_COSMOS or settings.USE_CHAT_HISTORY_BROWSER:
        return str(uuid.uuid4())
    return None


def serialize_dataclass_to_dict(obj):
    """Convert dataclass to dict, handling nested dataclasses."""
    from dataclasses import is_dataclass, asdict

    if is_dataclass(obj) and not isinstance(obj, type):
        result = asdict(obj)
        # Remove None values from DataPoints to keep API stable
        if type(obj).__name__ == 'DataPoints':
            result = {k: v for k, v in result.items() if v is not None}
        # Remove empty citation_activity_details
        if 'citation_activity_details' in result and not result['citation_activity_details']:
            result.pop('citation_activity_details')
        return result
    return obj


class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder for dataclasses."""
    def default(self, obj):
        from dataclasses import is_dataclass
        if is_dataclass(obj) and not isinstance(obj, type):
            return serialize_dataclass_to_dict(obj)
        return super().default(obj)


async def format_as_ndjson(generator):
    """Format async generator output as newline-delimited JSON."""
    try:
        async for event in generator:
            yield json.dumps(event, ensure_ascii=False, cls=CustomJSONEncoder) + "\n"
    except Exception as error:
        logger.exception("Exception while generating response stream")
        yield json.dumps({"error": str(error)}) + "\n"


# ===== Configuration Endpoint =====

@router.get("/config", response_model=ConfigResponse)
async def get_config():
    """
    Get application configuration and feature flags.
    """
    return ConfigResponse(
        showMultimodalOptions=settings.USE_MULTIMODAL,
        showSemanticRankerOption=True,
        showQueryRewritingOption=True,
        showReasoningEffortOption=False,
        streamingEnabled=True,
        defaultReasoningEffort=None,
        defaultRetrievalReasoningEffort=None,
        showVectorOption=settings.USE_VECTORS,
        showUserUpload=settings.USE_USER_UPLOAD,
        showLanguagePicker=True,
        showSpeechInput=False,
        showSpeechOutputBrowser=True,
        showSpeechOutputAzure=False,
        showChatHistoryBrowser=settings.USE_CHAT_HISTORY_BROWSER,
        showChatHistoryCosmos=settings.USE_CHAT_HISTORY_COSMOS,
        showAgenticRetrievalOption=settings.ENABLE_AGENTIC_RAG,  # NEW: Show agentic option if enabled
        ragSearchTextEmbeddings=settings.RAG_SEARCH_TEXT_EMBEDDINGS,
        ragSearchImageEmbeddings=settings.RAG_SEARCH_IMAGE_EMBEDDINGS,
        ragSendTextSources=settings.RAG_SEND_TEXT_SOURCES,
        ragSendImageSources=settings.RAG_SEND_IMAGE_SOURCES,
        webSourceEnabled=False,
        sharepointSourceEnabled=False,
    )


# ===== Q&A Endpoint (Single-turn) =====

@router.post("/ask")
async def ask(request: Request, body: ChatAppRequest):
    """
    Single-turn question answering endpoint.
    WITH HYBRID RAG SUPPORT
    """
    try:
        approach = request.app.state.ask_approach

        # Create session ID if needed
        session_state = body.session_state
        if session_state is None:
            session_state = create_session_id_if_needed()

        # Extract query for complexity analysis
        user_query = body.messages[-1].content if hasattr(body.messages[-1], 'content') else body.messages[-1]["content"]

        # Get overrides from context dict
        current_overrides = body.context.get("overrides", {}) if body.context else {}

        # Make hybrid RAG decision
        decision = hybrid_rag_decision_maker.decide(
            query=user_query,
            conversation_history=body.messages[:-1] if len(body.messages) > 1 else None,
            overrides=current_overrides,
        )

        # Merge decision into overrides
        merged_overrides = current_overrides.copy()
        merged_overrides.update(hybrid_rag_decision_maker.get_overrides_for_decision(decision))

        # Log decision
        mode = "Agentic RAG" if decision.use_agentic else "Traditional RAG"
        logger.info(f"🎯 /ask endpoint using: {mode}")
        if decision.complexity_analysis:
            logger.info(f"   Complexity: {decision.complexity_analysis.score}/100")

        # Update context with merged overrides
        updated_context = body.context.copy() if body.context else {}
        updated_context["overrides"] = merged_overrides

        # Run the approach with merged overrides
        result = await approach.run(
            messages=body.messages,
            session_state=session_state,
            context=updated_context,
        )

        # Add metadata about RAG mode used
        result["session_state"] = session_state
        result["rag_mode"] = mode
        result["decision_reasoning"] = decision.decision_reasoning

        return JSONResponse(content=result)

    except Exception as error:
        logger.exception(f"Exception in /ask: {error}")
        raise HTTPException(status_code=500, detail=str(error))


# ===== Chat Endpoint (Multi-turn, non-streaming) =====

@router.post("/chat")
async def chat(request: Request, body: ChatAppRequest):
    """
    Multi-turn chat endpoint (non-streaming).
    WITH HYBRID RAG SUPPORT
    """
    try:
        approach = request.app.state.chat_approach

        # Create session ID if needed
        session_state = body.session_state
        if session_state is None:
            session_state = create_session_id_if_needed()

        # Extract query for complexity analysis
        user_query = body.messages[-1].content if hasattr(body.messages[-1], 'content') else body.messages[-1]["content"]

        # Get overrides from context dict
        current_overrides = body.context.get("overrides", {}) if body.context else {}

        # Make hybrid RAG decision
        decision = hybrid_rag_decision_maker.decide(
            query=user_query,
            conversation_history=body.messages[:-1] if len(body.messages) > 1 else None,
            overrides=current_overrides,
        )

        # Merge decision into overrides
        merged_overrides = current_overrides.copy()
        merged_overrides.update(hybrid_rag_decision_maker.get_overrides_for_decision(decision))

        # Log decision
        mode = "Agentic RAG" if decision.use_agentic else "Traditional RAG"
        logger.info(f"🎯 /chat endpoint using: {mode}")
        if decision.complexity_analysis:
            logger.info(f"   Complexity: {decision.complexity_analysis.score}/100")
            logger.info(f"   Patterns: {', '.join(decision.complexity_analysis.detected_patterns[:3]) if decision.complexity_analysis.detected_patterns else 'None'}")

        # Run the approach with merged overrides
        result = await approach.run(
            messages=body.messages,
            session_state=session_state,
            context=body.context if body.context else {},
        )

        # Add metadata about RAG mode used
        result["session_state"] = session_state
        result["rag_mode"] = mode
        result["decision_reasoning"] = decision.decision_reasoning
        if decision.complexity_analysis:
            result["complexity_score"] = decision.complexity_analysis.score

        # Serialize using custom encoder for dataclasses
        serialized_result = json.loads(json.dumps(result, cls=CustomJSONEncoder))
        return JSONResponse(content=serialized_result)

    except Exception as error:
        logger.exception(f"Exception in /chat: {error}")
        raise HTTPException(status_code=500, detail=str(error))


# ===== Chat Streaming Endpoint =====

@router.post("/chat/stream")
async def chat_stream(request: Request, body: ChatAppRequest):
    """
    Multi-turn chat endpoint with streaming responses.
    WITH HYBRID RAG SUPPORT
    """
    try:
        approach = request.app.state.chat_approach

        # Create session ID if needed
        session_state = body.session_state
        if session_state is None:
            session_state = create_session_id_if_needed()

        # Extract query for complexity analysis
        user_query = body.messages[-1].content if hasattr(body.messages[-1], 'content') else body.messages[-1]["content"]

        # Get overrides from context dict
        current_overrides = body.context.get("overrides", {}) if body.context else {}

        # Make hybrid RAG decision
        decision = hybrid_rag_decision_maker.decide(
            query=user_query,
            conversation_history=body.messages[:-1] if len(body.messages) > 1 else None,
            overrides=current_overrides,
        )

        # Merge decision into overrides
        merged_overrides = current_overrides.copy()
        merged_overrides.update(hybrid_rag_decision_maker.get_overrides_for_decision(decision))

        # Log decision
        mode = "Agentic RAG" if decision.use_agentic else "Traditional RAG"
        logger.info(f"🎯 /chat/stream endpoint using: {mode}")

        # Get the streaming generator
        result_generator = await approach.run_stream(
            messages=body.messages,
            session_state=session_state,
            context=body.context if body.context else {},
        )

        # Return as NDJSON stream
        return StreamingResponse(
            format_as_ndjson(result_generator),
            media_type="application/x-ndjson",
        )

    except Exception as error:
        logger.exception(f"Exception in /chat/stream: {error}")
        raise HTTPException(status_code=500, detail=str(error))


# ===== Chat History Endpoints =====
# (Unchanged from original routes.py - keeping for completeness)

@router.post("/chat_history", status_code=201)
async def save_chat_history(request: Request, body: ChatHistorySaveRequest):
    """Save chat history session to Cosmos DB."""
    history_service = request.app.state.cosmos_history_service

    if not history_service or not history_service.enabled:
        raise HTTPException(status_code=400, detail="Chat history not enabled")

    try:
        await history_service.save_session(
            session_id=body.id,
            message_pairs=body.answers,
        )
        return JSONResponse(content={}, status_code=201)

    except Exception as error:
        logger.exception(f"Exception in POST /chat_history: {error}")
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/chat_history/sessions", response_model=HistoryListResponse)
async def get_chat_history_sessions(
    request: Request,
    count: int = 10,
    continuation_token: Optional[str] = None
):
    """Get list of chat history sessions."""
    history_service = request.app.state.cosmos_history_service

    if not history_service or not history_service.enabled:
        raise HTTPException(status_code=400, detail="Chat history not enabled")

    try:
        sessions, next_token = await history_service.get_sessions(
            count=count,
            continuation_token=continuation_token,
        )

        return HistoryListResponse(
            sessions=sessions,
            continuation_token=next_token,
        )

    except Exception as error:
        logger.exception(f"Exception in GET /chat_history/sessions: {error}")
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/chat_history/sessions/{session_id}", response_model=HistoryResponse)
async def get_chat_history_session(request: Request, session_id: str):
    """Get a specific chat history session."""
    history_service = request.app.state.cosmos_history_service

    if not history_service or not history_service.enabled:
        raise HTTPException(status_code=400, detail="Chat history not enabled")

    try:
        session_data = await history_service.get_session(session_id)

        return HistoryResponse(
            id=session_data["id"],
            answers=session_data["answers"],
        )

    except Exception as error:
        logger.exception(f"Exception in GET /chat_history/sessions/{session_id}: {error}")
        raise HTTPException(status_code=500, detail=str(error))


@router.delete("/chat_history/sessions/{session_id}", status_code=204)
async def delete_chat_history_session(request: Request, session_id: str):
    """Delete a chat history session."""
    history_service = request.app.state.cosmos_history_service

    if not history_service or not history_service.enabled:
        raise HTTPException(status_code=400, detail="Chat history not enabled")

    try:
        await history_service.delete_session(session_id)
        return JSONResponse(content=None, status_code=204)

    except Exception as error:
        logger.exception(f"Exception in DELETE /chat_history/sessions/{session_id}: {error}")
        raise HTTPException(status_code=500, detail=str(error))


# ===== Download Report Endpoint =====

@router.get("/download-report")
async def download_report():
    """Download the Financial Market Analysis Report."""
    try:
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_root = os.path.dirname(backend_dir)
        report_path = os.path.join(project_root, "data", "reports", "Financial Market Analysis Report 2023.pdf")

        if not os.path.exists(report_path):
            raise HTTPException(status_code=404, detail="Report not found")

        return FileResponse(
            path=report_path,
            media_type="application/pdf",
            filename="Financial_Market_Analysis_Report_2023.pdf",
            headers={
                "Content-Disposition": "attachment; filename=Financial_Market_Analysis_Report_2023.pdf"
            }
        )

    except Exception as error:
        logger.exception(f"Exception in /download-report: {error}")
        raise HTTPException(status_code=500, detail=str(error))
