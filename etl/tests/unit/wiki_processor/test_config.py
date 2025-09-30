"""Tests for configuration management"""

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open

from src.utils.config import Config


class TestConfig:
    """Test configuration management"""
    
    def test_default_config(self):
        """Test default configuration values"""
        with patch.dict(os.environ, {}, clear=True):
            with patch('src.utils.config.load_dotenv'):
                config = Config()
                
                assert config.get('WIKI_LANGUAGE') == 'jawiki'
                assert config.get('WIKI_BASE_URL') == 'https://dumps.wikimedia.org'
                assert config.get('ALLOWED_DOMAINS') == 'dumps.wikimedia.org,download.wikimedia.org'
                assert config.get('STRICT_DOMAIN_CHECK') is True
                assert config.get('DOWNLOAD_RATE_LIMIT') == '1MB'
                assert config.get('DOWNLOAD_TIMEOUT') == 3600
                assert config.get('DOWNLOAD_RETRIES') == 3
                assert config.get('DATA_DIR') == './data'
                assert config.get('LOG_LEVEL') == 'INFO'
                assert config.get('DEBUG_MODE') is False
    
    def test_environment_variable_override(self):
        """Test environment variable override"""
        with patch.dict(os.environ, {
            'WIKI_LANGUAGE': 'enwiki',
            'DOWNLOAD_RATE_LIMIT': '2MB',
            'DEBUG_MODE': 'true',
            'ALLOWED_DOMAINS': 'custom.wikimedia.org',
            'STRICT_DOMAIN_CHECK': 'false'
        }):
            with patch('src.utils.config.load_dotenv'):
                config = Config()
                
                assert config.get('WIKI_LANGUAGE') == 'enwiki'
                assert config.get('DOWNLOAD_RATE_LIMIT') == '2MB'
                assert config.get('DEBUG_MODE') is True
                assert config.get('ALLOWED_DOMAINS') == 'custom.wikimedia.org'
                assert config.get('STRICT_DOMAIN_CHECK') is False
    
    def test_get_data_dir(self):
        """Test data directory path handling"""
        with patch.dict(os.environ, {'DATA_DIR': '/tmp/test_data'}):
            with patch('src.utils.config.load_dotenv'):
                config = Config()
                
                data_dir = config.get_data_dir()
                assert isinstance(data_dir, Path)
                assert str(data_dir) == '/tmp/test_data'
    
    def test_get_raw_data_dir(self):
        """Test raw data directory path"""
        with patch.dict(os.environ, {}):
            with patch('src.utils.config.load_dotenv'):
                config = Config()
                
                raw_dir = config.get_raw_data_dir()
                assert isinstance(raw_dir, Path)
                assert raw_dir.name == 'raw'
    
    def test_validate_creates_directories(self):
        """Test that validate creates necessary directories"""
        with tempfile.TemporaryDirectory() as temp_dir:
            test_data_dir = Path(temp_dir) / 'test_data'
            
            with patch.dict(os.environ, {'DATA_DIR': str(test_data_dir)}):
                with patch('src.utils.config.load_dotenv'):
                    config = Config()
                    
                    # ディレクトリが存在しないことを確認
                    assert not test_data_dir.exists()
                    
                    # validate実行
                    result = config.validate()
                    
                    assert result is True
                    assert test_data_dir.exists()
                    assert (test_data_dir / 'raw').exists()
    
    def test_get_with_default(self):
        """Test get method with default value"""
        with patch('src.utils.config.load_dotenv'):
            config = Config()
            
            # 存在しないキーのデフォルト値
            assert config.get('NON_EXISTENT_KEY', 'default') == 'default'
            assert config.get('NON_EXISTENT_KEY') is None
            
            # 存在するキー
            assert config.get('WIKI_LANGUAGE', 'default') == 'jawiki'
