"""
Tests for search_embeddings configuration functions
"""

import os
import pytest
from pathlib import Path
from unittest.mock import patch, mock_open

from search_embeddings import load_config, validate_threshold, SearchError


class TestLoadConfig:
    """設定読み込み機能のテスト"""
    
    def test_load_config_with_env_db_file(self, tmp_path):
        """env.dbファイルが存在する場合の設定読み込み"""
        # テスト用.env.dbファイル作成
        env_file = tmp_path / ".env.db"
        env_file.write_text("""
OPENAI_API_KEY=test_openai_key
EMBEDDING_MODEL=test-embedding-model
VECTOR_DB_HOST=test_host
VECTOR_DB_PORT=5433
VECTOR_DB_NAME=test_db
VECTOR_DB_USER=test_user
VECTOR_DB_PASSWORD=test_password
VECTOR_DB_TABLE=test_table
        """.strip())
        
        with patch('search_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = True
            with patch('search_embeddings.load_dotenv') as mock_load_dotenv:
                with patch.dict(os.environ, {
                    'OPENAI_API_KEY': 'test_openai_key',
                    'EMBEDDING_MODEL': 'test-embedding-model',
                    'VECTOR_DB_HOST': 'test_host',
                    'VECTOR_DB_PORT': '5433',
                    'VECTOR_DB_NAME': 'test_db',
                    'VECTOR_DB_USER': 'test_user',
                    'VECTOR_DB_PASSWORD': 'test_password',
                    'VECTOR_DB_TABLE': 'test_table'
                }):
                    config = load_config()
                    
                    assert config['openai_key'] == 'test_openai_key'
                    assert config['embedding_model'] == 'test-embedding-model'
                    assert config['host'] == 'test_host'
                    assert config['port'] == '5433'
                    assert config['dbname'] == 'test_db'
                    assert config['user'] == 'test_user'
                    assert config['password'] == 'test_password'
                    assert config['table_name'] == 'test_table'
                    
                    mock_load_dotenv.assert_called_once()
    
    def test_load_config_without_env_db_file(self):
        """env.dbファイルが存在しない場合の設定読み込み"""
        with patch('search_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = False
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'env_openai_key',
                'EMBEDDING_MODEL': 'env-embedding-model',
                'VECTOR_DB_HOST': 'env_host',
                'VECTOR_DB_PORT': '5434',
                'VECTOR_DB_NAME': 'env_db',
                'VECTOR_DB_USER': 'env_user',
                'VECTOR_DB_PASSWORD': 'env_password',
                'VECTOR_DB_TABLE': 'env_table'
            }):
                config = load_config()
                
                assert config['openai_key'] == 'env_openai_key'
                assert config['embedding_model'] == 'env-embedding-model'
                assert config['host'] == 'env_host'
                assert config['port'] == '5434'
                assert config['dbname'] == 'env_db'
                assert config['user'] == 'env_user'
                assert config['password'] == 'env_password'
                assert config['table_name'] == 'env_table'
    
    def test_load_config_default_embedding_model(self):
        """EMBEDDING_MODELが未設定の場合のデフォルト値"""
        with patch('search_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = False
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test_key',
                'VECTOR_DB_HOST': 'test_host',
                'VECTOR_DB_NAME': 'test_db',
                'VECTOR_DB_USER': 'test_user',
                'VECTOR_DB_PASSWORD': 'test_password',
                'VECTOR_DB_TABLE': 'test_table'
            }, clear=True):
                config = load_config()
                assert config['embedding_model'] == 'text-embedding-3-small'
    
    def test_load_config_default_port(self):
        """VECTOR_DB_PORTが未設定の場合のデフォルト値"""
        with patch('search_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = False
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test_key',
                'VECTOR_DB_HOST': 'test_host',
                'VECTOR_DB_NAME': 'test_db',
                'VECTOR_DB_USER': 'test_user',
                'VECTOR_DB_PASSWORD': 'test_password',
                'VECTOR_DB_TABLE': 'test_table'
            }, clear=True):
                config = load_config()
                assert config['port'] == '5432'
    
    @pytest.mark.parametrize("missing_key,expected_error", [
        ('OPENAI_API_KEY', 'OPENAI_API_KEY'),
        ('VECTOR_DB_HOST', 'VECTOR_DB_HOST'),
        ('VECTOR_DB_NAME', 'VECTOR_DB_NAME'),
        ('VECTOR_DB_USER', 'VECTOR_DB_USER'),
        ('VECTOR_DB_PASSWORD', 'VECTOR_DB_PASSWORD'),
        ('VECTOR_DB_TABLE', 'VECTOR_DB_TABLE'),
    ])
    def test_load_config_missing_required_keys(self, missing_key, expected_error):
        """必須設定が不足している場合のエラー"""
        base_env = {
            'OPENAI_API_KEY': 'test_key',
            'VECTOR_DB_HOST': 'test_host',
            'VECTOR_DB_NAME': 'test_db',
            'VECTOR_DB_USER': 'test_user',
            'VECTOR_DB_PASSWORD': 'test_password',
            'VECTOR_DB_TABLE': 'test_table'
        }
        
        # 指定されたキーを削除
        test_env = {k: v for k, v in base_env.items() if k != missing_key}
        
        with patch('search_embeddings.Path') as mock_path:
            mock_path.return_value.exists.return_value = False
            with patch.dict(os.environ, test_env, clear=True):
                with pytest.raises(SearchError) as exc_info:
                    load_config()
                
                assert expected_error in str(exc_info.value)


class TestValidateThreshold:
    """閾値バリデーション機能のテスト"""
    
    @pytest.mark.parametrize("valid_threshold", [
        0.0, 0.1, 0.5, 0.6, 0.9, 1.0
    ])
    def test_validate_threshold_valid_values(self, valid_threshold):
        """有効な閾値の場合"""
        result = validate_threshold(valid_threshold)
        assert result == valid_threshold
    
    @pytest.mark.parametrize("invalid_threshold", [
        -0.1, -1.0, 1.1, 2.0, 10.0
    ])
    def test_validate_threshold_invalid_values(self, invalid_threshold):
        """無効な閾値の場合"""
        with pytest.raises(Exception) as exc_info:  # typer.BadParameterまたは類似のエラー
            validate_threshold(invalid_threshold)
        assert "Threshold must be between 0.0 and 1.0" in str(exc_info.value)
    
    def test_validate_threshold_boundary_values(self):
        """境界値のテスト"""
        # 下限
        assert validate_threshold(0.0) == 0.0
        # 上限
        assert validate_threshold(1.0) == 1.0
        # 境界外
        with pytest.raises(Exception) as exc_info:
            validate_threshold(-0.001)
        assert "Threshold must be between 0.0 and 1.0" in str(exc_info.value)
        with pytest.raises(Exception) as exc_info:
            validate_threshold(1.001)
        assert "Threshold must be between 0.0 and 1.0" in str(exc_info.value)
