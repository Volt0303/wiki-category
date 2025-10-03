"""
Tests for search_embeddings CLI functionality
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from typer.testing import CliRunner
import typer

from search_embeddings import search_command, main, SearchError


class TestSearchCommand:
    """search_command関数のテスト"""
    
    def setup_method(self):
        """各テストメソッドの前に実行される設定"""
        self.runner = CliRunner()
    
    @patch('search_embeddings.setup_logger')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.generate_query_embedding')
    @patch('search_embeddings.psycopg.connect')
    @patch('search_embeddings.search_similar_documents')
    @patch('search_embeddings.display_results')
    def test_search_command_success(
        self, 
        mock_display, 
        mock_search, 
        mock_connect, 
        mock_generate, 
        mock_load_config, 
        mock_setup_logger
    ):
        """正常な検索コマンドの実行"""
        
        # モックの設定
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test_key',
            'embedding_model': 'test-model',
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        mock_vector = [0.1, 0.2, 0.3]
        mock_generate.return_value = mock_vector
        
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        
        mock_results = [
            ("Document 1", "Title 1", "http://example.com/1", 0.85)
        ]
        mock_search.return_value = mock_results
        
        # テスト実行
        app = typer.Typer()
        app.command()(search_command)
        
        result = self.runner.invoke(app, ["機械学習とは何ですか？"])
        
        # 実行結果の確認
        assert result.exit_code == 0
        
        # 各関数が正しく呼ばれたか
        mock_setup_logger.assert_called_once_with("INFO")
        mock_load_config.assert_called_once()
        mock_generate.assert_called_once_with("機械学習とは何ですか？", mock_config)
        mock_connect.assert_called_once_with(
            host='localhost',
            port='5432',
            dbname='test_db',
            user='test_user',
            password='test_pass'
        )
        mock_search.assert_called_once_with(
            mock_connection, mock_vector, 'test_table', 5, 0.6
        )
        mock_display.assert_called_once_with(
            "機械学習とは何ですか？", mock_results, 0.6, 150
        )
        mock_connection.close.assert_called_once()
    
    @patch('search_embeddings.setup_logger')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.generate_query_embedding')
    @patch('search_embeddings.psycopg.connect')
    @patch('search_embeddings.search_similar_documents')
    @patch('search_embeddings.display_results')
    def test_search_command_with_options(
        self, 
        mock_display, 
        mock_search, 
        mock_connect, 
        mock_generate, 
        mock_load_config, 
        mock_setup_logger
    ):
        """オプション付きでの検索コマンド実行"""
        
        # モックの設定
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test_key',
            'embedding_model': 'test-model',
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        mock_vector = [0.1, 0.2, 0.3]
        mock_generate.return_value = mock_vector
        
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        
        mock_results = []
        mock_search.return_value = mock_results
        
        # テスト実行（オプション付き）
        app = typer.Typer()
        app.command()(search_command)
        
        result = self.runner.invoke(app, [
            "deep learning",
            "--limit", "10",
            "--threshold", "0.8",
            "--preview", "200",
            "--log-level", "DEBUG"
        ])
        
        # 実行結果の確認
        assert result.exit_code == 0
        
        # オプションが正しく渡されたか
        mock_setup_logger.assert_called_once_with("DEBUG")
        mock_search.assert_called_once_with(
            mock_connection, mock_vector, 'test_table', 10, 0.8
        )
        mock_display.assert_called_once_with(
            "deep learning", mock_results, 0.8, 200
        )
    
    @patch('search_embeddings.setup_logger')
    @patch('search_embeddings.load_config')
    def test_search_command_config_error(self, mock_load_config, mock_setup_logger):
        """設定エラーの場合"""
        
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_load_config.side_effect = SearchError("Missing OPENAI_API_KEY")
        
        app = typer.Typer()
        app.command()(search_command)
        
        result = self.runner.invoke(app, ["test query"])
        
        # エラーで終了することを確認
        assert result.exit_code == 1
        
        # エラーログが出力されたか
        mock_logger.error.assert_called_once()
        error_call = mock_logger.error.call_args[0][0]
        assert "Configuration error" in error_call
        assert "Missing OPENAI_API_KEY" in error_call
    
    @patch('search_embeddings.setup_logger')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.generate_query_embedding')
    def test_search_command_embedding_error(
        self, mock_generate, mock_load_config, mock_setup_logger
    ):
        """埋め込みベクトル生成エラーの場合"""
        
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test_key',
            'embedding_model': 'test-model',
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        mock_generate.side_effect = Exception("OpenAI API Error")
        
        app = typer.Typer()
        app.command()(search_command)
        
        result = self.runner.invoke(app, ["test query"])
        
        # エラーで終了することを確認
        assert result.exit_code == 1
        
        # エラーログが出力されたか
        mock_logger.error.assert_called_once()
        error_call = mock_logger.error.call_args[0][0]
        assert "Unexpected error" in error_call
        assert "OpenAI API Error" in error_call
    
    @patch('search_embeddings.setup_logger')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.generate_query_embedding')
    @patch('search_embeddings.psycopg.connect')
    def test_search_command_db_connection_error(
        self, mock_connect, mock_generate, mock_load_config, mock_setup_logger
    ):
        """データベース接続エラーの場合"""
        
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test_key',
            'embedding_model': 'test-model',
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        mock_vector = [0.1, 0.2, 0.3]
        mock_generate.return_value = mock_vector
        
        mock_connect.side_effect = Exception("Database connection failed")
        
        app = typer.Typer()
        app.command()(search_command)
        
        result = self.runner.invoke(app, ["test query"])
        
        # エラーで終了することを確認
        assert result.exit_code == 1
        
        # エラーログが出力されたか
        mock_logger.error.assert_called_once()
        error_call = mock_logger.error.call_args[0][0]
        assert "Unexpected error" in error_call
        assert "Database connection failed" in error_call
    
    def test_search_command_invalid_threshold(self):
        """無効な閾値の場合"""
        app = typer.Typer()
        app.command()(search_command)
        
        # 閾値が範囲外の場合
        result = self.runner.invoke(app, [
            "test query",
            "--threshold", "1.5"
        ])
        
        # エラーで終了することを確認
        assert result.exit_code != 0
        
        # エラーメッセージが含まれているか
        assert "Threshold must be between 0.0 and" in result.output
        assert "1.0" in result.output
    
    @patch('search_embeddings.setup_logger')
    @patch('search_embeddings.load_config')
    @patch('search_embeddings.generate_query_embedding')
    @patch('search_embeddings.psycopg.connect')
    @patch('search_embeddings.search_similar_documents')
    @patch('search_embeddings.display_results')
    def test_search_command_connection_cleanup(
        self, 
        mock_display, 
        mock_search, 
        mock_connect, 
        mock_generate, 
        mock_load_config, 
        mock_setup_logger
    ):
        """接続のクリーンアップが正しく行われるか"""
        
        mock_logger = Mock()
        mock_setup_logger.return_value = mock_logger
        
        mock_config = {
            'openai_key': 'test_key',
            'embedding_model': 'test-model',
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_pass',
            'table_name': 'test_table'
        }
        mock_load_config.return_value = mock_config
        
        mock_vector = [0.1, 0.2, 0.3]
        mock_generate.return_value = mock_vector
        
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        
        # 検索でエラーが発生する場合
        mock_search.side_effect = Exception("Search error")
        
        app = typer.Typer()
        app.command()(search_command)
        
        result = self.runner.invoke(app, ["test query"])
        
        # エラーで終了することを確認
        assert result.exit_code == 1
        
        # 接続がクリーンアップされたか
        mock_connection.close.assert_called_once()


class TestMain:
    """main関数のテスト"""
    
    @patch('search_embeddings.typer.run')
    def test_main_calls_typer_run(self, mock_typer_run):
        """main関数がtyper.runを呼び出すか"""
        main()
        mock_typer_run.assert_called_once_with(search_command)
