# History Chatbot API

A RAG-based chatbot API specialized for Japanese Wikipedia history category

## Overview

This API generates answers to users' history-related questions using RAG (Retrieval-Augmented Generation) methodology, targeting articles from the Japanese Wikipedia history category.

### Key Features

- **Query Enhancement**: Expand user questions with related keywords using LLM
- **Vector Search**: High-speed similarity search using PostgreSQL + pgvector
- **RAG Answer Generation**: Generate answers by combining search results and queries with LLM
- **Streaming Support**: Real-time response streaming with OpenAI-compatible SSE format
- **API Authentication**: Optional X-API-Key header authentication for production environments
- **Conversation History Support**: Context understanding considering previous conversations
- **Environment-specific Logging**: Log output according to development/production environments

### Tech Stack

- **API**: FastAPI (asynchronous processing)
- **Configuration Management**: pydantic-settings
- **Database**: PostgreSQL + pgvector (direct asyncpg connection)
- **LLM**: OpenAI API (GPT-4o-mini, etc.)
- **Embeddings**: OpenAI Embeddings (text-embedding-3-small)

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
# Copy configuration file
cp app/env.db.example app/.env.db

# Set actual values
vi app/.env.db
```

Required environment variables:

```bash
# Database connection
VECTOR_DB_HOST=localhost
VECTOR_DB_PORT=5432
VECTOR_DB_NAME=vector_db
VECTOR_DB_USER=postgres
VECTOR_DB_PASSWORD=your_password
VECTOR_DB_TABLE=embeddings

# OpenAI API
OPENAI_API_KEY=sk-your_api_key_here

# Query Enhancement Settings
ENHANCEMENT_MODEL=gpt-4o-mini
ENHANCEMENT_TEMPERATURE=0.1

# RAG Model Settings
RAG_MODEL=gpt-4o-mini
RAG_TEMPERATURE=0.3
RAG_MAX_TOKENS=2000

# Vector Search Settings
VECTOR_SEARCH_LIMIT=5
VECTOR_SEARCH_THRESHOLD=0.4

# Logging Settings
ENVIRONMENT=development
LOG_LEVEL=INFO
LOG_DESTINATION=local_file

# API Authentication (optional, for production)
ENABLE_AUTH=false
INTERNAL_API_KEY=your-secret-api-key-here
```

### 3. Database Preparation

Install the pgvector extension to PostgreSQL and prepare embedding vector data.

### 4. Start Application

```bash
cd app
python main.py
```

or

```bash
cd app
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

## API Usage

### Basic Chat

```bash
curl -X POST "http://localhost:8080/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Tell me about Oda Nobunaga",
    "template_name": "default"
  }'
```

### Chat with Authentication (Production)

```bash
curl -X POST "http://localhost:8080/api/v1/chat" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-api-key" \
  -d '{
    "query": "Tell me about Oda Nobunaga",
    "template_name": "default"
  }'
```

### Streaming Chat

```bash
curl -X POST "http://localhost:8080/api/v1/chat/stream" \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "query": "Tell me about Oda Nobunaga",
    "template_name": "default"
  }'
```

The streaming endpoint returns Server-Sent Events (SSE) in OpenAI-compatible format:

```json
data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4o-mini","choices":[{"index":0,"delta":{"content":"織田信長"},"finish_reason":null}]}

data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4o-mini","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

### Chat with History

```bash
curl -X POST "http://localhost:8080/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What were his political characteristics?",
    "template_name": "default",
    "history": [
      {
        "role": "user",
        "content": "Tell me about Oda Nobunaga"
      },
      {
        "role": "assistant",
        "content": "Oda Nobunaga (1534-1582) was a military commander during the Sengoku period..."
      }
    ]
  }'
```

### Health Check

```bash
curl "http://localhost:8080/api/v1/health"
```

### Service Info

```bash
curl "http://localhost:8080/api/v1/info"
```

### Clear Cache (Admin)

```bash
curl -X POST "http://localhost:8080/api/v1/cache/clear" \
  -H "X-API-Key: your-secret-api-key"
```

## API Endpoints

- `POST /api/v1/chat` - Chat with the bot (returns complete response)
- `POST /api/v1/chat/stream` - Chat with the bot (streaming response via SSE)
- `GET /api/v1/health` - Health check with database connectivity verification
- `GET /api/v1/info` - Service information
- `POST /api/v1/cache/clear` - Clear cache (requires authentication)
- `GET /` - Root endpoint with service overview
- `GET /health` - Simple health check
- `GET /docs` - Swagger UI
- `GET /openapi.json` - OpenAPI specification

### Authentication

API authentication can be enabled/disabled via the `ENABLE_AUTH` environment variable:

- **Development** (`ENABLE_AUTH=false`): No authentication required
- **Production** (`ENABLE_AUTH=true`): Requires `X-API-Key` header with valid API key

Protected endpoints when authentication is enabled:
- `POST /api/v1/chat`
- `POST /api/v1/chat/stream`
- `POST /api/v1/cache/clear`

Public endpoints (no authentication required):
- `GET /api/v1/health`
- `GET /api/v1/info`
- `GET /health`
- `GET /`

## Development

### Run Tests

```bash
cd app
pytest
```

### Code Quality Check

```bash
# Linting
black app/
isort app/

