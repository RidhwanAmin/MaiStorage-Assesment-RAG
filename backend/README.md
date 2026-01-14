# Azure OpenAI RAG Backend (FastAPI)

FastAPI backend for the Azure OpenAI RAG Demo application. This backend provides chat and Q&A endpoints powered by Azure AI Search and Azure OpenAI.

## Features

- **RAG (Retrieval Augmented Generation)**: Chat with your documents using Azure AI Search and Azure OpenAI
- **Streaming Responses**: Real-time streaming of chat responses
- **Chat History**: Persistent chat history with Azure Cosmos DB
- **Vector Search**: Semantic search with embeddings
- **Multimodal Support**: Process documents with images (optional)
- **File Upload**: Upload and index your own documents (optional)
- **Single-User Mode**: Simplified deployment without authentication

## Architecture

```
backend/
├── app/
│   ├── api/              # API routes and endpoints
│   ├── approaches/       # RAG business logic (ported from original)
│   ├── core/             # Configuration and lifespan management
│   ├── models/           # Pydantic request/response models
│   ├── services/         # Azure service wrappers
│   ├── prepdocslib/      # Document processing utilities
│   └── main.py           # FastAPI application entry point
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variable template
└── README.md             # This file
```

## Prerequisites

- Python 3.10, 3.11, 3.12, or 3.13
- Azure subscription with:
  - Azure AI Search
  - Azure OpenAI (or OpenAI API key)
  - Azure Storage Account
  - Azure Cosmos DB (optional, for chat history)
  - Azure Vision (optional, for multimodal)

## Setup

### 1. Install Dependencies

```bash
cd backend
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example environment file and fill in your Azure resource details:

```bash
cp .env.example .env
```

Edit `.env` with your Azure resource names and settings:

```env
# Required
AZURE_SEARCH_SERVICE=your-search-service-name
AZURE_STORAGE_ACCOUNT=your-storage-account-name
AZURE_OPENAI_SERVICE=your-openai-service-name
AZURE_OPENAI_CHATGPT_DEPLOYMENT=gpt-4o-mini
AZURE_OPENAI_EMB_DEPLOYMENT=text-embedding-3-large

# Optional (for chat history)
AZURE_COSMOSDB_ACCOUNT=your-cosmos-account-name

# Feature flags
USE_VECTORS=true
USE_CHAT_HISTORY_COSMOS=true
```

### 3. Azure Authentication

The backend uses Azure credentials for authentication:

**Local Development:**
```bash
# Install Azure CLI
# https://docs.microsoft.com/cli/azure/install-azure-cli

# Login
az login

# Set your subscription (if you have multiple)
az account set --subscription "your-subscription-id"
```

**Azure Deployment:**
- Managed Identity is used automatically
- No additional configuration needed

## Running Locally

### Start the FastAPI Server

```bash
# Option 1: Using uvicorn directly
uvicorn app.main:app --reload --port 8000

# Option 2: Using the Python module
python -m app.main

