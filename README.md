# AI Financial Report Analysis

A multimodal RAG (Retrieval-Augmented Generation) application for analyzing financial reports using Azure OpenAI GPT-4 Vision and Azure AI Search.

## Features

- 📊 **AI-Powered Financial Analysis** - Chat interface for querying financial documents
- 🖼️ **Multimodal Support** - Analyze both text and images (charts, graphs, tables) in PDFs
- 📚 **Citation System** - Clickable citations with source references in sidebar
- 📥 **Report Download** - Direct download of Financial Market Analysis Report
- 💬 **Multi-Turn Conversations** - Context-aware query processing with conversation history
- 🎯 **Hybrid Search** - Combines vector embeddings and text search with semantic ranking

## Project Structure

```
azure-openai-rag-demo/
├── backend/                 # FastAPI backend application
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── approaches/     # RAG implementation (ChatReadRetrieveRead)
│   │   ├── core/           # Configuration and lifespan management
│   │   ├── models/         # Request/response models
│   │   ├── prepdocslib/    # Document processing utilities
│   │   └── services/       # Azure services (Search, OpenAI, Storage, Cosmos)
│   ├── scripts/            # Ingestion scripts
│   └── venv/               # Python virtual environment
│
├── frontend/               # React + TypeScript + Vite frontend
│   ├── src/
│   │   ├── components/    # React components (Chat, ChatMessage, SourcesPanel)
│   │   ├── api/           # API client
│   │   ├── types/         # TypeScript type definitions
│   │   └── styles/        # CSS styling
│   └── node_modules/      # Node dependencies
│
├── data/                   # Data files
│   └── reports/           # PDF reports for download
│       └── Financial Market Analysis Report 2023.pdf
│
├── docs/                   # Documentation
│   ├── FRONTEND_UPDATES.md
│   ├── FRONTEND_CITATION_BEHAVIOR.md
│   ├── CHAT_HISTORY_ARCHITECTURE.md
│   ├── CHAT_HISTORY_TEST_RESULTS.md
│   ├── MESSAGE_HISTORY_TRUNCATION.md
│   ├── MULTIMODAL_IMPLEMENTATION.md
│   └── INDEXING_QUICKSTART.md
│
├── infra/                  # Azure infrastructure (Bicep templates)
└── scripts/                # Deployment scripts
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Azure subscription with:
  - Azure OpenAI Service (GPT-4.1-mini with vision support)
  - Azure AI Search
  - Azure Storage Account
  - Azure Cosmos DB (optional, for chat history)

### 1. Backend Setup

```bash
# Navigate to backend directory
cd azure-openai-rag-demo/backend

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
# Copy .env.example to .env and fill in your Azure credentials

# Start the backend server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend will be available at: http://localhost:8000

### 2. Frontend Setup

```bash
# Navigate to frontend directory
cd azure-openai-rag-demo/frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

Frontend will be available at: http://localhost:3000

### 3. Index Documents

Before using the chat, you need to index your documents:

```bash
cd azure-openai-rag-demo/backend

# Activate virtual environment
source venv/bin/activate

# Run ingestion script
python scripts/multimodal_ingest.py \
  --files "path/to/your/documents/*.pdf" \
  --storageaccount <storage_account_name> \
  --container <container_name> \
  --searchservice <search_service_name> \
  --index <index_name>
```

See [INDEXING_QUICKSTART.md](docs/INDEXING_QUICKSTART.md) for detailed indexing instructions.

## Usage

1. **Open the application** at http://localhost:3000
2. **Ask questions** about your indexed financial documents
3. **Click citations** in responses to view source details in the sidebar
4. **Download report** using the "📥 Download Report" button in the header
5. **Clear chat** to start a new conversation

### Example Questions

- "What figures or charts are in the Simple Figure document?"
- "What are the key findings in the financial analysis report?"
- "Show me revenue trends from the market analysis"
- "What colors is the pie chart?" (context-aware follow-up)

## Configuration

### Backend Environment Variables

Create a `.env` file in `backend/` directory:

```env
# Azure OpenAI
AZURE_OPENAI_SERVICE=<your-openai-service-name>
AZURE_OPENAI_CHATGPT_DEPLOYMENT=<your-gpt-deployment>
AZURE_OPENAI_CHATGPT_MODEL=gpt-4.1-mini

# Azure AI Search
AZURE_SEARCH_SERVICE=<your-search-service-name>
AZURE_SEARCH_INDEX=<your-index-name>

# Azure Storage
AZURE_STORAGE_ACCOUNT=<your-storage-account>
AZURE_STORAGE_CONTAINER=<your-container-name>

# Azure Vision (for image processing)
AZURE_VISION_ENDPOINT=<your-vision-endpoint>

# Cosmos DB (optional, for chat history)
AZURE_COSMOSDB_ACCOUNT=<your-cosmosdb-account>
AZURE_COSMOSDB_DATABASE=<database-name>
AZURE_COSMOSDB_CONVERSATIONS_CONTAINER=<container-name>

# Feature Flags
USE_MULTIMODAL=true
USE_VECTORS=true
USE_CHAT_HISTORY_COSMOS=true
USE_CHAT_HISTORY_BROWSER=true
```

### Frontend Configuration

The frontend is pre-configured to connect to `http://localhost:8000`. To change this, edit `frontend/vite.config.ts`:

