#!/bin/bash

# Test script to see the full RAG response with citations

echo "🧪 Testing Full RAG Response with Citations"
echo "==========================================="
echo ""

# Start server in background
cd "$(dirname "$0")"
source venv/bin/activate

echo "📡 Starting server..."
uvicorn app.main:app --port 8000 > /tmp/rag_server.log 2>&1 &
SERVER_PID=$!

# Wait for server to start
sleep 5

echo "🔍 Sending query: 'What vision benefits does Northwind offer?'"
echo ""

# Send request and save full response
curl -s -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "What vision benefits does Northwind offer?"}
    ]
  }' > /tmp/rag_response.json

# Parse and display key parts
echo "✅ Response received. Analyzing..."
echo ""

echo "📄 CITATIONS:"
echo "-------------"
cat /tmp/rag_response.json | python3 -c "
import sys, json
data = json.load(sys.stdin)
citations = data.get('context', {}).get('data_points', {}).get('citations', [])
for i, citation in enumerate(citations, 1):
    print(f'{i}. {citation}')
print(f'\nTotal: {len(citations)} citations')
"

echo ""
echo "📝 TEXT SOURCES (first 2):"
echo "--------------------------"
cat /tmp/rag_response.json | python3 -c "
import sys, json
data = json.load(sys.stdin)
text_sources = data.get('context', {}).get('data_points', {}).get('text', [])
for i, source in enumerate(text_sources[:2], 1):
    print(f'{i}. {source[:150]}...')
    print()
"

echo "💬 ASSISTANT RESPONSE:"
echo "----------------------"
cat /tmp/rag_response.json | python3 -c "
import sys, json
data = json.load(sys.stdin)
content = data.get('message', {}).get('content', '')
print(content)
"

echo ""
echo "🔍 CITATION CHECK:"
echo "------------------"
cat /tmp/rag_response.json | python3 -c "
import sys, json, re
data = json.load(sys.stdin)
content = data.get('message', {}).get('content', '')

# Check for citations in response
citation_pattern = r'\[([^\]]+)\]'
matches = re.findall(citation_pattern, content)

if matches:
    print(f'✅ Found {len(matches)} inline citations in response:')
    for i, match in enumerate(matches[:5], 1):
        print(f'   {i}. [{match}]')
else:
    print('❌ No inline citations found in response!')
    print('   The LLM did not include [source] references.')
"

echo ""
echo "📊 RAG MODE:"
echo "------------"
cat /tmp/rag_response.json | python3 -c "
import sys, json
data = json.load(sys.stdin)
mode = data.get('rag_mode', 'Unknown')
complexity = data.get('complexity_score', 'N/A')
reasoning = data.get('decision_reasoning', 'N/A')
print(f'Mode: {mode}')
print(f'Complexity Score: {complexity}')
print(f'Reasoning: {reasoning}')
"

# Cleanup
echo ""
echo "🧹 Cleaning up..."
kill $SERVER_PID 2>/dev/null

echo "✅ Test complete!"
echo ""
echo "Full response saved to: /tmp/rag_response.json"
