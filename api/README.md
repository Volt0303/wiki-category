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

### Cloud Run

```bash
# Build Docker image
docker build -t history-chatbot .

# Deploy to Cloud Run
gcloud run deploy history-chatbot \
  --image history-chatbot \
  --platform managed \
  --region asia-northeast1 \
  --set-env-vars ENVIRONMENT=production,LOG_DESTINATION=stdout
```

### Environment Variables (Production)

```bash
ENVIRONMENT=production
LOG_DESTINATION=stdout
ENABLE_AUTH=true
INTERNAL_API_KEY=your-secure-production-key

# Additional production settings
RAG_MODEL=gpt-4o-mini
ENHANCEMENT_MODEL=gpt-4o-mini
LOG_LEVEL=INFO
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
