# Wikipedia Vector Database Processor

A secure tool for downloading Wikipedia Japanese data and building an embedding vector search database.

## Main Features

This tool provides a complete pipeline for processing Wikipedia data and building a vector search database:

1. **Download**: Secure download of Wikipedia dump files with domain validation
2. **Filter**: Category-based filtering of Wikipedia articles  
3. **Extract**: Convert XML to JSON format using WikiExtractor
4. **Chunk**: Text chunking using LangChain for vector database preparation
5. **Embed**: Generate embeddings using OpenAI API with parallel processing
6. **Load**: Bulk load embeddings into PostgreSQL with pgvector
7. **Search**: Vector similarity search with RAG answer generation

### Other Features

- **🔒 Security-First**: Only allows downloads from trusted Wikipedia domains
- **📊 Bandwidth Control**: Rate-limited downloads using curl
- **🔄 Resume Support**: Continuation of interrupted downloads  
- **📁 File Management**: Validation and reuse of existing files
- **📈 Progress Display**: Real-time download progress indication
- **⚙️ Configurable**: Flexible configuration via environment variables
- **🔧 LangChain Integration**: Text chunking with RecursiveCharacterTextSplitter
- **⚡ Parallel Processing**: Multi-worker processing for optimal performance
- **🤖 OpenAI Integration**: Embedding generation with text-embedding-3-small
- **🗄️ PostgreSQL + pgvector**: High-performance vector database storage
- **🔍 Vector Search**: Cosine similarity search with configurable thresholds
- **🎯 RAG Generation**: AI-powered answer generation from search results
- **📈 Query Enhancement**: LLM-based query expansion for better search results

### Execution Environment

⚠️ **Important: ETL Processing Execution Environment**

ETL processing is designed to be **executed in your local development environment**:

#### Why Execute Locally?

1. **Large Data Downloads**: Wikipedia dumps are 3-4GB in size
2. **Resource-Intensive Processing**: Filtering, extraction, and chunking are time-consuming operations
3. **OpenAI API Calls**: Generating tens of thousands of embeddings requires extended execution time
4. **Cost Efficiency**: Running in cloud environments can be expensive

#### Database Connection Target Selection

While ETL processing runs locally, you can choose **where to load the final data**:

```
┌──────────────────────────────────────────────────────┐
│ ETL Processing Executed in Local Environment        │
├──────────────────────────────────────────────────────┤
│ 1. Download (saved locally)                          │
│ 2. Filter (processed locally)                        │
│ 3. Extract (processed locally)                       │
│ 4. Chunk (processed locally)                         │
│ 5. Generate embeddings (processed locally)           │
├──────────────────────────────────────────────────────┤
│ 6. Initialize DB ────┐                               │
│ 7. Load embeddings ──┼→ 【Select DB target here】    │
└──────────────────────┘                               │
                       │                                │
        ┌──────────────┴──────────────┐                │
        ↓                              ↓                │
┌─────────────────┐      ┌─────────────────────┐      │
│ Development DB  │      │ Production DB        │      │
│ (docker-compose)│      │ (Neon, etc.)         │      │
│ - For testing   │      │ - Production data    │      │
└─────────────────┘      │ - Queried by API     │      │
                         └─────────────────────┘      │
```

#### Recommended Workflow

1. **Initial Testing**: Load data into local DB (docker-compose) to verify operation
2. **Production Deployment**: Change connection target in `.env.db` to production DB (Neon, etc.) and reload data
3. **API Deployment**: Deploy API/Frontend to production environment (connecting to the same production DB)

### Security

This tool implements strict security measures:

