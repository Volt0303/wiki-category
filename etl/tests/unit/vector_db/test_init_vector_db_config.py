"""Tests for init_vector_db configuration functionality"""

import os
import pytest
from pathlib import Path
from unittest.mock import patch, mock_open

# init_vector_db.pyから関数をインポート
import sys
sys.path.insert(0, '/app')
from init_vector_db import load_config, validate_environment, VectorDBInitError


class TestLoadConfig:
    """設定読み込み機能のテスト"""
    
    def test_load_config_with_env_file(self, tmp_path):
        """環境ファイルからの設定読み込みテスト"""
        # テスト用の.env.dbファイルを作成
        env_content = """
VECTOR_DB_HOST=test_host
VECTOR_DB_PORT=5433
VECTOR_DB_NAME=test_db
VECTOR_DB_USER=test_user
VECTOR_DB_PASSWORD=test_pass
OPENAI_API_KEY=test_key
EMBEDDING_MODEL=test-model
COLLECTION_NAME=test_collection
TABLE_PREFIX=test_prefix_
"""
        env_file = tmp_path / ".env.db"
        env_file.write_text(env_content.strip())
        
        # ファイルが存在する場合のパスを設定
        with patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.__truediv__', return_value=env_file), \
             patch('init_vector_db.load_dotenv') as mock_load_dotenv:
            
            # 環境変数をモック
            env_vars = {
                'VECTOR_DB_HOST': 'test_host',
                'VECTOR_DB_PORT': '5433',
                'VECTOR_DB_NAME': 'test_db',
                'VECTOR_DB_USER': 'test_user',
                'VECTOR_DB_PASSWORD': 'test_pass',
                'OPENAI_API_KEY': 'test_key',
                'EMBEDDING_MODEL': 'test-model',
                'COLLECTION_NAME': 'test_collection',
                'TABLE_PREFIX': 'test_prefix_'
            }
            
            with patch.dict(os.environ, env_vars, clear=True):
                config = load_config()
                
                assert config['host'] == 'test_host'
                assert config['port'] == 5433
                assert config['database'] == 'test_db'
                assert config['user'] == 'test_user'
                assert config['password'] == 'test_pass'
                assert config['openai_key'] == 'test_key'
                assert config['embedding_model'] == 'test-model'
                assert config['collection_name'] == 'test_collection'
                assert config['table_prefix'] == 'test_prefix_'
    
    def test_load_config_builds_connection_string(self):
        """個別設定から接続文字列を構築するテスト"""
        env_vars = {
            'VECTOR_DB_HOST': 'test_host',
            'VECTOR_DB_PORT': '5433',
            'VECTOR_DB_NAME': 'test_db',
            'VECTOR_DB_USER': 'test_user',
            'VECTOR_DB_PASSWORD': 'test_pass',
            'OPENAI_API_KEY': 'test_key'
        }
        
        with patch.dict(os.environ, env_vars, clear=True), \
             patch('pathlib.Path.exists', return_value=False):
            config = load_config()
            
            expected_connection = 'postgresql://test_user:test_pass@test_host:5433/test_db'
            assert config['connection'] == expected_connection
            assert config['openai_key'] == 'test_key'
    
    def test_load_config_with_defaults(self):
        """デフォルト値での設定読み込みテスト"""
        env_vars = {
            'VECTOR_DB_HOST': 'localhost',
            'VECTOR_DB_USER': 'postgres', 
            'VECTOR_DB_NAME': 'vectordb',
            'VECTOR_DB_PASSWORD': 'test_pass',
            'OPENAI_API_KEY': 'test_key'
        }
        
        with patch.dict(os.environ, env_vars, clear=True), \
             patch('pathlib.Path.exists', return_value=False):
            config = load_config()
            
            # デフォルト値の確認
            assert config['host'] == 'localhost'
            assert config['port'] == 5432
            assert config['database'] == 'vectordb'
            assert config['user'] == 'postgres'
            assert config['embedding_model'] == 'text-embedding-3-small'
            assert config['collection_name'] == 'documents'
            assert config['table_prefix'] == 'langchain_pg_'
            assert config['connection'] == 'postgresql://postgres:test_pass@localhost:5432/vectordb'
    
    def test_load_config_builds_connection_string(self):
        """個別設定から接続文字列を構築するテスト"""
        env_vars = {
            'VECTOR_DB_HOST': 'custom_host',
            'VECTOR_DB_PORT': '6543',
            'VECTOR_DB_NAME': 'custom_db',
            'VECTOR_DB_USER': 'custom_user',
            'VECTOR_DB_PASSWORD': 'custom_pass',
            'OPENAI_API_KEY': 'test_key'
        }
        
        with patch.dict(os.environ, env_vars, clear=True), \
             patch('pathlib.Path.exists', return_value=False):
            config = load_config()
            
            expected_connection = 'postgresql://custom_user:custom_pass@custom_host:6543/custom_db'
            assert config['connection'] == expected_connection
    
    def test_load_config_missing_password_raises_error(self):
        """パスワード未設定時のエラーテスト"""
        env_vars = {
            'OPENAI_API_KEY': 'test_key'
            # VECTOR_DB_PASSWORD is missing
        }
        
        with patch.dict(os.environ, env_vars, clear=True), \
             patch('pathlib.Path.exists', return_value=False):
            with pytest.raises(VectorDBInitError, match="Missing required database configuration.*password"):
                load_config()
    
    def test_load_config_no_env_file_succeeds(self):
        """環境ファイルが存在しない場合でも環境変数で設定読み込みが成功するテスト"""
        env_vars = {
            'VECTOR_DB_HOST': 'localhost',
            'VECTOR_DB_USER': 'postgres',
            'VECTOR_DB_NAME': 'vectordb',
            'VECTOR_DB_PASSWORD': 'test_pass',
            'OPENAI_API_KEY': 'test_key'
        }
        
        with patch.dict(os.environ, env_vars, clear=True), \
             patch('pathlib.Path.exists', return_value=False):
            config = load_config()
            
            assert config['host'] == 'localhost'
            assert config['user'] == 'postgres'
            assert config['database'] == 'vectordb'
            assert config['password'] == 'test_pass'
            assert config['openai_key'] == 'test_key'
            assert config['connection'] == 'postgresql://postgres:test_pass@localhost:5432/vectordb'