# Type checking
mypy app/
```

## Deployment

### Cloud Run with Cloud Build

This project uses Cloud Build for automated deployment to Cloud Run. The build configuration is defined in `cloudbuild.yaml`.

**Important**: Before deploying, you must configure three secrets in Secret Manager:
- `openai-api-key`: Your OpenAI API key
- `vector-db-password`: Database password for PostgreSQL
- `internal-api-key`: API key for authenticating requests to the chatbot API

#### Prerequisites

1. Enable required Google Cloud services:
```bash
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable artifactregistry.googleapis.com
```

2. Create Artifact Registry repository:
```bash
gcloud artifacts repositories create my-rag-llm-images \
  --repository-format=docker \
  --location=asia-northeast1
```

3. Store secrets in Secret Manager:
```bash
# OpenAI API Key
echo -n "sk-your-api-key" | gcloud secrets create openai-api-key --data-file=-

# Database Password
echo -n "your-db-password" | gcloud secrets create vector-db-password --data-file=-

# Internal API Key for authentication
echo -n "your-internal-api-key" | gcloud secrets create internal-api-key --data-file=-
```

4. Grant Secret Manager access to Cloud Run service account:
```bash
gcloud secrets add-iam-policy-binding openai-api-key \
  --member="serviceAccount:YOUR_SERVICE_ACCOUNT@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding vector-db-password \
  --member="serviceAccount:YOUR_SERVICE_ACCOUNT@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding internal-api-key \
  --member="serviceAccount:YOUR_SERVICE_ACCOUNT@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

#### Deploy with Cloud Build

Deploy using the Cloud Build configuration:

```bash
gcloud builds submit --config cloudbuild.yaml \
  --substitutions=_SERVICE_NAME=history-chatbot-api,_REGION=asia-northeast1,_REPOSITORY=my-rag-llm-images
```

#### Cloud Build Configuration

The `cloudbuild.yaml` file contains:
- Docker image build with caching
- Push to Artifact Registry
- Cloud Run deployment with all necessary environment variables and secrets

You can customize deployment settings by modifying the substitution variables in Cloud Build trigger or command line:

```bash
gcloud builds submit --config cloudbuild.yaml \
  --substitutions=\
_SERVICE_NAME=history-chatbot-api,\
_REGION=asia-northeast1,\
_REPOSITORY=my-rag-llm-images,\
_MEMORY=2Gi,\
_CPU=2,\
_MIN_INSTANCES=0,\
_MAX_INSTANCES=10,\
_TIMEOUT=300,\
_CONCURRENCY=80,\
_DB_HOST=your-db-host,\
_DB_PORT=5432,\
_DB_NAME=vector_db,\
_DB_USER=postgres,\
_DB_TABLE=embeddings,\
_ENHANCEMENT_MODEL=gpt-4o-mini,\
_ENHANCEMENT_TEMPERATURE=0.1,\
_RAG_MODEL=gpt-4o-mini,\
_RAG_TEMPERATURE=0.3,\
_RAG_MAX_TOKENS=2000,\
_VECTOR_SEARCH_LIMIT=5,\
_VECTOR_SEARCH_THRESHOLD=0.4,\
_SERVICE_ACCOUNT=YOUR_SERVICE_ACCOUNT@PROJECT_ID.iam.gserviceaccount.com
```

#### Set up Cloud Build Trigger (Optional)

For automatic deployment on git push:

```bash
gcloud builds triggers create github \
  --repo-name=YOUR_REPO_NAME \
  --repo-owner=YOUR_GITHUB_USERNAME \
  --branch-pattern="^main$" \
  --build-config=cloudbuild.yaml \
  --substitutions=_SERVICE_NAME=history-chatbot-api,_REGION=asia-northeast1,_REPOSITORY=my-rag-llm-images
```

**Note**: You can also configure substitution variables through the Cloud Build GUI:
1. Navigate to Cloud Build > Triggers in the Google Cloud Console
2. Create or edit a trigger
3. In the "Substitution variables" section, add your custom variables (e.g., `_DB_HOST`, `_MEMORY`, `_CPU`, etc.)
4. These GUI-configured variables will override the default values in `cloudbuild.yaml`