- **Domain Validation**: Only `dumps.wikimedia.org` and `download.wikimedia.org` are allowed
- **Protocol Restriction**: Only HTTP and HTTPS protocols are permitted
- **Attack Prevention**: Protection against domain spoofing and subdomain attacks
- **Input Validation**: Comprehensive URL validation before processing

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# For development (including tests)
pip install -r requirements-dev.txt
```

### Configuration

⚠️ **Important: Database Environment Configuration**

This system requires different database settings for development and production environments:

- **Development Environment**: PostgreSQL is automatically started by `docker-compose.yml`
  - Host: `db` (Docker internal network)
  - Configuration: Set `VECTOR_DB_HOST=db` in `.env.db`

- **Production Environment**: You need to prepare an external PostgreSQL service
  - Recommended Service: [Neon](https://neon.com/) - Serverless Postgres with pgvector support
  - Other Options: AWS RDS (enable pgvector extension), Google Cloud SQL, Supabase, etc.
  - Requirements: **pgvector extension support is mandatory**
  - Configuration: Set actual connection details in `.env.db`

The system uses two configuration files:

#### 1. Wikipedia Processing Configuration (`.env`)

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Key configuration options:

```bash
# Security Settings
ALLOWED_DOMAINS=dumps.wikimedia.org,download.wikimedia.org
STRICT_DOMAIN_CHECK=true

# Wikipedia Settings
WIKI_LANGUAGE=jawiki
WIKI_BASE_URL=https://dumps.wikimedia.org

# Download Settings
DOWNLOAD_RATE_LIMIT=1MB
DOWNLOAD_TIMEOUT=3600
DOWNLOAD_RETRIES=3

# Project Settings
DATA_DIR=./data
LOG_LEVEL=INFO
DEBUG_MODE=false

# Category Filtering Settings
FILTER_CATEGORIES=歴史
FILTER_OUTPUT_DIR=./data/filtered

# WikiExtractor Settings
EXTRACTOR_PROCESSES=4
EXTRACTOR_JSON=true
EXTRACTOR_BLOCK_SIZE=500M
EXTRACTOR_OUTPUT_DIR=./data/json
EXTRACTOR_DECODE_UNICODE=true

# Chunking Settings
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
CHUNK_MIN_SIZE=100
CHUNK_OUTPUT_DIR=./data/chunked
CHUNK_PARALLEL_WORKERS=4
```

#### 2. Vector Database Configuration (`.env.db`)

Create `.env.db` for database and AI services:

```bash
# OpenAI API Settings
OPENAI_API_KEY=your_openai_api_key_here
EMBEDDING_MODEL=text-embedding-3-small

# Query Enhancement Settings
ENHANCEMENT_MODEL=gpt-4o-mini
ENHANCEMENT_TEMPERATURE=0.1

# RAG Answer Generation Settings
RAG_MODEL=gpt-4o-mini
RAG_TEMPERATURE=0.3
RAG_MAX_TOKENS=2000

# =============================================================================
# PostgreSQL Vector Database Settings
# =============================================================================
# 
# ⚠️ ETL Execution Environment and Database Connection Target
# 
# 【ETL Execution Location】
# ETL processing (download, filter, extract, chunk, generate_embeddings) should
# always be executed in your **local environment**.
# Reason: Requires downloading and processing large amounts of data over extended periods
# 
# 【Database Connection Target】
# init_vector_db.py and bulk_load_embeddings.py will connect to the database
# specified in these settings.
# 
# Pattern 1: Testing in Development Environment
#   1. Start local DB with: docker-compose up -d db
#   2. Set VECTOR_DB_HOST=db (inside Docker) or localhost (from host)
#   3. Run ETL → Data is loaded into local DB
#   4. Start API/Frontend locally for testing
# 
# Pattern 2: Loading Data into Production DB
#   1. Create production DB (e.g., Neon)
#   2. Set VECTOR_DB_HOST=ep-xxx.us-east-2.aws.neon.tech (production DB host)
#   3. Run ETL locally → Data is loaded into production DB
#   4. Deploy API/Frontend to production (connecting to same production DB)
# 
# 💡 Recommended: Test with local DB first, then reload into production DB
# 
# =============================================================================

# Database host
# Development: 'db' (docker-compose service) or 'localhost' (host machine)
# Production: Your external PostgreSQL host (e.g., ep-xxx.us-east-2.aws.neon.tech)
VECTOR_DB_HOST=localhost

# Database port (default PostgreSQL port is 5432)
VECTOR_DB_PORT=5432

# Database name (create this database before running)
VECTOR_DB_NAME=vectordb

# Database username
VECTOR_DB_USER=postgres

# Database password
VECTOR_DB_PASSWORD=your_password_here

# Table name for vector storage (LangChain will create this)
VECTOR_DB_TABLE=langchain_pg_embedding

