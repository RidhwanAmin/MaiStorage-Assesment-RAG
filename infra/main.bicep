// Simplified Bicep infrastructure for FastAPI RAG Demo
// Single-user deployment without authentication
targetScope = 'subscription'

@minLength(1)
@maxLength(64)
@description('Name of the environment that can be used as part of naming resource convention')
param environmentName string

@minLength(1)
@description('Primary location for all resources')
param location string

@description('Location for OpenAI resource (limited availability)')
@allowed(['canadaeast', 'eastus', 'eastus2', 'francecentral', 'japaneast', 'northcentralus', 'swedencentral', 'switzerlandnorth', 'uksouth', 'westeurope'])
@metadata({
  azd: {
    type: 'location'
  }
})
param openAiResourceGroupLocation string = 'eastus'

// Feature flags - Simplified for single-user
@description('Use vector search with embeddings')
param useVectors bool = true

@description('Enable multimodal features (images)')
param useMultimodal bool = false

@description('Enable user file uploads')
param useUserUpload bool = false

@description('Enable Cosmos DB chat history')
param useChatHistoryCosmos bool = true

// Service parameters
@description('Azure AI Search SKU')
@allowed(['free', 'basic', 'standard', 'standard2', 'standard3', 'storage_optimized_l1', 'storage_optimized_l2'])
param searchServiceSkuName string = 'basic'

@description('Azure Storage SKU')
@allowed(['Standard_LRS', 'Standard_GRS', 'Standard_RAGRS', 'Standard_ZRS', 'Premium_LRS', 'Premium_ZRS'])
param storageAccountSkuName string = 'Standard_LRS'

@description('Cosmos DB SKU')
@allowed(['serverless', 'provisioned'])
param cosmosDbSkuName string = 'serverless'

// Model deployments
@description('Chat GPT model name')
param chatGptModelName string = 'gpt-4o-mini'

@description('Chat GPT model version')
param chatGptModelVersion string = '2024-07-18'

@description('Embedding model name')
param embeddingModelName string = 'text-embedding-3-large'

@description('Embedding model dimensions')
param embeddingDimensions int = 3072

// Tags
var tags = {
  'azd-env-name': environmentName
  'app': 'azure-rag-fastapi'
}

// Resource naming
var resourceToken = toLower(uniqueString(subscription().id, environmentName, location))
var prefix = '${environmentName}-${resourceToken}'

// Resource Group
resource rg 'Microsoft.Resources/resourceGroups@2021-04-01' = {
  name: 'rg-${environmentName}'
  location: location
  tags: tags
}

// OpenAI Resource Group (may be in different location)
resource openAiResourceGroup 'Microsoft.Resources/resourceGroups@2021-04-01' = {
  name: 'rg-${environmentName}-openai'
  location: openAiResourceGroupLocation
  tags: tags
}

// ===== Storage Account =====
module storage 'core/storage/storage-account.bicep' = {
  name: 'storage'
  scope: rg
  params: {
    name: 'st${resourceToken}'
    location: location
    tags: tags
    sku: {
      name: storageAccountSkuName
    }
    containers: [
      {
        name: 'content'
        publicAccess: 'None'
      }
      {
        name: 'content-upload'
        publicAccess: 'None'
      }
    ]
  }
}

// ===== Azure AI Search =====
module search 'core/search/search-services.bicep' = {
  name: 'search'
  scope: rg
  params: {
    name: 'search-${resourceToken}'
    location: location
    tags: tags
    sku: {
      name: searchServiceSkuName
    }
    semanticSearch: searchServiceSkuName != 'free' ? 'free' : 'disabled'
  }
}

// ===== Azure OpenAI =====
module openAi 'core/ai/cognitiveservices.bicep' = {
  name: 'openai'
  scope: openAiResourceGroup
  params: {
    name: 'openai-${resourceToken}'
    location: openAiResourceGroupLocation
    tags: tags
    sku: {
      name: 'S0'
    }
    kind: 'OpenAI'
    deployments: [
      {
        name: chatGptModelName
        model: {
          format: 'OpenAI'
          name: chatGptModelName
          version: chatGptModelVersion
        }
        sku: {
          name: 'Standard'
          capacity: 30
        }
      }
      {
        name: embeddingModelName
        model: {
          format: 'OpenAI'
          name: embeddingModelName
          version: '1'
        }
        sku: {
          name: 'Standard'
          capacity: 30
        }
      }
    ]
  }
}

// ===== Document Intelligence =====
module documentIntelligence 'core/ai/cognitiveservices.bicep' = {
  name: 'documentintelligence'
  scope: rg
  params: {
    name: 'docintel-${resourceToken}'
    location: location
    tags: tags
    sku: {
      name: 'S0'
    }
    kind: 'FormRecognizer'
  }
}

// ===== Azure Cosmos DB (for chat history) =====
module cosmosDb 'core/database/cosmos/sql/cosmos-sql-db.bicep' = if (useChatHistoryCosmos) {
  name: 'cosmos'
  scope: rg
  params: {
    accountName: 'cosmos-${resourceToken}'
    databaseName: 'chat_history'
    location: location
    tags: tags
    containers: [
      {
        name: 'conversations'
        id: 'conversations'
        partitionKey: '/user_id'
      }
    ]
    kind: cosmosDbSkuName == 'serverless' ? 'GlobalDocumentDB' : 'GlobalDocumentDB'
    enableServerless: cosmosDbSkuName == 'serverless'
  }
}

