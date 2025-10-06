# History Chatbot API

A RAG-based chatbot API specialized for Japanese Wikipedia history category

## Overview

This API generates answers to users' history-related questions using RAG (Retrieval-Augmented Generation) methodology, targeting articles from the Japanese Wikipedia history category.

### Key Features

- **Query Enhancement**: Expand user questions with related keywords using LLM
- **Vector Search**: High-speed similarity search using PostgreSQL + pgvector
- **RAG Answer Generation**: Generate answers by combining search results and queries with LLM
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
VECTOR_DB_TABLE=langchain_pg_embedding

# OpenAI API
OPENAI_API_KEY=sk-your_api_key_here

# Model settings
ENHANCEMENT_MODEL=gpt-5-mini
RAG_MODEL=gpt-5-mini

# Search settings
VECTOR_SEARCH_LIMIT=5
VECTOR_SEARCH_THRESHOLD=0.4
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

## API Endpoints

- `POST /api/v1/chat` - Chat with the bot
- `GET /api/v1/health` - Health check
- `GET /api/v1/info` - Service information
- `POST /api/v1/cache/clear` - Clear cache (admin)
- `GET /docs` - Swagger UI
- `GET /openapi.json` - OpenAPI specification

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
CLOUD_PROVIDER=gcp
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
- `RAG_MODEL`: Answer generation model (default: gpt-4o-mini)
- `ENHANCEMENT_TEMPERATURE`: Query enhancement temperature (default: 0.1)
- `RAG_TEMPERATURE`: Answer generation temperature (default: 0.3)

### Logging Settings

- `ENVIRONMENT`: Environment (development/staging/production)
- `LOG_LEVEL`: Log level (DEBUG/INFO/WARNING/ERROR)
- `LOG_DESTINATION`: Log destination (local_file/stdout/syslog/cloud_logging)

### Processing Flow

1. **Query Enhancement**: Expand user questions with LLM
2. **Embedding Generation**: Convert enhanced query to vectors
3. **Vector Search**: Search similar documents in PostgreSQL
4. **RAG Answer Generation**: Generate answers by combining search results and queries

## License

MIT License