# Collection Settings
COLLECTION_ID=wikipedia_ja
COLLECTION_NAME=documents
TABLE_PREFIX=langchain_pg_
```

### Usage

#### ⚠️ Pre-execution Checklist

Before starting ETL processing, verify the following:

1. **Execution Environment**: This ETL processing runs in your **local environment**
2. **Database Connection Target**: Confirm which DB to connect to in `.env.db`
   - Development testing: `VECTOR_DB_HOST=db` or `localhost`
   - Production deployment: Neon or other production DB host
3. **Disk Space**: Ensure at least 20GB of free space
4. **OpenAI API Key**: Verify valid API key and sufficient credit balance

#### Overall Data Flow

```bash
# Steps 1-5: Local data processing (.env.db DB settings not used)
1. Download     → Saved to data/raw/
2. Filter       → Saved to data/filtered/
3. Extract      → Saved to data/json/
4. Chunk        → Saved to data/chunked/
5. Embed        → Saved to data/embedded/

# Steps 6-7: Connect to DB specified in .env.db
6. Init DB      → Create tables in specified DB
7. Bulk Load    → Load data into specified DB (⚠️ Choose dev/prod here)
```

#### Basic Download

```bash
# Download from specified URL
python wiki_processor.py download https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-pages-articles.xml.bz2

# Download specific date dump
python wiki_processor.py download https://dumps.wikimedia.org/jawiki/20241201/jawiki-20241201-pages-articles.xml.bz2
```

#### Options

```bash
# Change rate limit
python wiki_processor.py download https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-pages-articles.xml.bz2 --rate-limit 500KB

# Force re-download
python wiki_processor.py download https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-pages-articles.xml.bz2 --force

# Show download info only
python wiki_processor.py download https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-pages-articles.xml.bz2 --info
```

#### File Management

```bash
# List downloaded files
python wiki_processor.py list-files

# Show file details
python wiki_processor.py file-info jawiki-20241201-pages-articles.xml.bz2

# Cleanup files
python wiki_processor.py cleanup
```

#### Category Filtering

```bash
# Filter by categories (uses default categories from config)
python wiki_processor.py filter data/raw/jawiki-latest-pages-articles.xml.bz2

# Filter with custom categories
python wiki_processor.py filter data/raw/jawiki-latest-pages-articles.xml.bz2 --categories "歴史,文学,哲学"

# Show filter info only
python wiki_processor.py filter data/raw/jawiki-latest-pages-articles.xml.bz2 --info
```

#### WikiExtractor (JSON Conversion)

```bash
# Extract filtered XML to JSON (basic usage)
python wiki_processor.py extract data/filtered/jawiki-latest-pages-articles.xml_filtered_20250929_045331.xml.bz2

# Extract with custom settings
python wiki_processor.py extract input.xml.bz2 --processes 8 --block-size 1G

# Extract without JSON format
python wiki_processor.py extract input.xml.bz2 --no-json

# Extract without Unicode decoding (keep escape sequences)
python wiki_processor.py extract input.xml.bz2 --no-unicode-decode

# Show extraction info only
python wiki_processor.py extract input.xml.bz2 --info
```

#### Text Chunking (LangChain Integration)

```bash
# Chunk all JSON files using langchain text splitters
python wiki_processor.py chunk

# Chunk specific directory only
python wiki_processor.py chunk --directory AA

# Show chunking configuration and available files
python wiki_processor.py chunk --info

# Force overwrite existing chunk files
python wiki_processor.py chunk --force

# Disable parallel processing
python wiki_processor.py chunk --no-parallel

# Override chunk settings
python wiki_processor.py chunk --chunk-size 1200 --chunk-overlap 300
```

#### Embedding Generation

Generate embeddings for chunked text using OpenAI API:

```bash
# Generate embeddings for all chunked files
python generate_embeddings.py

# Process specific file only
python generate_embeddings.py --file AA_wiki_00_chunks.jsonl

# Custom batch size and parallel workers
python generate_embeddings.py --batch-size 100 --max-chunk-workers 4

# Skip existing output files
python generate_embeddings.py --skip-existing