class TestValidateEnvironment:
    """環境変数検証機能のテスト"""
    
    def test_validate_environment_success(self):
        """正常な環境変数検証テスト"""
        config = {
            'connection': 'postgresql://user:pass@host:5432/db',
            'openai_key': 'test_key'
        }
        
        # 例外が発生しないことを確認
        try:
            validate_environment(config)
        except VectorDBInitError:
            pytest.fail("validate_environment raised VectorDBInitError unexpectedly")
    
    def test_validate_environment_missing_openai_key_only(self):
        """OpenAI APIキー未設定時のエラーテスト"""
        config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'test',
            'user': 'postgres',
            'password': 'pass',
            'connection': 'postgresql://postgres:pass@localhost:5432/test',
            'openai_key': None
        }
        
        with pytest.raises(VectorDBInitError, match="Missing required configuration.*openai_key"):
            validate_environment(config)
    
    
    def test_validate_environment_missing_multiple(self):
        """複数の必須項目未設定時のエラーテスト"""
        config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'test',
            'user': 'postgres',
            'password': 'pass',
            'connection': 'postgresql://postgres:pass@localhost:5432/test',
            'openai_key': None  # OpenAI APIキーのみチェック
        }
        
        with pytest.raises(VectorDBInitError) as exc_info:
            validate_environment(config)
        
        error_message = str(exc_info.value)
        assert "openai_key" in error_message
    
    def test_validate_environment_empty_strings(self):
        """空文字列の場合のエラーテスト"""
        config = {
            'connection': '',
            'openai_key': ''
        }
        
        with pytest.raises(VectorDBInitError, match="Missing required configuration"):
            validate_environment(config)
    
    def test_validate_environment_success_no_exception(self):
        """成功時に例外が発生しないテスト"""
        config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'test',
            'user': 'postgres',
            'password': 'pass',
            'connection': 'postgresql://postgres:pass@localhost:5432/test',
            'openai_key': 'test_key'
        }
        
        # 例外が発生しないことを確認
        try:
            validate_environment(config)
        except Exception as e:
            pytest.fail(f"validate_environment raised exception unexpectedly: {e}")


class TestConfigurationIntegration:
    """設定機能の統合テスト"""
    
    def test_full_config_workflow(self, tmp_path):
        """設定読み込みから検証まで全体のテスト"""
        # 環境ファイルの作成
        env_content = """
VECTOR_DB_HOST=integration_host
VECTOR_DB_PASSWORD=integration_pass
OPENAI_API_KEY=integration_key
EMBEDDING_MODEL=text-embedding-ada-002
"""
        env_file = tmp_path / ".env.db"
        env_file.write_text(env_content.strip())
        
        with patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.__truediv__', return_value=env_file), \
             patch('init_vector_db.load_dotenv'):
            
            env_vars = {
                'VECTOR_DB_HOST': 'integration_host',
                'VECTOR_DB_PASSWORD': 'integration_pass',
                'OPENAI_API_KEY': 'integration_key',
                'EMBEDDING_MODEL': 'text-embedding-ada-002'
            }
            
            with patch.dict(os.environ, env_vars, clear=True):
                # 設定読み込み
                config = load_config()
                
                # 検証
                validate_environment(config)
                
                # 結果確認
                assert config['host'] == 'integration_host'
                assert config['password'] == 'integration_pass'
                assert config['openai_key'] == 'integration_key'
                assert config['embedding_model'] == 'text-embedding-ada-002'
                assert 'postgresql://' in config['connection']
