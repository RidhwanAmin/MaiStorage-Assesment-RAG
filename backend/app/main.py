"""
FastAPI main application for Azure OpenAI RAG Demo.
Single-user chat application with Azure AI Search and OpenAI.
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import routes_hybrid as routes
from app.core.config import settings
from app.core.lifespan import lifespan
from app.middleware import RateLimitMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

# Create FastAPI app with lifespan
app = FastAPI(
    title="Azure OpenAI RAG Demo",
    description="Chat with your data using Azure OpenAI and Azure AI Search",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS middleware configuration
# Allow React frontend (both local and Azure deployments)
allowed_origins = [
    "http://localhost:3000",
    "http://localhost:5173",  # Vite dev server
    "http://localhost:50505",  # Original dev server port
]

# Add Azure and custom origins if specified
if settings.ALLOWED_ORIGIN != "*":
    allowed_origins.append(settings.ALLOWED_ORIGIN)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if settings.ALLOWED_ORIGIN != "*" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware (10 requests per minute by default)
# Adjust the number based on your needs for public access
app.add_middleware(RateLimitMiddleware, requests_per_minute=10)

# Include API routes with /api prefix (full path is /api/chat, etc.)
app.include_router(routes.router, prefix="/api")


@app.get("/")
async def root():
    """Health check endpoint."""
    return JSONResponse({
        "status": "healthy",
        "message": "Azure OpenAI RAG Demo API",
        "version": "2.0.0"
    })


@app.get("/health")
async def health():
    """Health check for monitoring."""
    return JSONResponse({"status": "healthy"})


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": f"An error occurred: {str(exc)}",
            "type": type(exc).__name__
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