# Show what would be processed without executing
python generate_embeddings.py --dry-run
```

#### Vector Database Setup

Initialize PostgreSQL with pgvector extension:

⚠️ **Important**: This command connects to the database specified in `.env.db`.
If production DB is specified, tables will be created in production database.

```bash
# Initialize database tables
# ⚠️ Connects to DB specified in .env.db VECTOR_DB_HOST
python init_vector_db.py

# Check configuration and connections
python init_vector_db.py --check

# Show configuration info
python init_vector_db.py --info

# Force recreate tables
python init_vector_db.py --force
```

#### Bulk Load Embeddings

Load generated embeddings into PostgreSQL:

⚠️ **Critical**: This command loads data into the database specified in `.env.db`.
If production DB is specified, locally processed data will be loaded into production database.

```bash
# Bulk load all embedding files
# ⚠️ Loads data into DB specified in .env.db VECTOR_DB_HOST
python bulk_load_embeddings.py

# Load specific file only
python bulk_load_embeddings.py --file AA_wiki_00_embedded.jsonl

# Show what would be loaded without executing
python bulk_load_embeddings.py --dry-run
```

#### Vector Search

Search the vector database with various options:

```bash
# Basic search
python search_embeddings.py "machine learning"

# Advanced search with options
python search_embeddings.py "人工知能" --limit 10 --threshold 0.7

# Enable query enhancement with LLM
python search_embeddings.py "AI" --query-enhanced --template academic

# Generate RAG answers from search results
python search_embeddings.py "深層学習とは" --rag-answer --rag-template technical

# Combined enhanced search with RAG
python search_embeddings.py "neural networks" --query-enhanced --rag-answer
```

### Advanced Features

#### Chunking Features

The chunking functionality uses LangChain v0.3 text splitters to prepare Wikipedia articles for vector database ingestion:

**Key Features:**
- **🔧 LangChain Integration**: Uses RecursiveCharacterTextSplitter for optimal text segmentation
- **📊 Smart Processing**: Automatically skips empty articles and maintains metadata
- **⚡ Parallel Processing**: Multi-worker processing for large datasets
- **🎯 Configurable**: Adjustable chunk size, overlap, and minimum size thresholds
- **📈 Progress Tracking**: Detailed statistics and logging

**Output Format:**
```json
{
  "id": "815",
  "revid": "2356171",
  "url": "https://ja.wikipedia.org/wiki?curid=815", 
  "title": "大阪近鉄バファローズ",
  "chunked_text": "チャンク化されたテキスト..."
}
```

#### Embedding Generation Features

High-performance embedding generation with OpenAI API integration:

**Key Features:**
- **🤖 OpenAI Integration**: Uses text-embedding-3-small model for high-quality embeddings
- **⚡ Batch Processing**: Processes multiple chunks in single API calls for efficiency
- **🔄 Parallel Workers**: Multi-threaded processing with configurable worker counts
- **💾 Streaming Output**: Real-time file writing to minimize memory usage
- **🔧 Error Handling**: Robust error recovery and progress tracking
- **📊 Performance Monitoring**: Detailed statistics and rate limiting

**Output Format:**
```json
{
  "record_id": "uuid-here",
  "collection_id": "wikipedia_ja",
  "embedding": [0.1, -0.2, 0.3, ...],
  "document": "チャンク化されたテキスト...",
  "metadata": {
    "id": "815",
    "revid": "2356171",
    "url": "https://ja.wikipedia.org/wiki?curid=815",
    "title": "大阪近鉄バファローズ"
  }
}
```

#### Vector Search Features

Advanced vector similarity search with AI-powered enhancements:

**Key Features:**
- **🔍 Cosine Similarity**: High-performance vector search using pgvector
- **🎯 Configurable Thresholds**: Adjustable similarity thresholds for precision control
- **📈 Query Enhancement**: LLM-based query expansion for better search results
- **🤖 RAG Generation**: AI-powered answer generation from search results
- **📝 Multiple Templates**: Academic, technical, and default response templates
- **🌐 Multilingual**: Supports both Japanese and English queries
- **⚡ Real-time Search**: Fast database queries with detailed result formatting

**Search Templates:**
- **Default**: General-purpose responses
- **Academic**: Scholarly and research-focused answers
- **Technical**: Detailed technical explanations

#### Configuration Management

```bash
# Show configuration
python wiki_processor.py config --show