// ===== Azure Vision (for multimodal) =====
module vision 'core/ai/cognitiveservices.bicep' = if (useMultimodal) {
  name: 'vision'
  scope: rg
  params: {
    name: 'vision-${resourceToken}'
    location: location
    tags: tags
    sku: {
      name: 'S1'
    }
    kind: 'ComputerVision'
  }
}

// ===== Azure Container Apps Environment =====
module containerAppsEnvironment 'core/host/container-apps-environment.bicep' = {
  name: 'container-apps-env'
  scope: rg
  params: {
    name: 'cae-${resourceToken}'
    location: location
    tags: tags
  }
}

// ===== Container Registry =====
module containerRegistry 'core/host/container-registry.bicep' = {
  name: 'container-registry'
  scope: rg
  params: {
    name: 'cr${resourceToken}'
    location: location
    tags: tags
  }
}

// ===== Backend Container App =====
module backend 'core/host/container-app.bicep' = {
  name: 'backend'
  scope: rg
  params: {
    name: 'ca-backend-${resourceToken}'
    location: location
    tags: union(tags, { 'azd-service-name': 'backend' })
    containerAppsEnvironmentName: containerAppsEnvironment.outputs.name
    containerRegistryName: containerRegistry.outputs.name
    env: [
      {
        name: 'AZURE_SEARCH_SERVICE'
        value: search.outputs.name
      }
      {
        name: 'AZURE_SEARCH_INDEX'
        value: 'gptkbindex'
      }
      {
        name: 'AZURE_STORAGE_ACCOUNT'
        value: storage.outputs.name
      }
      {
        name: 'AZURE_STORAGE_CONTAINER'
        value: 'content'
      }
      {
        name: 'AZURE_OPENAI_SERVICE'
        value: openAi.outputs.name
      }
      {
        name: 'AZURE_OPENAI_CHATGPT_DEPLOYMENT'
        value: chatGptModelName
      }
      {
        name: 'AZURE_OPENAI_CHATGPT_MODEL'
        value: chatGptModelName
      }
      {
        name: 'AZURE_OPENAI_EMB_DEPLOYMENT'
        value: embeddingModelName
      }
      {
        name: 'AZURE_OPENAI_EMB_MODEL_NAME'
        value: embeddingModelName
      }
      {
        name: 'AZURE_OPENAI_EMB_DIMENSIONS'
        value: string(embeddingDimensions)
      }
      {
        name: 'AZURE_DOCUMENTINTELLIGENCE_SERVICE'
        value: documentIntelligence.outputs.name
      }
      {
        name: 'AZURE_COSMOSDB_ACCOUNT'
        value: useChatHistoryCosmos ? cosmosDb.outputs.accountName : ''
      }
      {
        name: 'AZURE_COSMOSDB_DATABASE'
        value: 'chat_history'
      }
      {
        name: 'AZURE_COSMOSDB_CONVERSATIONS_CONTAINER'
        value: 'conversations'
      }
      {
        name: 'USE_VECTORS'
        value: string(useVectors)
      }
      {
        name: 'USE_MULTIMODAL'
        value: string(useMultimodal)
      }
      {
        name: 'USE_USER_UPLOAD'
        value: string(useUserUpload)
      }
      {
        name: 'USE_CHAT_HISTORY_COSMOS'
        value: string(useChatHistoryCosmos)
      }
      {
        name: 'OPENAI_HOST'
        value: 'azure'
      }
      {
        name: 'ALLOWED_ORIGIN'
        value: '*'
      }
    ]
    targetPort: 8000
  }
}

// ===== Outputs =====
output AZURE_LOCATION string = location
output AZURE_TENANT_ID string = tenant().tenantId
output AZURE_RESOURCE_GROUP string = rg.name

// Storage
output AZURE_STORAGE_ACCOUNT string = storage.outputs.name
output AZURE_STORAGE_CONTAINER string = 'content'

// Search
output AZURE_SEARCH_SERVICE string = search.outputs.name
output AZURE_SEARCH_INDEX string = 'gptkbindex'

// OpenAI
output AZURE_OPENAI_SERVICE string = openAi.outputs.name
output AZURE_OPENAI_RESOURCE_GROUP string = openAiResourceGroup.name
output AZURE_OPENAI_CHATGPT_DEPLOYMENT string = chatGptModelName
output AZURE_OPENAI_CHATGPT_MODEL string = chatGptModelName
output AZURE_OPENAI_EMB_DEPLOYMENT string = embeddingModelName
output AZURE_OPENAI_EMB_MODEL_NAME string = embeddingModelName
output AZURE_OPENAI_EMB_DIMENSIONS string = string(embeddingDimensions)

// Document Intelligence
output AZURE_DOCUMENTINTELLIGENCE_SERVICE string = documentIntelligence.outputs.name

// Cosmos DB
output AZURE_COSMOSDB_ACCOUNT string = useChatHistoryCosmos ? cosmosDb.outputs.accountName : ''
output AZURE_COSMOSDB_DATABASE string = 'chat_history'
output AZURE_COSMOSDB_CONVERSATIONS_CONTAINER string = 'conversations'

// Vision (if enabled)
output AZURE_VISION_ENDPOINT string = useMultimodal ? vision.outputs.endpoint : ''

// Backend
output BACKEND_URI string = backend.outputs.uri
output SERVICE_BACKEND_NAME string = backend.outputs.name

// Feature flags
output USE_VECTORS string = string(useVectors)
output USE_MULTIMODAL string = string(useMultimodal)
output USE_USER_UPLOAD string = string(useUserUpload)
output USE_CHAT_HISTORY_COSMOS string = string(useChatHistoryCosmos)
