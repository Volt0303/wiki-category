"""
Tests for bulk loader configuration
"""

import pytest
import os
from unittest.mock import patch, mock_open
from pathlib import Path

from bulk_load_embeddings import load_config, BulkLoadError


class TestLoadConfig:
    """Configuration loading tests"""
    
    def test_load_config_with_env_file(self, tmp_path):
        """Test loading config from .env.db file"""
        env_content = """
VECTOR_DB_HOST=localhost
VECTOR_DB_PORT=5432
VECTOR_DB_NAME=test_db
VECTOR_DB_USER=test_user
VECTOR_DB_PASSWORD=test_password
VECTOR_DB_TABLE=test_table
"""
        env_file = tmp_path / ".env.db"
        env_file.write_text(env_content)
        
        with patch('bulk_load_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = True
            mock_path.return_value = env_file
            
            with patch.dict(os.environ, {
                'VECTOR_DB_HOST': 'localhost',
                'VECTOR_DB_PORT': '5432',
                'VECTOR_DB_NAME': 'test_db',
                'VECTOR_DB_USER': 'test_user',
                'VECTOR_DB_PASSWORD': 'test_password',
                'VECTOR_DB_TABLE': 'test_table'
            }):
                config = load_config()
                
                assert config['host'] == 'localhost'
                assert config['port'] == '5432'
                assert config['dbname'] == 'test_db'
                assert config['user'] == 'test_user'
                assert config['password'] == 'test_password'
                assert config['table_name'] == 'test_table'
    
    def test_load_config_missing_required_field(self):
        """Test error when required field is missing"""
        with patch('bulk_load_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = False
            
            with patch.dict(os.environ, {
                'VECTOR_DB_HOST': 'localhost',
                'VECTOR_DB_NAME': 'test_db',
                'VECTOR_DB_USER': 'test_user',
                'VECTOR_DB_PASSWORD': 'test_password'
                # VECTOR_DB_TABLE is missing
            }, clear=True):
                with pytest.raises(BulkLoadError) as exc_info:
                    load_config()
                
                assert "Missing required configuration: VECTOR_DB_TABLE" in str(exc_info.value)
    
    def test_load_config_missing_host(self):
        """Test error when host is missing"""
        with patch('bulk_load_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = False
            
            with patch.dict(os.environ, {
                'VECTOR_DB_NAME': 'test_db',
                'VECTOR_DB_USER': 'test_user',
                'VECTOR_DB_PASSWORD': 'test_password',
                'VECTOR_DB_TABLE': 'test_table'
                # VECTOR_DB_HOST is missing
            }, clear=True):
                with pytest.raises(BulkLoadError) as exc_info:
                    load_config()
                
                assert "Missing required configuration: HOST" in str(exc_info.value)
    
    def test_load_config_default_port(self):
        """Test default port value"""
        with patch('bulk_load_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = False
            
            with patch.dict(os.environ, {
                'VECTOR_DB_HOST': 'localhost',
                'VECTOR_DB_NAME': 'test_db',
                'VECTOR_DB_USER': 'test_user',
                'VECTOR_DB_PASSWORD': 'test_password',
                'VECTOR_DB_TABLE': 'test_table'
                # VECTOR_DB_PORT not specified
            }, clear=True):
                config = load_config()
                
                assert config['port'] == '5432'  # default value
