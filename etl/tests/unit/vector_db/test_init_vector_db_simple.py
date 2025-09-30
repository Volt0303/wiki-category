"""Simple tests for init_vector_db core functionality"""

import os
import pytest
from unittest.mock import patch, Mock

# init_vector_db.pyから関数をインポート
import sys
sys.path.insert(0, '/app')


class TestBasicFunctionality:
    """基本機能のテスト"""
    
    def test_imports_work(self):
        """インポートが正常に動作するかテスト"""
        try:
            from init_vector_db import VectorDBInitError, ConnectionError
            assert issubclass(ConnectionError, VectorDBInitError)
        except ImportError as e:
            pytest.fail(f"Import failed: {e}")
    
    def test_error_classes_exist(self):
        """エラークラスが存在するかテスト"""
        from init_vector_db import VectorDBInitError, ConnectionError
        
        # エラーメッセージのテスト
        init_error = VectorDBInitError("Test init error")
        conn_error = ConnectionError("Test connection error")
        
        assert str(init_error) == "Test init error"
        assert str(conn_error) == "Test connection error"
        assert isinstance(conn_error, VectorDBInitError)
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': 'localhost',
        'VECTOR_DB_USER': 'postgres',
        'VECTOR_DB_PASSWORD': 'test_pass',
        'VECTOR_DB_NAME': 'vectordb',
        'OPENAI_API_KEY': 'test_key'
    }, clear=True)
    def test_load_config_basic(self, mock_exists):
        """基本的な設定読み込みテスト"""
        from init_vector_db import load_config
        
        config = load_config()
        
        # デフォルト値の確認
        assert config['host'] == 'localhost'
        assert config['port'] == 5432
        assert config['database'] == 'vectordb'
        assert config['user'] == 'postgres'
        assert config['password'] == 'test_pass'
        assert config['openai_key'] == 'test_key'
        assert config['embedding_model'] == 'text-embedding-3-small'
        assert config['collection_name'] == 'documents'
        assert config['table_prefix'] == 'langchain_pg_'
        assert config['connection'] == 'postgresql://postgres:test_pass@localhost:5432/vectordb'
    
    def test_validate_environment_success(self):
        """環境変数検証の成功テスト"""
        from init_vector_db import validate_environment
        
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
    
    def test_validate_environment_missing_openai_key(self):
        """OpenAI APIキー未設定時のエラーテスト"""
        from init_vector_db import validate_environment, VectorDBInitError
        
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
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {}, clear=True)
    def test_load_config_missing_password_raises_error(self, mock_exists):
        """パスワード未設定時のエラーテスト"""
        from init_vector_db import load_config, VectorDBInitError
        
        with pytest.raises(VectorDBInitError, match="Missing required database configuration.*password"):
            load_config()
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': '',  # 空文字列で設定
        'VECTOR_DB_PASSWORD': 'test_pass',
        'VECTOR_DB_NAME': 'test_db',
        'VECTOR_DB_USER': 'test_user'
    }, clear=True)
    def test_load_config_missing_host_raises_error(self, mock_exists):
        """ホスト未設定時のエラーテスト"""
        from init_vector_db import load_config, VectorDBInitError
        
        with pytest.raises(VectorDBInitError, match="Missing required database configuration.*host"):
            load_config()
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': 'localhost',
        'VECTOR_DB_USER': '',  # 空文字列で設定
        'VECTOR_DB_PASSWORD': 'test_pass',
        'VECTOR_DB_NAME': 'test_db'
    }, clear=True)
    def test_load_config_missing_user_raises_error(self, mock_exists):
        """ユーザー未設定時のエラーテスト"""
        from init_vector_db import load_config, VectorDBInitError
        
        with pytest.raises(VectorDBInitError, match="Missing required database configuration.*user"):
            load_config()
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': 'localhost',
        'VECTOR_DB_NAME': '',  # 空文字列で設定
        'VECTOR_DB_PASSWORD': 'test_pass',
        'VECTOR_DB_USER': 'test_user'
    }, clear=True)
    def test_load_config_missing_database_raises_error(self, mock_exists):
        """データベース名未設定時のエラーテスト"""
        from init_vector_db import load_config, VectorDBInitError
        
        with pytest.raises(VectorDBInitError, match="Missing required database configuration.*database"):
            load_config()
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': '   ',  # 空白文字のみ
        'VECTOR_DB_PASSWORD': 'test_pass',
        'VECTOR_DB_USER': 'test_user',
        'VECTOR_DB_NAME': 'test_db'
    }, clear=True)
    def test_load_config_empty_host_raises_error(self, mock_exists):
        """空白ホスト名でのエラーテスト"""
        from init_vector_db import load_config, VectorDBInitError
        
        with pytest.raises(VectorDBInitError, match="Database host cannot be empty or whitespace"):
            load_config()
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': 'localhost',
        'VECTOR_DB_PASSWORD': 'test_pass',
        'VECTOR_DB_USER': 'test_user',
        'VECTOR_DB_NAME': '   ',  # 空白文字のみ
    }, clear=True)
    def test_load_config_empty_database_raises_error(self, mock_exists):
        """空白データベース名でのエラーテスト"""
        from init_vector_db import load_config, VectorDBInitError
        
        with pytest.raises(VectorDBInitError, match="Database name cannot be empty or whitespace"):
            load_config()
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': 'localhost',
        'VECTOR_DB_PASSWORD': 'test_pass',
        'VECTOR_DB_USER': 'test_user',
        'VECTOR_DB_NAME': 'test_db',
        'VECTOR_DB_PORT': '99999'  # 無効なポート番号
    }, clear=True)
    def test_load_config_invalid_port_raises_error(self, mock_exists):
        """無効なポート番号でのエラーテスト"""
        from init_vector_db import load_config, VectorDBInitError
        
        with pytest.raises(VectorDBInitError, match="Invalid port number: 99999"):
            load_config()
    
    def test_setup_logger_basic(self):
        """基本的なログ設定テスト"""
        from init_vector_db import setup_logger
        import logging
        
        logger = setup_logger()
        
        assert logger.name == 'init_vector_db'
        # ログレベルはbasicConfig設定によるため、実際の値をチェック
        assert logger.level >= 0
    
    def test_cli_function_exists(self):
        """CLI関数が存在するかテスト"""
        from init_vector_db import init_command, main
        import inspect
        
        # 関数が存在することを確認
        assert callable(init_command)
        assert callable(main)
        
        # 関数シグネチャの確認
        sig = inspect.signature(init_command)
        
        # 引数が存在することを確認
        assert 'info' in sig.parameters
        assert 'check' in sig.parameters
        assert 'force' in sig.parameters
        assert 'log_level' in sig.parameters