# Option 3: Using the convenience script (if created)
python app/main.py
```

The API will be available at:
- http://localhost:8000
- API docs (Swagger): http://localhost:8000/docs
- Alternative docs (ReDoc): http://localhost:8000/redoc

### Health Check

```bash
curl http://localhost:8000/health
```

## API Endpoints

### Configuration
- `GET /api/config` - Get feature flags and application configuration

### Chat & Q&A
- `POST /api/ask` - Single-turn question answering
- `POST /api/chat` - Multi-turn chat (non-streaming)
- `POST /api/chat/stream` - Multi-turn chat with streaming responses (NDJSON)

### Chat History (Cosmos DB)
- `POST /api/chat_history` - Save chat session
- `GET /api/chat_history/sessions` - List chat sessions
- `GET /api/chat_history/sessions/{id}` - Get specific session
- `DELETE /api/chat_history/sessions/{id}` - Delete session

### File Management (if USE_USER_UPLOAD=true)
- `POST /api/upload` - Upload document
- `POST /api/delete_uploaded` - Delete uploaded file
- `GET /api/list_uploaded` - List uploaded files

### Content Serving
- `GET /api/content/{path}` - Serve content from blob storage

## Request/Response Examples

### Ask (Single-turn Q&A)

**Request:**
```json
POST /api/ask
{
  "messages": [
    {"role": "user", "content": "What is the return policy?"}
  ],
  "context": {
    "overrides": {
      "retrieval_mode": "hybrid",
      "semantic_ranker": true,
      "top": 5,
      "temperature": 0.7
    }
  }
}
```

**Response:**
```json
{
  "message": {
    "content": "The return policy allows...",
    "role": "assistant"
  },
  "context": {
    "data_points": {
      "text": ["Citation 1", "Citation 2"],
      "citations": ["doc1.pdf", "doc2.pdf"]
    },
    "thoughts": [
      {
        "title": "Search Query",
        "description": "return policy"
      }
    ],
    "followup_questions": []
  },
  "session_state": "uuid-session-id"
}
```

### Chat Stream (Multi-turn with Streaming)

**Request:**
```json
POST /api/chat/stream
{
  "messages": [
    {"role": "user", "content": "Tell me about your products"},
    {"role": "assistant", "content": "We offer..."},
    {"role": "user", "content": "What about pricing?"}
  ],
  "session_state": "existing-session-id"
}
```

**Response (NDJSON stream):**
```json
{"delta": {"role": "assistant"}, "context": {...}, "session_state": "..."}
{"delta": {"content": "Our", "role": "assistant"}}
{"delta": {"content": " pricing"}}
{"delta": {"content": " varies..."}}
...
{"delta": {"role": "assistant"}, "context": {...}}
```

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `AZURE_SEARCH_SERVICE` | Yes | - | Azure AI Search service name |
| `AZURE_SEARCH_INDEX` | No | `gptkbindex` | Search index name |
| `AZURE_STORAGE_ACCOUNT` | Yes | - | Storage account name |
| `AZURE_STORAGE_CONTAINER` | No | `content` | Blob container for documents |
| `AZURE_OPENAI_SERVICE` | Yes* | - | Azure OpenAI service name |
| `AZURE_OPENAI_CHATGPT_DEPLOYMENT` | Yes* | - | Chat model deployment |
| `AZURE_OPENAI_EMB_DEPLOYMENT` | Yes* | - | Embedding model deployment |
| `AZURE_COSMOSDB_ACCOUNT` | No | - | Cosmos DB account (for chat history) |
| `USE_VECTORS` | No | `true` | Enable vector search |
| `USE_MULTIMODAL` | No | `false` | Enable image processing |
| `USE_USER_UPLOAD` | No | `false` | Enable file uploads |
| `USE_CHAT_HISTORY_COSMOS` | No | `true` | Enable Cosmos DB chat history |
| `ALLOWED_ORIGIN` | No | `*` | CORS allowed origins |

*Required if `OPENAI_HOST=azure`

## Development

### Code Structure

- **`main.py`**: FastAPI app initialization, middleware, error handlers
- **`core/lifespan.py`**: Azure client initialization and cleanup
- **`core/config.py`**: Environment variable management with Pydantic
- **`api/routes.py`**: All API endpoint implementations
- **`approaches/`**: RAG business logic (search, retrieval, generation)
- **`models/`**: Pydantic models for request/response validation
- **`services/`**: Azure service wrappers (Cosmos DB, etc.)

### Adding New Endpoints

1. Define request/response models in `models/`
2. Add route handler in `api/routes.py`
3. Use `request.app.state` to access Azure clients
4. Follow existing error handling patterns

### Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests (when test suite is created)
pytest
```

## Deployment

### Azure Container Apps / App Service

The backend can be deployed to Azure using the parent project's infrastructure:

```bash
# From parent directory
azd up
```

See the main project README for deployment details.

### Docker (Optional)

```bash
# Build
docker build -t rag-backend .

# Run
docker run -p 8000:8000 --env-file .env rag-backend
```

## Troubleshooting

### Import Errors

If you see import errors, ensure you're running from the `backend/` directory:
```bash
cd backend
python -m uvicorn app.main:app --reload
```

### Azure Authentication Errors

```bash
# Verify you're logged in
az account show

# Re-login if needed
az login
```

### Missing Dependencies

```bash
pip install -r requirements.txt --upgrade
```

### Cosmos DB Connection Issues

- Verify `AZURE_COSMOSDB_ACCOUNT` is set correctly
- Ensure the database and container exist
- Check that your Azure credentials have access to Cosmos DB

## Performance Considerations

- **Cold Starts**: First request may be slow due to Azure client initialization
- **Streaming**: Use `/api/chat/stream` for better user experience with long responses
- **Caching**: Consider adding caching layer for frequently accessed documents
- **Connection Pooling**: Azure SDK clients are reused across requests via `app.state`

## Security Notes

- **Single-User Mode**: This backend is configured for single-user deployment without authentication
- **Production Use**: For multi-user scenarios, add authentication middleware
- **CORS**: Update `ALLOWED_ORIGIN` in production to restrict access
- **API Keys**: Never commit `.env` files to version control

## Migration from Quart

This backend is a FastAPI port of the original Quart backend with these changes:

- **Framework**: Quart → FastAPI
- **Dependency Injection**: `current_app.config` → `request.app.state`
- **Lifespan**: Quart hooks → FastAPI lifespan context manager
- **Authentication**: Removed (single-user mode)
- **Routing**: Blueprints → APIRouter

The core RAG logic in `approaches/` remains largely unchanged.

## Support

For issues and questions:
- Check the main project README
- Review FastAPI documentation: https://fastapi.tiangolo.com
- Azure AI Search docs: https://learn.microsoft.com/azure/search/
- Azure OpenAI docs: https://learn.microsoft.com/azure/ai-services/openai/

## License

See parent project LICENSE file.
