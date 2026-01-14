#!/bin/bash

# Add critical missing environment variables to Vercel

set -e

echo "🔧 Adding missing critical environment variables..."

# Add each variable
echo "azure" | vercel env add OPENAI_HOST production 2>/dev/null || echo "⚠️  OPENAI_HOST might already exist"
echo "true" | vercel env add USE_VECTORS production 2>/dev/null || echo "⚠️  USE_VECTORS might already exist"
echo "true" | vercel env add ENABLE_AGENTIC_RAG production 2>/dev/null || echo "⚠️  ENABLE_AGENTIC_RAG might already exist"
echo "true" | vercel env add AGENTIC_RAG_AUTO_MODE production 2>/dev/null || echo "⚠️  AGENTIC_RAG_AUTO_MODE might already exist"
echo "content" | vercel env add AZURE_STORAGE_CONTAINER production 2>/dev/null || echo "⚠️  AZURE_STORAGE_CONTAINER might already exist"

echo ""
echo "✅ Done! Now redeploy: vercel --prod"
