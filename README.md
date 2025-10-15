# Wikipedia Category LLM RAG

A RAG-based chatbot system that generates accurate answers with Wikipedia article links by combining category-filtered Japanese Wikipedia articles, vector embeddings, and LLM.

## 🎯 Purpose

This project was created as a personal usage and learning experience for LLM + RAG technology, specifically to build a chatbot specialized in history topics.

**Key Achievements:**
- Collected Japanese Wikipedia articles filtered by "History" category
- Built a vector embedding database from the filtered articles
- Constructed a RAG (Retrieval-Augmented Generation) system that provides accurate historical answers with Wikipedia page links
- Integrated LLM with retrieved articles to generate contextually appropriate responses

While this implementation focuses on the history category, **the system architecture is flexible and can be adapted to other categories in different languages** (including English) by modifying the filter configuration.

## UI Image

<p align="center">
  <img src="./docs/images/history_chatbot_sample.png" alt="History Chatbot Interface" width="600">
</p>

<p align="center">
  <em>Screenshot of the history chatbot in action - providing detailed answers about ancient Scythian people with Wikipedia source references</em>
</p>

## 📁 Project Structure

This project consists of three main components:

```
wiki-category-llmrag/
├── etl/           # Wikipedia data processing pipeline
├── api/           # FastAPI backend for RAG chatbot
└── frontend/      # Next.js web interface
```

### Component Overview

| Component | Description | Documentation |
|-----------|-------------|---------------|
| **ETL** | Wikipedia download, filtering, chunking, embedding generation, and vector DB setup | [etl/README.md](./etl/README.md) |
| **API** | RAG-based chatbot API with streaming support and vector search | [api/README.md](./api/README.md) |
| **Frontend** | Next.js web UI with authentication and real-time chat interface | [frontend/README.md](./frontend/README.md) |

For detailed information about each component, please refer to their respective README files.

## 🚀 Getting Started

### Environment Overview

This project supports different database configurations for development and production:

#### ETL Processing Execution Environment
- **Execution Location**: Local development environment
- **Database Connection**: Development DB (docker-compose) or Production DB
- **Purpose**: Download, process, vectorize Wikipedia data, and load into database

⚠️ **Important**: ETL processes involve downloading and processing large amounts of data, so they should be **executed in your local environment**. By specifying a production database as the connection target in the final data loading step (`bulk_load_embeddings.py`), you can load locally processed data into the production database.

#### Application (API/Frontend) Execution Environment
- **Development**: Local environment (docker-compose + development DB)
- **Production**: Cloud services + production DB (e.g., Neon)

#### Database Configuration
- **Development DB**: PostgreSQL started by `docker-compose.yml` (for local testing)
- **Production DB**: External PostgreSQL service such as Neon (for production data storage)

### Prerequisites

