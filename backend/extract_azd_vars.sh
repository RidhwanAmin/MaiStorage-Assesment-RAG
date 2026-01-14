#!/bin/bash
# Extract specific Azure values from azd environment
# This script automatically finds your azd environment and updates .env

set -e

echo "🔍 Looking for azd environment..."

# Find the azure-search-openai-demo directory
AZD_PROJECT_DIR="../../azure-search-openai-demo"

if [ ! -d "$AZD_PROJECT_DIR" ]; then
    echo "❌ Error: azure-search-openai-demo directory not found at $AZD_PROJECT_DIR"
    exit 1
fi

# Check if .azure directory exists
if [ ! -d "$AZD_PROJECT_DIR/.azure" ]; then
    echo "❌ Error: No azd environments found. Run 'azd provision' first."
    exit 1
fi

# Find environment directories (exclude . and ..)
ENV_DIRS=$(ls -d "$AZD_PROJECT_DIR/.azure"/*/ 2>/dev/null | grep -v "^\.$" | grep -v "^\.\.$" || true)

if [ -z "$ENV_DIRS" ]; then
    echo "❌ Error: No azd environments found in $AZD_PROJECT_DIR/.azure/"
    echo "   Run 'cd $AZD_PROJECT_DIR && azd provision' first."
    exit 1
fi

# Get the first (or only) environment
ENV_DIR=$(echo "$ENV_DIRS" | head -n 1)
ENV_NAME=$(basename "$ENV_DIR")

echo "✅ Found azd environment: $ENV_NAME"

# Check if .env file exists in the environment
AZD_ENV_FILE="$ENV_DIR/.env"

if [ ! -f "$AZD_ENV_FILE" ]; then
    echo "❌ Error: Environment file not found at $AZD_ENV_FILE"
    exit 1
fi

echo "📄 Loading values from $AZD_ENV_FILE"

# Source the azd environment file
source "$AZD_ENV_FILE"

# Check if required variables are set
if [ -z "$AZURE_SEARCH_SERVICE" ] || [ -z "$AZURE_STORAGE_ACCOUNT" ] || [ -z "$AZURE_OPENAI_SERVICE" ]; then
    echo "❌ Error: Required Azure variables not found in azd environment"
    echo "   Missing one or more of: AZURE_SEARCH_SERVICE, AZURE_STORAGE_ACCOUNT, AZURE_OPENAI_SERVICE"
    exit 1
fi

# Check if .env file exists in backend
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found. Creating from .env.example..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✅ Created .env from .env.example"
    else
        echo "❌ Error: .env.example not found. Please create .env file first."
        exit 1
    fi
fi

echo "📝 Updating .env with Azure resource values..."

# Update .env with actual values using sed
# macOS requires -i '' syntax, Linux requires -i
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    sed -i '' "s/^AZURE_SEARCH_SERVICE=.*/AZURE_SEARCH_SERVICE=${AZURE_SEARCH_SERVICE}/" .env
    sed -i '' "s/^AZURE_STORAGE_ACCOUNT=.*/AZURE_STORAGE_ACCOUNT=${AZURE_STORAGE_ACCOUNT}/" .env
    sed -i '' "s/^AZURE_OPENAI_SERVICE=.*/AZURE_OPENAI_SERVICE=${AZURE_OPENAI_SERVICE}/" .env

    # Update subscription and resource group if they exist
    if [ ! -z "$AZURE_SUBSCRIPTION_ID" ]; then
        sed -i '' "s/^# AZURE_SUBSCRIPTION_ID=.*/AZURE_SUBSCRIPTION_ID=${AZURE_SUBSCRIPTION_ID}/" .env
        sed -i '' "s/^AZURE_SUBSCRIPTION_ID=.*/AZURE_SUBSCRIPTION_ID=${AZURE_SUBSCRIPTION_ID}/" .env
    fi

    if [ ! -z "$AZURE_RESOURCE_GROUP" ]; then
        sed -i '' "s/^# AZURE_RESOURCE_GROUP=.*/AZURE_RESOURCE_GROUP=${AZURE_RESOURCE_GROUP}/" .env
        sed -i '' "s/^AZURE_RESOURCE_GROUP=.*/AZURE_RESOURCE_GROUP=${AZURE_RESOURCE_GROUP}/" .env
    fi

    # Update optional values if they exist in azd env
    if [ ! -z "$AZURE_DOCUMENTINTELLIGENCE_SERVICE" ]; then
        sed -i '' "s/^# AZURE_DOCUMENTINTELLIGENCE_SERVICE=.*/AZURE_DOCUMENTINTELLIGENCE_SERVICE=${AZURE_DOCUMENTINTELLIGENCE_SERVICE}/" .env
        sed -i '' "s/^AZURE_DOCUMENTINTELLIGENCE_SERVICE=.*/AZURE_DOCUMENTINTELLIGENCE_SERVICE=${AZURE_DOCUMENTINTELLIGENCE_SERVICE}/" .env
    fi

    if [ ! -z "$AZURE_COSMOSDB_ACCOUNT" ]; then
        sed -i '' "s/^# AZURE_COSMOSDB_ACCOUNT=.*/AZURE_COSMOSDB_ACCOUNT=${AZURE_COSMOSDB_ACCOUNT}/" .env
        sed -i '' "s/^AZURE_COSMOSDB_ACCOUNT=.*/AZURE_COSMOSDB_ACCOUNT=${AZURE_COSMOSDB_ACCOUNT}/" .env
    fi
else
    # Linux
    sed -i "s/^AZURE_SEARCH_SERVICE=.*/AZURE_SEARCH_SERVICE=${AZURE_SEARCH_SERVICE}/" .env
    sed -i "s/^AZURE_STORAGE_ACCOUNT=.*/AZURE_STORAGE_ACCOUNT=${AZURE_STORAGE_ACCOUNT}/" .env
    sed -i "s/^AZURE_OPENAI_SERVICE=.*/AZURE_OPENAI_SERVICE=${AZURE_OPENAI_SERVICE}/" .env

    if [ ! -z "$AZURE_SUBSCRIPTION_ID" ]; then
        sed -i "s/^# AZURE_SUBSCRIPTION_ID=.*/AZURE_SUBSCRIPTION_ID=${AZURE_SUBSCRIPTION_ID}/" .env
        sed -i "s/^AZURE_SUBSCRIPTION_ID=.*/AZURE_SUBSCRIPTION_ID=${AZURE_SUBSCRIPTION_ID}/" .env
    fi

    if [ ! -z "$AZURE_RESOURCE_GROUP" ]; then
        sed -i "s/^# AZURE_RESOURCE_GROUP=.*/AZURE_RESOURCE_GROUP=${AZURE_RESOURCE_GROUP}/" .env
        sed -i "s/^AZURE_RESOURCE_GROUP=.*/AZURE_RESOURCE_GROUP=${AZURE_RESOURCE_GROUP}/" .env
    fi

    if [ ! -z "$AZURE_DOCUMENTINTELLIGENCE_SERVICE" ]; then
        sed -i "s/^# AZURE_DOCUMENTINTELLIGENCE_SERVICE=.*/AZURE_DOCUMENTINTELLIGENCE_SERVICE=${AZURE_DOCUMENTINTELLIGENCE_SERVICE}/" .env
        sed -i "s/^AZURE_DOCUMENTINTELLIGENCE_SERVICE=.*/AZURE_DOCUMENTINTELLIGENCE_SERVICE=${AZURE_DOCUMENTINTELLIGENCE_SERVICE}/" .env
    fi

    if [ ! -z "$AZURE_COSMOSDB_ACCOUNT" ]; then
        sed -i "s/^# AZURE_COSMOSDB_ACCOUNT=.*/AZURE_COSMOSDB_ACCOUNT=${AZURE_COSMOSDB_ACCOUNT}/" .env
        sed -i "s/^AZURE_COSMOSDB_ACCOUNT=.*/AZURE_COSMOSDB_ACCOUNT=${AZURE_COSMOSDB_ACCOUNT}/" .env
    fi
fi

echo ""
echo "✅ .env updated with azd values!"
echo ""
echo "📋 Updated values:"
echo "   AZURE_SEARCH_SERVICE=$AZURE_SEARCH_SERVICE"
echo "   AZURE_STORAGE_ACCOUNT=$AZURE_STORAGE_ACCOUNT"
echo "   AZURE_OPENAI_SERVICE=$AZURE_OPENAI_SERVICE"

if [ ! -z "$AZURE_SUBSCRIPTION_ID" ]; then
    echo "   AZURE_SUBSCRIPTION_ID=$AZURE_SUBSCRIPTION_ID"
fi

if [ ! -z "$AZURE_RESOURCE_GROUP" ]; then
    echo "   AZURE_RESOURCE_GROUP=$AZURE_RESOURCE_GROUP"
fi

if [ ! -z "$AZURE_DOCUMENTINTELLIGENCE_SERVICE" ]; then
    echo "   AZURE_DOCUMENTINTELLIGENCE_SERVICE=$AZURE_DOCUMENTINTELLIGENCE_SERVICE"
fi

if [ ! -z "$AZURE_COSMOSDB_ACCOUNT" ]; then
    echo "   AZURE_COSMOSDB_ACCOUNT=$AZURE_COSMOSDB_ACCOUNT"
fi

echo ""
echo "🎉 Configuration complete! You can now start the backend:"
echo "   ./start.sh"
