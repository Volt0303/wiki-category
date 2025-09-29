# Wikipedia Vector Database Processor

A secure tool for downloading Wikipedia Japanese data and building an embedding vector search database.

## Phase 1: Wikipedia Downloader

The current version provides secure download functionality for Wikipedia Japanese dump files with domain validation.

### Features

- **🔒 Security-First**: Only allows downloads from trusted Wikipedia domains
- **📊 Bandwidth Control**: Rate-limited downloads using curl
- **🔄 Resume Support**: Continuation of interrupted downloads  
- **📁 File Management**: Validation and reuse of existing files
- **📈 Progress Display**: Real-time download progress indication
- **⚙️ Configurable**: Flexible configuration via environment variables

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
│   └── json/                  # Extracted JSON files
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

- **Phase 2**: XML parsing and category filtering
- **Phase 3**: LangChain chunking and embedding generation
- **Phase 4**: pgvector database construction
- **Phase 5**: FastAPI search server

### License

This project is released under the MIT License.