# Validate configuration
python wiki_processor.py config --validate
```

### Deployment Scenarios

#### Scenario 1: Testing in Local Development Environment

```bash
# 1. Start local DB
cd /path/to/project
docker-compose up -d db

# 2. Configure ETL (local DB connection)
cd etl
cp .env.example .env
cp .env.db.example .env.db
# Edit .env.db: Set VECTOR_DB_HOST=localhost (or db if running inside Docker)

# 3. Execute ETL (in local environment)
python wiki_processor.py download [URL]
python wiki_processor.py filter data/raw/[file].xml.bz2
python wiki_processor.py extract data/filtered/[file].xml.bz2
python wiki_processor.py chunk
python generate_embeddings.py
python init_vector_db.py          # ← Creates tables in local DB
python bulk_load_embeddings.py    # ← Loads data into local DB

# 4. Start API/Frontend locally
cd ../api
python main.py  # ← Connects to local DB

cd ../frontend
npm run dev
```

#### Scenario 2: Deploying to Production Environment

```bash
# 1. Create production DB (e.g., Neon)
# - Visit https://neon.com/ and create a project
# - Obtain connection information

# 2. Configure ETL (production DB connection)
cd etl
# Edit .env.db with production DB details:
#   VECTOR_DB_HOST=ep-xxx-xxx.us-east-2.aws.neon.tech
#   VECTOR_DB_PORT=5432
#   VECTOR_DB_NAME=your_database_name
#   VECTOR_DB_USER=your_username
#   VECTOR_DB_PASSWORD=your_password

# 3. Execute ETL (runs locally, loads to production DB)
python wiki_processor.py download [URL]
python wiki_processor.py filter data/raw/[file].xml.bz2
python wiki_processor.py extract data/filtered/[file].xml.bz2
python wiki_processor.py chunk
python generate_embeddings.py
python init_vector_db.py          # ← Creates tables in production DB
python bulk_load_embeddings.py    # ← Loads data into production DB

# 4. Deploy API/Frontend to production environment
# - Deploy to Cloud Run, AWS Lambda, Vercel, etc.
# - Configure environment variables to connect to same production DB
```

#### Scenario 3: Reloading Data (Updates)

```bash
# When you already have data in production DB and want to update with new data

# 1. Process new data locally
cd etl
python wiki_processor.py download [new URL]
# ... Continue with filter, extract, chunk, embed

# 2. Connect to production DB (already configured in .env.db)
python init_vector_db.py --force  # Recreate tables
python bulk_load_embeddings.py    # Load new data

# 3. Production API/Frontend automatically uses new data
#    (No redeployment needed)
```

#### Scenario 4: Development to Production Migration

```bash
# Step 1: Test with development DB
docker-compose up -d db
cd etl
# Set VECTOR_DB_HOST=localhost in .env.db
# Run full ETL pipeline
# Test API/Frontend locally

# Step 2: Verify everything works
# Check search results, test RAG answers

# Step 3: Switch to production DB
# Update .env.db with production DB credentials
# Run only the database initialization and loading steps:
python init_vector_db.py
python bulk_load_embeddings.py  # Reuses locally processed data

# Step 4: Deploy API/Frontend to production
# No need to re-run data processing steps
```

### Directory Structure

```
/app/
├── wiki_processor.py           # Main CLI entry point
├── generate_embeddings.py      # Embedding generation CLI
├── init_vector_db.py          # Vector database initialization
├── bulk_load_embeddings.py    # Bulk loading CLI
├── search_embeddings.py       # Vector search CLI
├── src/
│   ├── cli/                   # CLI functionality
│   ├── core/                  # Core features
│   ├── utils/                 # Utilities and helpers
│   │   ├── query_enhancer.py  # LLM query enhancement
│   │   ├── rag_generator.py   # RAG answer generation
│   │   └── search_display.py  # Search result formatting
│   └── models/                # Data models
├── templates/                 # Prompt templates
│   ├── rag_prompts/          # RAG generation templates
│   └── system_prompts/       # System prompt templates
├── config/                    # Configuration files
├── data/
│   ├── raw/                   # Downloaded files
│   ├── filtered/              # Filtered XML files
│   ├── json/                  # Extracted JSON files
│   ├── chunked/               # Chunked text files (langchain)
│   └── embedded/              # Embedding vector files
├── logs/                      # Log files
└── tests/                     # Test code
    ├── unit/                  # Unit tests
    │   ├── embeddings/        # Embedding generation tests
    │   ├── vector_db/         # Vector database tests
    │   ├── search_embeddings/ # Search functionality tests
    │   ├── rag_generation/    # RAG generation tests
    │   └── bulk_loader/       # Bulk loading tests
    └── fixtures/              # Test fixtures