### Environment Variables (Production)

Environment variables are configured in `cloudbuild.yaml`:

```bash
# Application settings
ENVIRONMENT=production
LOG_DESTINATION=stdout
LOG_LEVEL=INFO
ENABLE_AUTH=true

# Database settings (configured via substitutions)
VECTOR_DB_HOST=${_DB_HOST}
VECTOR_DB_PORT=${_DB_PORT}
VECTOR_DB_NAME=${_DB_NAME}
VECTOR_DB_USER=${_DB_USER}
VECTOR_DB_TABLE=${_DB_TABLE}

# AI model settings (configured via substitutions)
ENHANCEMENT_MODEL=${_ENHANCEMENT_MODEL}
ENHANCEMENT_TEMPERATURE=${_ENHANCEMENT_TEMPERATURE}
RAG_MODEL=${_RAG_MODEL}
RAG_TEMPERATURE=${_RAG_TEMPERATURE}
RAG_MAX_TOKENS=${_RAG_MAX_TOKENS}

# Search settings (configured via substitutions)
VECTOR_SEARCH_LIMIT=${_VECTOR_SEARCH_LIMIT}
VECTOR_SEARCH_THRESHOLD=${_VECTOR_SEARCH_THRESHOLD}

# Secrets (stored in Secret Manager)
OPENAI_API_KEY=<from Secret Manager>
VECTOR_DB_PASSWORD=<from Secret Manager>
INTERNAL_API_KEY=<from Secret Manager>
```

## Frontend Integration

### Type Generation with orval

```bash
# In Next.js project
npm install orval
npx orval --config orval.config.js
```

orval configuration example:

```javascript
module.exports = {
  'history-chatbot-api': {
    input: {
      target: 'http://localhost:8080/openapi.json',
    },
    output: {
      mode: 'split',
      target: 'src/api/generated',
      client: 'react-query',
    },
  },
}
```

## Configuration

### Search Parameters

- `VECTOR_SEARCH_LIMIT`: Maximum number of search results (1-20, default: 5)
- `VECTOR_SEARCH_THRESHOLD`: Similarity threshold (0.0-1.0, default: 0.4)

### Model Settings

- `ENHANCEMENT_MODEL`: Query enhancement model (default: gpt-4o-mini)
- `ENHANCEMENT_TEMPERATURE`: Query enhancement temperature (default: 0.1)
- `RAG_MODEL`: Answer generation model (default: gpt-4o-mini)
- `RAG_TEMPERATURE`: Answer generation temperature (default: 0.3)
- `RAG_MAX_TOKENS`: Maximum tokens for RAG response (default: 2000)

### Authentication Settings

- `ENABLE_AUTH`: Enable API authentication (default: false)
  - Set to `false` for development (no authentication)
  - Set to `true` for production (requires X-API-Key header)
- `INTERNAL_API_KEY`: Secret API key for authentication (required when `ENABLE_AUTH=true`)

### Logging Settings

- `ENVIRONMENT`: Environment (development/staging/production)
- `LOG_LEVEL`: Log level (DEBUG/INFO/WARNING/ERROR, default: INFO)
- `LOG_DESTINATION`: Log destination (local_file/stdout/syslog/cloud_logging, default: local_file)

### Processing Flow

1. **Query Enhancement**: Expand user questions with LLM
2. **Embedding Generation**: Convert enhanced query to vectors
3. **Vector Search**: Search similar documents in PostgreSQL
4. **RAG Answer Generation**: Generate answers by combining search results and queries
   - Non-streaming mode: Returns complete response at once
   - Streaming mode: Returns response chunks in real-time via SSE

## Response Formats

### Non-Streaming Response (`/api/v1/chat`)

```json
{
  "answer": "織田信長（1534年-1582年）は...",
  "search_results": [
    {
      "document": "織田信長は戦国時代の武将...",
      "title": "織田信長",
      "url": "https://ja.wikipedia.org/wiki/織田信長",
      "similarity": 0.85
    }
  ],
  "metadata": {
    "query": "Tell me about Oda Nobunaga",
    "enhanced_query": "織田信長 戦国時代 天下統一",
    "model": "gpt-4o-mini",
    "search_count": 5,
    "timestamp": "2025-10-10T12:34:56.789Z"
  }
}
```

### Streaming Response (`/api/v1/chat/stream`)

Server-Sent Events (SSE) format compatible with OpenAI API:

```
data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4o-mini","choices":[{"index":0,"delta":{"content":"織田"},"finish_reason":null}]}

data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4o-mini","choices":[{"index":0,"delta":{"content":"信長"},"finish_reason":null}]}

data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1234567890,"model":"gpt-4o-mini","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

## License

MIT License
