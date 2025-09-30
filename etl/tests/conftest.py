"""Pytest configuration and shared fixtures"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def mock_config():
    """Mock configuration for testing"""
    config_values = {
        'WIKI_LANGUAGE': 'jawiki',
        'WIKI_BASE_URL': 'https://dumps.wikimedia.org',
        'DOWNLOAD_RATE_LIMIT': '1MB',
        'DOWNLOAD_TIMEOUT': 3600,
        'DOWNLOAD_RETRIES': 3,
        'DATA_DIR': './data',
        'LOG_LEVEL': 'INFO',
        'DEBUG_MODE': False,
        'WIKI_CUSTOM_URL': None,
        # チャンク設定を追加
        'CHUNK_SIZE': 500,
        'CHUNK_OVERLAP': 100,
        'CHUNK_MIN_SIZE': 50,
        'CHUNK_PARALLEL_WORKERS': 4,
    }
    
    # チャンク設定辞書
    chunk_config = {
        'chunk_size': 500,
        'chunk_overlap': 100,
        'min_size': 50,
        'parallel_workers': 4
    }
    
    with patch('src.utils.config.config') as mock_config:
        mock_config.get.side_effect = lambda key, default=None: config_values.get(key, default)
        mock_config.get_data_dir.return_value = Path('./data')
        mock_config.get_raw_data_dir.return_value = Path('./data/raw')
        mock_config.get_json_data_dir.return_value = Path('./data/json')
        mock_config.get_chunked_data_dir.return_value = Path('./data/chunked')
        mock_config.get_chunk_config.return_value = chunk_config
        mock_config.validate.return_value = None
        yield mock_config


@pytest.fixture
def sample_dump_html():
    """Sample HTML response from Wikipedia dumps page"""
    return b'''
    <html>
    <head><title>Index of /jawiki/</title></head>
    <body>
    <h1>Index of /jawiki/</h1>
    <table>
    <tr><th><a href="?C=N;O=D">Name</a></th><th><a href="?C=M;O=A">Last modified</a></th><th><a href="?C=S;O=A">Size</a></th></tr>
    <tr><td><a href="../">../</a></td><td>-</td><td>-</td></tr>
    <tr><td><a href="20241201/">20241201/</a></td><td>01-Dec-2024 10:30</td><td>-</td></tr>
    <tr><td><a href="20241115/">20241115/</a></td><td>15-Nov-2024 10:30</td><td>-</td></tr>
    <tr><td><a href="20241101/">20241101/</a></td><td>01-Nov-2024 10:30</td><td>-</td></tr>
    <tr><td><a href="latest/">latest/</a></td><td>01-Dec-2024 10:30</td><td>-</td></tr>
    </table>
    </body>
    </html>
    '''


@pytest.fixture
def sample_dump_detail_html():
    """Sample HTML response from specific dump directory"""
    return b'''
    <html>
    <head><title>Index of /jawiki/20241201/</title></head>
    <body>
    <h1>Index of /jawiki/20241201/</h1>
    <table>
    <tr><th><a href="?C=N;O=D">Name</a></th><th><a href="?C=M;O=A">Last modified</a></th><th><a href="?C=S;O=A">Size</a></th></tr>
    <tr><td><a href="../">../</a></td><td>-</td><td>-</td></tr>
    <tr><td><a href="jawiki-20241201-pages-articles.xml.bz2">jawiki-20241201-pages-articles.xml.bz2</a></td><td>01-Dec-2024 12:00</td><td>3.2G</td></tr>
    <tr><td><a href="jawiki-20241201-pages-articles1.xml.bz2">jawiki-20241201-pages-articles1.xml.bz2</a></td><td>01-Dec-2024 12:00</td><td>500M</td></tr>
    </table>
    </body>
    </html>
    '''