```typescript
server: {
  port: 3000,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',  // Change this for production
      changeOrigin: true,
    },
  },
}
```

## Key Features Explained

### Multimodal RAG

- Uses GPT-4 Vision to extract text and describe images from PDFs
- Combines text embeddings and image descriptions for comprehensive search
- Enables querying about charts, graphs, and visual elements

### Chat History & Context

- Maintains conversation context across multiple turns
- Rewrites shortened queries using conversation history
- Example: "What colors is it?" → "Simple Figure document colors"
- See [CHAT_HISTORY_ARCHITECTURE.md](docs/CHAT_HISTORY_ARCHITECTURE.md)

### Citation System

- Clickable citations in format `[filename.pdf#page=X]`
- Sidebar shows source content when citation is clicked
- Only displays clicked citation (not all sources)
- See [FRONTEND_CITATION_BEHAVIOR.md](docs/FRONTEND_CITATION_BEHAVIOR.md)

## API Endpoints

- `GET /api/config` - Get application configuration
- `POST /api/chat` - Multi-turn chat (non-streaming)
- `POST /api/chat/stream` - Multi-turn chat (streaming)
- `GET /api/download-report` - Download Financial Market Analysis Report
- `POST /api/chat_history` - Save chat history to Cosmos DB
- `GET /api/chat_history/sessions` - List chat sessions
- `GET /api/chat_history/sessions/{id}` - Get specific session
- `DELETE /api/chat_history/sessions/{id}` - Delete session

## Documentation

- [Frontend Updates](docs/FRONTEND_UPDATES.md) - UI/UX changes and features
- [Citation Behavior](docs/FRONTEND_CITATION_BEHAVIOR.md) - How citations work
- [Chat History Architecture](docs/CHAT_HISTORY_ARCHITECTURE.md) - Context-aware queries
- [Chat History Test Results](docs/CHAT_HISTORY_TEST_RESULTS.md) - Multi-turn conversation tests
- [Multimodal Implementation](docs/MULTIMODAL_IMPLEMENTATION.md) - GPT-4 Vision integration
- [Message History Truncation](docs/MESSAGE_HISTORY_TRUNCATION.md) - Token management
- [Indexing Quickstart](docs/INDEXING_QUICKSTART.md) - Document indexing guide

## Architecture

### Backend (FastAPI)

- **Approach:** ChatReadRetrieveRead pattern
  1. Analyze conversation history
  2. Generate context-aware search query
  3. Execute hybrid search (text + vector)
  4. Apply semantic ranking
  5. Generate response with citations

- **Azure Services:**
  - Azure OpenAI (GPT-4.1-mini for chat, text-embedding-ada-002)
  - Azure AI Search (hybrid search with semantic ranking)
  - Azure Storage (blob storage for documents)
  - Azure Computer Vision (image description)
  - Azure Cosmos DB (optional chat history storage)

### Frontend (React + TypeScript)

- **UI Framework:** React 18 with TypeScript
- **Build Tool:** Vite (fast dev server, HMR)
- **Styling:** Custom CSS with CSS variables
- **Markdown:** React Markdown with GitHub Flavored Markdown
- **State Management:** React hooks (useState, useEffect)

## Testing

Run the test suite to verify functionality:

```bash
cd azure-openai-rag-demo/backend

# Test single query
python test_query.py

# Test multi-turn conversation
python test_conversation.py
```

See [CHAT_HISTORY_TEST_RESULTS.md](docs/CHAT_HISTORY_TEST_RESULTS.md) for detailed test results.

## Deployment

For Azure deployment instructions, see:
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [INFRASTRUCTURE_SETUP.md](INFRASTRUCTURE_SETUP.md)

## Troubleshooting

### Backend won't start

- Verify Azure credentials in `.env`
- Check Python version (3.11+ required)
- Ensure all dependencies installed: `pip install -r requirements.txt`

### Frontend errors

- Clear node_modules: `rm -rf node_modules && npm install`
- Check backend is running on port 8000
- Verify proxy configuration in `vite.config.ts`

### Search returns no results

- Verify documents are indexed in Azure AI Search
- Check search index name in `.env`
- Ensure embeddings are generated during ingestion

### Citations not clickable

- Verify response format includes `[filename.pdf#page=X]` pattern
- Check console for JavaScript errors
- Ensure sources are parsed correctly in `parseSourcesFromResponse()`

## Contributing

This is a demonstration project. For production use, consider:

1. **Security:**
   - Add authentication/authorization
   - Implement rate limiting
   - Sanitize user inputs
   - Use environment-specific configurations

2. **Performance:**
   - Implement message history truncation
   - Add conversation summarization for long chats
   - Enable response streaming for better UX
   - Cache frequent queries

3. **Monitoring:**
   - Add Application Insights
   - Track API usage and costs
   - Monitor search quality metrics
   - Log conversation analytics

## License

This project is for educational and demonstration purposes.

## Support

For questions or issues:
- Check the [documentation](docs/)
- Review test results in [CHAT_HISTORY_TEST_RESULTS.md](docs/CHAT_HISTORY_TEST_RESULTS.md)
- See implementation details in [MULTIMODAL_IMPLEMENTATION.md](docs/MULTIMODAL_IMPLEMENTATION.md)

---

**Built with:** Azure OpenAI | Azure AI Search | FastAPI | React | TypeScript
