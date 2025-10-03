"""
Integration tests for search enhancement functionality
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import tempfile
from pathlib import Path

# search_embeddings.pyの関数をテストするための統合テスト


class TestSearchEmbeddingsIntegration:
    """search_embeddings.pyの統合テスト"""
    
    @patch('search_embeddings.enhance_query_with_llm')
    @patch('search_embeddings.display_query_info')
    @patch('search_embeddings.generate_query_embedding')
    @patch('search_embeddings.psycopg.connect')
    @patch('search_embeddings.search_similar_documents')
    @patch('search_embeddings.display_results')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.setup_logger')
    def test_search_command_with_enhancement_enabled(
        self,
        mock_setup_logger,
        mock_load_config,
        mock_display_results,
        mock_search_similar_documents,
        mock_psycopg_connect,
        mock_generate_query_embedding,
        mock_display_query_info,
        mock_enhance_query_with_llm
    ):
        """クエリ拡張が有効な場合の検索コマンドテスト"""
        # モックの設定
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test-key',
            'enhancement_model': 'gpt-5-mini',
            'enhancement_temperature': 0.1,
            'dbname': 'test_db',
            'host': 'localhost',
            'port': '5432',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        mock_enhance_query_with_llm.return_value = "機械学習 アルゴリズム 深層学習"
        mock_generate_query_embedding.return_value = [0.1, 0.2, 0.3]
        
        mock_connection = Mock()
        mock_psycopg_connect.return_value = mock_connection
        
        mock_results = [
            ("記事内容1", "タイトル1", "URL1", 0.85),
            ("記事内容2", "タイトル2", "URL2", 0.75)
        ]
        mock_search_similar_documents.return_value = mock_results
        
        # search_embeddings.pyのsearch_command関数をインポートしてテスト
        from search_embeddings import search_command
        
        # 関数実行
        search_command(
            query="機械学習",
            limit=5,
            threshold=0.6,
            preview_length=150,
            log_level="INFO",
            query_enhanced=True,
            enhancement_template="default"
        )
        
        # 各関数が正しく呼ばれたかチェック
        mock_enhance_query_with_llm.assert_called_once_with(
            "機械学習", mock_config, "default", mock_logger
        )
        
        mock_display_query_info.assert_called_once_with(
            "機械学習", "機械学習 アルゴリズム 深層学習", True, "gpt-5-mini"
        )
        
        mock_generate_query_embedding.assert_called_once_with(
            "機械学習 アルゴリズム 深層学習", mock_config
        )
        
        mock_search_similar_documents.assert_called_once_with(
            mock_connection, [0.1, 0.2, 0.3], "test_table", 5, 0.6
        )
        
        mock_display_results.assert_called_once_with(
            "機械学習 アルゴリズム 深層学習", mock_results, 0.6, 150
        )
    
    @patch('search_embeddings.enhance_query_with_llm')
    @patch('search_embeddings.display_query_info')
    @patch('search_embeddings.generate_query_embedding')
    @patch('search_embeddings.psycopg.connect')
    @patch('search_embeddings.search_similar_documents')
    @patch('search_embeddings.display_results')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.setup_logger')
    def test_search_command_with_enhancement_disabled(
        self,
        mock_setup_logger,
        mock_load_config,
        mock_display_results,
        mock_search_similar_documents,
        mock_psycopg_connect,
        mock_generate_query_embedding,
        mock_display_query_info,
        mock_enhance_query_with_llm
    ):
        """クエリ拡張が無効な場合の検索コマンドテスト"""
        # モックの設定
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test-key',
            'dbname': 'test_db',
            'host': 'localhost',
            'port': '5432',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        mock_generate_query_embedding.return_value = [0.1, 0.2, 0.3]
        
        mock_connection = Mock()
        mock_psycopg_connect.return_value = mock_connection
        
        mock_results = [("記事内容", "タイトル", "URL", 0.8)]
        mock_search_similar_documents.return_value = mock_results
        
        from search_embeddings import search_command
        
        # 関数実行（拡張無効）
        search_command(
            query="機械学習",
            limit=3,
            threshold=0.7,
            preview_length=100,
            log_level="DEBUG",
            query_enhanced=False,
            enhancement_template="default"
        )
        
        # クエリ拡張関数が呼ばれないことを確認
        mock_enhance_query_with_llm.assert_not_called()
        
        # 元のクエリがそのまま使用されることを確認
        mock_display_query_info.assert_called_once_with(
            "機械学習", "機械学習", False, None
        )
        
        mock_generate_query_embedding.assert_called_once_with(
            "機械学習", mock_config  # 元のクエリが使用される
        )
        
        mock_display_results.assert_called_once_with(
            "機械学習", mock_results, 0.7, 100
        )
    
    @patch('search_embeddings.enhance_query_with_llm')
    @patch('search_embeddings.display_query_info')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.setup_logger')
    def test_search_command_enhancement_failure_fallback(
        self,
        mock_setup_logger,
        mock_load_config,
        mock_display_query_info,
        mock_enhance_query_with_llm
    ):
        """クエリ拡張失敗時のフォールバック処理テスト"""
        # モックの設定
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test-key',
            'enhancement_model': 'gpt-5-mini',
            'dbname': 'test_db',
            'host': 'localhost',
            'port': '5432',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        # クエリ拡張が元のクエリを返す（失敗時のフォールバック）
        mock_enhance_query_with_llm.return_value = "機械学習"  # 元のクエリと同じ
        
        # 他の処理をモック
        with patch('search_embeddings.generate_query_embedding') as mock_gen, \
             patch('search_embeddings.psycopg.connect') as mock_connect, \
             patch('search_embeddings.search_similar_documents') as mock_search, \
             patch('search_embeddings.display_results') as mock_display:
            
            mock_gen.return_value = [0.1, 0.2, 0.3]
            mock_connection = Mock()
            mock_connect.return_value = mock_connection
            mock_search.return_value = []
            
            from search_embeddings import search_command
            
            # 関数実行
            search_command(
                query="機械学習",
                limit=5,
                threshold=0.6,
                preview_length=150,
                log_level="INFO",
                query_enhanced=True,
                enhancement_template="default"
            )
            
            # 拡張が試行されたことを確認
            mock_enhance_query_with_llm.assert_called_once()
            
            # 元のクエリがそのまま使用されることを確認
            mock_gen.assert_called_once_with("機械学習", mock_config)


class TestConfigurationIntegration:
    """設定関連の統合テスト"""
    
    @patch('search_embeddings.os.getenv')
    @patch('search_embeddings.load_dotenv')
    @patch('search_embeddings.Path')
    def test_load_config_with_enhancement_settings(
        self,
        mock_path,
        mock_load_dotenv,
        mock_getenv
    ):
        """拡張設定を含む設定読み込みテスト"""
        # .env.dbファイルが存在する場合のモック
        mock_env_path = Mock()
        mock_env_path.exists.return_value = True
        mock_path.return_value = mock_env_path
        
        # 環境変数のモック
        env_vars = {
            'OPENAI_API_KEY': 'test-api-key',
            'EMBEDDING_MODEL': 'text-embedding-3-small',
            'ENHANCEMENT_MODEL': 'gpt-5-mini',
            'ENHANCEMENT_TEMPERATURE': '0.2',
            'VECTOR_DB_HOST': 'localhost',
            'VECTOR_DB_PORT': '5432',
            'VECTOR_DB_NAME': 'test_db',
            'VECTOR_DB_USER': 'test_user',
            'VECTOR_DB_PASSWORD': 'test_pass',
            'VECTOR_DB_TABLE': 'test_table'
        }
        
        mock_getenv.side_effect = lambda key, default=None: env_vars.get(key, default)
        
        from search_embeddings import load_config
        
        # 設定読み込み実行
        config = load_config()
        
        # 拡張設定が正しく読み込まれることを確認
        assert config['enhancement_model'] == 'gpt-5-mini'
        assert config['enhancement_temperature'] == 0.2
        assert config['embedding_model'] == 'text-embedding-3-small'
        assert config['openai_key'] == 'test-api-key'
    
    @patch('search_embeddings.os.getenv')
    @patch('search_embeddings.load_dotenv')
    @patch('search_embeddings.Path')
    def test_load_config_with_default_enhancement_values(
        self,
        mock_path,
        mock_load_dotenv,
        mock_getenv
    ):
        """拡張設定のデフォルト値テスト"""
        mock_env_path = Mock()
        mock_env_path.exists.return_value = True
        mock_path.return_value = mock_env_path
        
        # 必須設定のみ設定、拡張設定は未設定
        env_vars = {
            'OPENAI_API_KEY': 'test-api-key',
            'VECTOR_DB_HOST': 'localhost',
            'VECTOR_DB_NAME': 'test_db',
            'VECTOR_DB_USER': 'test_user',
            'VECTOR_DB_PASSWORD': 'test_pass',
            'VECTOR_DB_TABLE': 'test_table'
        }
        
        mock_getenv.side_effect = lambda key, default=None: env_vars.get(key, default)
        
        from search_embeddings import load_config
        
        config = load_config()
        
        # デフォルト値が設定されることを確認
        assert config['enhancement_model'] == 'gpt-5-mini'  # デフォルト値
        assert config['enhancement_temperature'] == 0.1  # デフォルト値
        assert config['embedding_model'] == 'text-embedding-3-small'  # デフォルト値


class TestErrorHandlingIntegration:
    """エラーハンドリングの統合テスト"""
    
    @patch('search_embeddings.enhance_query_with_llm')
    @patch('search_embeddings.display_query_info')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.setup_logger')
    def test_search_command_with_missing_config(
        self,
        mock_setup_logger,
        mock_load_config,
        mock_display_query_info,
        mock_enhance_query_with_llm
    ):
        """必須設定が不足している場合のエラーハンドリングテスト"""
        from search_embeddings import SearchError
        import typer
        
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        # 必須設定が不足している設定
        mock_load_config.side_effect = SearchError("Missing required configuration: OPENAI_API_KEY")
        
        from search_embeddings import search_command
        
        # SearchErrorが発生してtyper.Exit(1)が呼ばれることを確認
        with pytest.raises(typer.Exit) as exc_info:
            search_command(
                query="test",
                limit=5,
                threshold=0.6,
                preview_length=150,
                log_level="INFO",
                query_enhanced=True,
                enhancement_template="default"
            )
        
        assert exc_info.value.exit_code == 1
        
        # エラーログが出力されることを確認
        mock_logger.error.assert_called_once()
        error_message = mock_logger.error.call_args[0][0]
        assert "Configuration error" in error_message