```

### Testing

```bash
# Run all tests
pytest

# Run specific tests
pytest tests/unit/test_downloader.py

# Run with coverage
pytest --cov=src
```

### Security Examples

#### Valid URLs (Allowed)
```bash
✅ https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-pages-articles.xml.bz2
✅ https://download.wikimedia.org/jawiki/20241201/jawiki-20241201-pages-articles.xml.bz2
✅ http://dumps.wikimedia.org/enwiki/latest/enwiki-latest-pages-articles.xml.bz2
```

#### Invalid URLs (Blocked)
```bash
❌ https://malicious.example.com/fake.xml.bz2
❌ https://evil.dumps.wikimedia.org/fake.xml.bz2
❌ https://dumps.wikimedia.org.evil.com/fake.xml.bz2
❌ ftp://dumps.wikimedia.org/test.xml.bz2
```

### Troubleshooting

#### Download Failures

1. Check network connectivity
2. Verify URL is correct (use `--info` option for validation)
3. Check disk space (3-4GB required)
4. Lower rate limit and retry
5. Ensure URL is from allowed domain

#### File Corruption

```bash
# Validate file
python wiki_processor.py file-info filename.xml.bz2

# Force re-download
python wiki_processor.py download --force
```

#### Security Errors

```bash
# Error: "Only Wikipedia dump URLs are allowed"
# Solution: Use URLs from dumps.wikimedia.org or download.wikimedia.org only

# To customize allowed domains (advanced):
# Edit ALLOWED_DOMAINS in .env file
```

#### Database Connection Issues

```bash
# Check database connection
python init_vector_db.py --check

# Install pgvector extension manually
psql -d vectordb -c "CREATE EXTENSION vector;"

# Reset database tables
python init_vector_db.py --force
```

**Production Database Setup:**

In development, `docker-compose.yml` provides PostgreSQL automatically. For production, you need an external database service.

**Recommended Service: Neon** (https://neon.com/)
- Built-in pgvector extension support
- Serverless Postgres with automatic scaling
- Free tier available for getting started

**Setup Steps:**
1. Create a Neon project at https://neon.com/
2. Obtain database connection information
3. Configure `.env.db` with production connection details:
   ```
   VECTOR_DB_HOST=ep-xxx-xxx.us-east-2.aws.neon.tech
   VECTOR_DB_PORT=5432
   VECTOR_DB_NAME=your_database_name
   VECTOR_DB_USER=your_username
   VECTOR_DB_PASSWORD=your_password
   ```
4. Enable pgvector extension (automatic in Neon)
5. Run `python init_vector_db.py` to initialize tables

**Alternative Services:**
- **AWS RDS for PostgreSQL**: Requires manual pgvector extension installation
- **Google Cloud SQL**: Check pgvector support availability
- **Azure Database for PostgreSQL**: Verify pgvector extension support
- **Supabase**: Built-in pgvector support

⚠️ **Critical Note**: ETL processing runs **locally**, but data is loaded into the database specified in `.env.db`. When `.env.db` points to production DB, your locally processed data will be loaded into production.

#### OpenAI API Issues

```bash
# Check API key configuration
python generate_embeddings.py --dry-run

# Reduce batch size for rate limits
python generate_embeddings.py --batch-size 10 --api-wait-time 1.0

# Check API quota and billing
```

#### Search Performance Issues

```bash
# Lower similarity threshold for more results
python search_embeddings.py "query" --threshold 0.5

# Check database indexes
psql -d vectordb -c "\d+ langchain_pg_embedding"

# Enable query enhancement for better matches
python search_embeddings.py "query" --query-enhanced
```


### License

MIT License.