# Wikipedia Vector Database Processor

A secure tool for downloading Wikipedia Japanese data and building an embedding vector search database.

## Main Features

This tool provides a complete pipeline for processing Wikipedia data:

1. **Download**: Secure download of Wikipedia dump files with domain validation
2. **Filter**: Category-based filtering of Wikipedia articles  
3. **Extract**: Convert XML to JSON format using WikiExtractor
4. **Chunk**: Text chunking using LangChain for vector database preparation

### Other Features

- **🔒 Security-First**: Only allows downloads from trusted Wikipedia domains
- **📊 Bandwidth Control**: Rate-limited downloads using curl
- **🔄 Resume Support**: Continuation of interrupted downloads  
- **📁 File Management**: Validation and reuse of existing files
- **📈 Progress Display**: Real-time download progress indication
- **⚙️ Configurable**: Flexible configuration via environment variables
- **🔧 LangChain Integration**: Text chunking with RecursiveCharacterTextSplitter
- **⚡ Parallel Processing**: Multi-worker processing for optimal performance(Extraction)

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

### Usage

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

### Chunking Features

The chunking functionality uses LangChain v0.3 text splitters to prepare Wikipedia articles for vector database ingestion:

#### Key Features
- **🔧 LangChain Integration**: Uses RecursiveCharacterTextSplitter for optimal text segmentation
- **📊 Smart Processing**: Automatically skips empty articles and maintains metadata
- **⚡ Parallel Processing**: Multi-worker processing for large datasets
- **🎯 Configurable**: Adjustable chunk size, overlap, and minimum size thresholds
- **📈 Progress Tracking**: Detailed statistics and logging

#### Output Format
Each chunk maintains the original article metadata:
```json
{
  "id": "815",
  "revid": "2356171",
  "url": "https://ja.wikipedia.org/wiki?curid=815", 
  "title": "大阪近鉄バファローズ",
  "chunked_text": "チャンク化されたテキスト..."
}
```

#### Processing Statistics
- **Automatic Filtering**: Empty articles are automatically skipped
- **Size Control**: Chunks below minimum size threshold are excluded
- **Overlap Management**: Configurable text overlap for context preservation
- **Performance**: ~87% processing rate with 2.5 chunks per article average

#### Configuration Management

```bash
# Show configuration
python wiki_processor.py config --show

# Validate configuration
python wiki_processor.py config --validate
```

### Directory Structure

```
/app/
├── wiki_processor.py           # Main CLI entry point
├── src/
│   ├── cli/                   # CLI functionality
│   ├── core/                  # Core features
│   ├── utils/                 # Utilities
│   └── models/                # Data models
├── data/
│   ├── raw/                   # Downloaded files
│   ├── filtered/              # Filtered XML files
│   ├── json/                  # Extracted JSON files
│   └── chunked/               # Chunked text files (langchain)
├── logs/                      # Log files
└── tests/                     # Test code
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

### Roadmap

- ✅**Phase 1**: Wikipedia Downloader
- ✅**Phase 2**: XML parsing and category filtering
- ✅**Phase 3**: LangChain chunking 
- **Phase 4**: DB setup
- **Phase 5**: Embedding generation and pgvector database construction

### License

This project is released under the MIT License.