- Python 3.9+
- Node.js 18+
- PostgreSQL with pgvector extension
  - **Development Environment**: PostgreSQL is automatically started by `docker-compose.yml`
  - **Production Environment**: You need to prepare an external PostgreSQL service
    - Recommended: [Neon](https://neon.com/) - Serverless Postgres with pgvector support
    - Other options: AWS RDS, Google Cloud SQL, Azure Database for PostgreSQL, Supabase, etc.
    - **Required**: pgvector extension support
- OpenAI API key
- Sufficient disk space (Wikipedia dump: 3-4GB, processed data: 10-20GB)

### Quick Start

#### 🔄 Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│ Local Environment (ETL Processing)                          │
│  1. Wikipedia Download → Filter → Extract → Chunk → Embed  │
│  2. Data Loading ─────────────────┐                         │
└───────────────────────────────────│─────────────────────────┘
                                    │
                                    ↓
                    ┌──────────────────────────┐
                    │  Production DB (Neon etc)│
                    │  - Vector embeddings     │
                    │  - Wikipedia metadata    │
                    └──────────────────────────┘
                                    ↑
                                    │ Query
                                    │
                    ┌──────────────────────────┐
                    │  Production (Cloud Run)  │
                    │  - API Server            │
                    │  - Frontend              │
                    └──────────────────────────┘
```

#### 1. ETL: Prepare Wikipedia Data (Run in Local Environment)

⚠️ **Important**: Execute ETL processing in your **local environment**. Due to large data downloads and processing requirements, it should not be run in production environments.

First, download and process Wikipedia articles to build the vector database:

```bash
cd etl

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
cp .env.db.example .env.db
# Edit .env and .env.db with your settings
# 
# 【Database Configuration】
# For development testing:
#   - Start local DB with: docker-compose up -d db
#   - Set VECTOR_DB_HOST=db (or localhost) in .env.db
# 
# For loading data into production DB:
#   - Configure production DB (e.g., Neon) connection info in .env.db
#   - Set VECTOR_DB_HOST, VECTOR_DB_PORT, VECTOR_DB_NAME, VECTOR_DB_USER, VECTOR_DB_PASSWORD
#   - ETL runs locally, but final data will be loaded into production DB

# Download Wikipedia dump (downloaded locally)
python wiki_processor.py download https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-pages-articles.xml.bz2

# Filter by category (processed locally)
python wiki_processor.py filter data/raw/jawiki-latest-pages-articles.xml.bz2 --categories "歴史"

# Extract to JSON (processed locally)
python wiki_processor.py extract data/filtered/[filtered-file].xml.bz2

# Chunk text (processed locally)
python wiki_processor.py chunk

# Generate embeddings (processed locally, uses OpenAI API)
python generate_embeddings.py

# Initialize vector database (connects to DB specified in .env.db)
python init_vector_db.py

# Load embeddings into database (loads data into DB specified in .env.db)
# ⚠️ If production DB is specified, data will be loaded into production database
python bulk_load_embeddings.py
```

#### 2. API: Start Backend Server

Launch the FastAPI backend that handles RAG operations:

```bash
cd api

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp env.db.example .env.db
# Edit .env.db with your database and OpenAI settings

# Start the API server
python main.py

or

uvicorn main:app --host 0.0.0.0 --port 8080 --reload

```

The API will be available at `http://localhost:8080`

#### 3. Frontend: Launch Web Interface

Start the Next.js frontend application:

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp env.local.example .env.local
# Edit .env.local with your API key and authentication settings

# Start development server
npm run dev
```

Access the application at `http://localhost:3000`

#### Authentication Setup

**Important:** This application uses a **simple authentication system without a database**, designed for **temporary personal use only**. You must configure authentication settings in `.env.local` to access the service:

```bash
# ===== Simple Authentication Settings =====
# This authentication is a simple authentication 
# without a database for temporary personal use.

# JWT secret key for session signing (32+ characters recommended)
AUTH_SECRET=your-super-secret-key-at-least-32-characters-long-please-change-this

# Authentication accounts (JSON array format)
AUTH_ACCOUNTS='[{"username":"admin","password":"password123"},{"username":"guest","password":"guestpass456"}]'
```

**Note:** 
- Passwords are stored in plain text in environment variables
- Suitable for personal/demo purposes only
- For production use, implement proper password hashing and database storage

## 🔧 Tech Stack

| Layer | Technologies |
|-------|-------------|
| **ETL** | Python, LangChain, OpenAI Embeddings, WikiExtractor, pgvector |
| **Backend** | FastAPI, PostgreSQL, asyncpg, OpenAI API |
| **Frontend** | Next.js 15, React, TypeScript, AI SDK, shadcn/ui |
| **Authentication** | JWT (jose), Session-based |
| **Database** | PostgreSQL with pgvector extension |

## ✨ Key Features

- **Category-based Filtering**: Extract Wikipedia articles by specific categories
- **Vector Search**: High-performance similarity search using pgvector
- **Query Enhancement**: LLM-powered query expansion for better search results
- **RAG Answer Generation**: Context-aware responses with source links
- **Streaming Support**: Real-time response streaming (OpenAI-compatible SSE)
- **Authentication**: JWT-based session management
- **Conversation History**: Context-aware multi-turn conversations
- **Responsive UI**: Modern, accessible interface with Tailwind CSS

## 📚 Documentation

For detailed documentation on each component, please refer to:

- **[etl/README.md](./etl/README.md)** - Complete guide for Wikipedia data processing, embedding generation, and vector database setup
- **[api/README.md](./api/README.md)** - API endpoints, configuration, and deployment instructions
- **[frontend/README.md](./frontend/README.md)** - Frontend setup, authentication system, and UI components
  - [frontend/AUTH_IMPLEMENTATION.md](./frontend/AUTH_IMPLEMENTATION.md) - Authentication architecture details
  - [frontend/BFF_AUTH_SETUP.md](./frontend/BFF_AUTH_SETUP.md) - Step-by-step auth setup guide
  - [frontend/TEST_SUMMARY.md](./frontend/TEST_SUMMARY.md) - Test coverage and testing strategies

## 🌐 Multilingual & Category Support

While this implementation targets Japanese Wikipedia history articles, the system architecture is **category-agnostic and language-agnostic**. You can:

- Filter articles by any Wikipedia category (科学, 文学, スポーツ, etc.)
- Use English Wikipedia (`enwiki`) or other language editions
- Combine multiple categories for broader coverage
- Adjust the ETL configuration to match your specific use case

Simply modify the `FILTER_CATEGORIES` and `WIKI_LANGUAGE` settings in the ETL configuration.

## 📄 License

MIT License
