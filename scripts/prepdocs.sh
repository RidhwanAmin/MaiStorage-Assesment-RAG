#!/bin/sh

# Document ingestion script for post-provisioning
# Ingests sample documents from the original demo data folder

echo "🚀 Running document ingestion..."

# Check if data folder exists
if [ ! -d "../azure-search-openai-demo/data" ]; then
  echo "⚠️  Sample data folder not found at ../azure-search-openai-demo/data"
  echo "   Skipping document ingestion."
  echo "   You can manually ingest documents later using:"
  echo "   python backend/scripts/ingest_document.py <file-path>"
  exit 0
fi

# Activate virtual environment if it exists
if [ -d "backend/venv" ]; then
  . backend/venv/bin/activate
else
  echo "⚠️  Virtual environment not found. Creating..."
  cd backend
  python3 -m venv venv
  . venv/bin/activate
  pip install -q -r requirements.txt
  cd ..
fi

# Ingest sample documents
echo "📄 Ingesting sample documents..."

python backend/app/prepdocs.py \
  "../azure-search-openai-demo/data/*" \
  --verbose

echo "✅ Document ingestion complete!"
echo "   You can now test the RAG API with:"
echo "   curl -X POST \$BACKEND_URI/api/ask -H 'Content-Type: application/json' -d '{\"messages\": [{\"role\": \"user\", \"content\": \"What documents are available?\"}]}'"
