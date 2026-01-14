"""
API routes for chat, Q&A, and history management.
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
        showAgenticRetrievalOption=False,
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
    """
    try:
        approach = request.app.state.ask_approach

        # Create session ID if needed
        session_state = body.session_state
        if session_state is None:
            session_state = create_session_id_if_needed()

        # Run the approach
        result = await approach.run(
            messages=body.messages,
            session_state=session_state,
            context=body.context,
        )

        # Ensure session_state is included in response
        result["session_state"] = session_state

        return JSONResponse(content=result)

    except Exception as error:
        logger.exception(f"Exception in /ask: {error}")
        raise HTTPException(status_code=500, detail=str(error))


# ===== Chat Endpoint (Multi-turn, non-streaming) =====

@router.post("/chat")
async def chat(request: Request, body: ChatAppRequest):
    """
    Multi-turn chat endpoint (non-streaming).
    """
    try:
        approach = request.app.state.chat_approach

        # Create session ID if needed
        session_state = body.session_state
        if session_state is None:
            session_state = create_session_id_if_needed()

        # Run the approach
        result = await approach.run(
            messages=body.messages,
            session_state=session_state,
            context=body.context,
        )

        # Ensure session_state is included in response
        result["session_state"] = session_state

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
    """
    try:
        approach = request.app.state.chat_approach

        # Create session ID if needed
        session_state = body.session_state
        if session_state is None:
            session_state = create_session_id_if_needed()

        # Get the streaming generator
        result_generator = await approach.run_stream(
            messages=body.messages,
            session_state=session_state,
            context=body.context,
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

@router.post("/chat_history", status_code=201)
async def save_chat_history(request: Request, body: ChatHistorySaveRequest):
    """
    Save chat history session to Cosmos DB.
    """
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
    """
    Get list of chat history sessions.
    """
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
    """
    Get a specific chat history session.
    """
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
    """
    Delete a chat history session.
    """
    history_service = request.app.state.cosmos_history_service

    if not history_service or not history_service.enabled:
        raise HTTPException(status_code=400, detail="Chat history not enabled")

    try:
        await history_service.delete_session(session_id)
        return JSONResponse(content=None, status_code=204)

    except Exception as error:
        logger.exception(f"Exception in DELETE /chat_history/sessions/{session_id}: {error}")
        raise HTTPException(status_code=500, detail=str(error))


# ===== Content Serving Endpoint =====

@router.get("/content/{path:path}")
async def get_content(request: Request, path: str):
    """
    Serve content files from blob storage.
    Note: In single-user mode, no access control is enforced.
    """
    try:
        blob_manager = request.app.state.global_blob_manager

        # Download blob content
        blob_content = await blob_manager.download_blob(path)

        # Determine content type from extension
        content_type = "application/octet-stream"
        if path.endswith(".pdf"):
            content_type = "application/pdf"
        elif path.endswith((".png", ".jpg", ".jpeg")):
            content_type = "image/jpeg"
        elif path.endswith(".txt"):
            content_type = "text/plain"

        return JSONResponse(
            content={"content": blob_content.decode('utf-8') if content_type == "text/plain" else blob_content.hex()},
            headers={"Content-Type": content_type}
        )

    except Exception as error:
        logger.exception(f"Exception in /content/{path}: {error}")
        raise HTTPException(status_code=404, detail="Content not found")


# ===== File Upload Endpoints =====

@router.post("/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    """
    Upload a document for indexing.
    """
    if not settings.USE_USER_UPLOAD:
        raise HTTPException(status_code=400, detail="File upload not enabled")

    try:
        user_blob_manager = request.app.state.user_blob_manager
        if not user_blob_manager:
            raise HTTPException(status_code=400, detail="User upload not configured")

        # Read file content
        content = await file.read()

        # Upload to blob storage
        await user_blob_manager.upload_blob(
            file.filename,
            content,
            content_type=file.content_type,
        )

        # TODO: Trigger ingestion/indexing process

        return JSONResponse(content={"filename": file.filename}, status_code=200)

    except Exception as error:
        logger.exception(f"Exception in /upload: {error}")
        raise HTTPException(status_code=500, detail=str(error))


@router.post("/delete_uploaded")
async def delete_uploaded_file(request: Request, filename: str = Form(...)):
    """
    Delete an uploaded file.
    """
    if not settings.USE_USER_UPLOAD:
        raise HTTPException(status_code=400, detail="File upload not enabled")

    try:
        user_blob_manager = request.app.state.user_blob_manager
        if not user_blob_manager:
            raise HTTPException(status_code=400, detail="User upload not configured")

        # Delete from blob storage
        await user_blob_manager.delete_blob(filename)

        # TODO: Remove from search index

        return JSONResponse(content={}, status_code=200)

    except Exception as error:
        logger.exception(f"Exception in /delete_uploaded: {error}")
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/list_uploaded")
async def list_uploaded_files(request: Request):
    """
    List uploaded files for the user.
    """
    if not settings.USE_USER_UPLOAD:
        raise HTTPException(status_code=400, detail="File upload not enabled")

    try:
        user_blob_manager = request.app.state.user_blob_manager
        if not user_blob_manager:
            raise HTTPException(status_code=400, detail="User upload not configured")

        # List blobs
        files = await user_blob_manager.list_blobs()

        return JSONResponse(content={"files": files}, status_code=200)

    except Exception as error:
        logger.exception(f"Exception in /list_uploaded: {error}")
        raise HTTPException(status_code=500, detail=str(error))


# ===== Download Report Endpoint =====

@router.get("/download-report")
async def download_report():
    """
    Download the Financial Market Analysis Report.
    """
    try:
        # Path to the financial report (relative to backend directory)
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_root = os.path.dirname(backend_dir)
        report_path = os.path.join(project_root, "data", "reports", "Financial Market Analysis Report 2023.pdf")

        # Check if file exists
        if not os.path.exists(report_path):
            raise HTTPException(status_code=404, detail="Report not found")

        # Return the file as a download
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