class TestConfigurationDetails:
    """設定の詳細テスト"""
    
    
    @patch('pathlib.Path.exists', return_value=False)
    @patch.dict(os.environ, {
        'VECTOR_DB_HOST': 'custom_host',
        'VECTOR_DB_PORT': '6543',
        'VECTOR_DB_NAME': 'custom_db',
        'VECTOR_DB_USER': 'custom_user',
        'VECTOR_DB_PASSWORD': 'custom_pass',
        'OPENAI_API_KEY': 'test_key',
        'EMBEDDING_MODEL': 'custom-model',
        'COLLECTION_NAME': 'custom_collection',
        'TABLE_PREFIX': 'custom_prefix_'
    }, clear=True)
    def test_custom_configuration(self, mock_exists):
        """カスタム設定のテスト"""
        from init_vector_db import load_config
        
        config = load_config()
        
        assert config['host'] == 'custom_host'
        assert config['port'] == 6543
        assert config['database'] == 'custom_db'
        assert config['user'] == 'custom_user'
        assert config['password'] == 'custom_pass'
        assert config['openai_key'] == 'test_key'
        assert config['embedding_model'] == 'custom-model'
        assert config['collection_name'] == 'custom_collection'
        assert config['table_prefix'] == 'custom_prefix_'
        
        expected_connection = 'postgresql://custom_user:custom_pass@custom_host:6543/custom_db'
        assert config['connection'] == expected_connection


class TestIntegration:
    """統合テスト"""
    
    def test_full_config_validation_workflow(self):
        """設定読み込みから検証まで全体のテスト"""
        from init_vector_db import load_config, validate_environment
        
        # 設定値をモック
        with patch('pathlib.Path.exists', return_value=False), \
             patch.dict(os.environ, {
                 'VECTOR_DB_HOST': 'integration_host',
                 'VECTOR_DB_USER': 'integration_user',
                 'VECTOR_DB_NAME': 'integration_db',
                 'VECTOR_DB_PASSWORD': 'integration_pass',
                 'OPENAI_API_KEY': 'integration_key'
             }, clear=True):
            
            # 設定読み込み
            config = load_config()
            
            # 検証
            validate_environment(config)
            
            # 結果確認
            assert config['host'] == 'integration_host'
            assert config['user'] == 'integration_user'
            assert config['database'] == 'integration_db'
            assert config['password'] == 'integration_pass'
            assert config['openai_key'] == 'integration_key'
            assert config['connection'] == 'postgresql://integration_user:integration_pass@integration_host:5432/integration_db'
    
    def test_error_handling_workflow(self):
        """エラーハンドリングワークフローのテスト"""
        from init_vector_db import load_config, validate_environment, VectorDBInitError
        
        # 設定読み込みエラー
        with patch('pathlib.Path.exists', return_value=False), \
             patch.dict(os.environ, {}, clear=True):
            
            with pytest.raises(VectorDBInitError, match="Missing required database configuration"):
                load_config()
        
        # 検証エラー
        invalid_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'test',
            'user': 'postgres',
            'password': 'pass',
            'connection': 'postgresql://postgres:pass@localhost:5432/test',
            'openai_key': None
        }
        
        with pytest.raises(VectorDBInitError, match="Missing required configuration.*openai_key"):
            validate_environment(invalid_config)
