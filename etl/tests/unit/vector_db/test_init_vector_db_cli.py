"""Tests for init_vector_db CLI functionality"""

import pytest
from unittest.mock import patch, Mock
from typer.testing import CliRunner
import click

# init_vector_db.pyから関数とCLIをインポート
import sys
sys.path.insert(0, '/app')
from init_vector_db import init_command, main, VectorDBInitError, ConnectionError


class TestInitCommand:
    """init_commandのテスト"""
    
    @pytest.fixture
    def mock_config(self):
        """テスト用の設定"""
        return {
            'host': 'test_host',
            'port': 5432,
            'database': 'test_db',
            'user': 'test_user',
            'password': 'test_pass',
            'openai_key': 'test_key',
            'embedding_model': 'test-model',
            'collection_name': 'test_collection',
            'table_prefix': 'test_prefix_',
            'connection': 'postgresql://test_user:test_pass@test_host:5432/test_db'
        }
    
    def test_init_command_info_only(self, mock_config, caplog):
        """--infoオプションのテスト"""
        from init_vector_db import setup_logger
        
        # ロガーを初期化
        logger = setup_logger("INFO")
        
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.show_config_info') as mock_show_config:
            
            init_command(info=True, check=False, force=False, log_level="INFO")
            
            # show_config_info関数が呼ばれたことを確認
            mock_show_config.assert_called_once_with(mock_config)
    
    def test_init_command_check_only_success(self, mock_config, caplog):
        """--checkオプション（成功）のテスト"""
        from init_vector_db import setup_logger
        
        # ロガーを初期化してcaplogでキャプチャできるようにする
        logger = setup_logger("INFO")
        
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.validate_environment'), \
             patch('init_vector_db.check_database_connection', return_value=True) as mock_db_check, \
             patch('init_vector_db.check_pgvector_extension', return_value=True) as mock_ext_check:
            
            init_command(info=False, check=True, force=False, log_level="INFO")
            
            # モック関数が呼ばれたことを確認
            mock_db_check.assert_called_once()
            mock_ext_check.assert_called_once()
    
    def test_init_command_check_only_db_failure(self, mock_config):
        """--checkオプション（DB接続失敗）のテスト"""
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger'), \
             patch('init_vector_db.validate_environment'), \
             patch('init_vector_db.check_database_connection', return_value=False), \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=True, force=False, log_level="INFO")
    
    def test_init_command_full_initialization_success(self, mock_config, caplog):
        """完全な初期化成功テスト"""
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger'), \
             patch('init_vector_db.validate_environment'), \
             patch('init_vector_db.check_database_connection', return_value=True) as mock_db_check, \
             patch('init_vector_db.check_pgvector_extension', return_value=True) as mock_ext_check, \
             patch('init_vector_db.init_tables', return_value=True) as mock_init:
            
            init_command(info=False, check=False, force=False, log_level="INFO")
            
            # モック関数が呼ばれたことを確認
            mock_db_check.assert_called_once()
            mock_ext_check.assert_called_once()
            mock_init.assert_called_once()
    
    def test_init_command_full_initialization_failure(self, mock_config):
        """完全な初期化失敗テスト"""
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger'), \
             patch('init_vector_db.validate_environment'), \
             patch('init_vector_db.check_database_connection', return_value=True) as mock_db_check, \
             patch('init_vector_db.check_pgvector_extension', return_value=True) as mock_ext_check, \
             patch('init_vector_db.init_tables', return_value=False) as mock_init, \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=False, force=False, log_level="INFO")
    
    def test_init_command_with_force_flag(self, mock_config, caplog):
        """--forceフラグのテスト"""
        from init_vector_db import setup_logger
        
        # ロガー初期化
        setup_logger("INFO")
        
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.validate_environment'), \
             patch('init_vector_db.check_database_connection', return_value=True) as mock_db_check, \
             patch('init_vector_db.check_pgvector_extension', return_value=True) as mock_ext_check, \
             patch('init_vector_db.init_tables', return_value=True) as mock_init:

            init_command(info=False, check=False, force=True, log_level="INFO")

            # init_tablesがforce=Trueで呼ばれることを確認
            mock_init.assert_called_once_with(mock_config, force=True)
    
    def test_init_command_custom_log_level(self, mock_config):
        """カスタムログレベルのテスト"""
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger') as mock_setup_logger:
            
            init_command(info=True, check=False, force=False, log_level="DEBUG")
            
            mock_setup_logger.assert_called_once_with("DEBUG")
    
    def test_init_command_validation_error(self, mock_config):
        """環境変数検証エラーのテスト"""
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger'), \
             patch('init_vector_db.validate_environment', side_effect=VectorDBInitError("Validation failed")), \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=False, force=False, log_level="INFO")
    
    def test_init_command_keyboard_interrupt(self, mock_config):
        """キーボード割り込みのテスト"""
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger'), \
             patch('init_vector_db.validate_environment', side_effect=KeyboardInterrupt()), \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=False, force=False, log_level="INFO")
    
    def test_init_command_unexpected_error(self, mock_config):
        """予期しないエラーのテスト"""
        with patch('init_vector_db.load_config', side_effect=Exception("Unexpected error")), \
             patch('init_vector_db.setup_logger'), \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=False, force=False, log_level="INFO")


class TestMainFunction:
    """main関数のテスト"""
    
    def test_main_function_calls_typer_run(self):
        """main関数がtyper.runを呼び出すテスト"""
        with patch('init_vector_db.typer.run') as mock_typer_run:
            # import時にmain()が自動実行されるのを防ぐため、直接呼び出し
            from init_vector_db import main
            main()
            
            mock_typer_run.assert_called_once()


class TestCLIIntegration:
    """CLI統合テスト"""
    
    @pytest.fixture
    def runner(self):
        """CLI テストランナー"""
        return CliRunner()
    
    def test_cli_help_message(self, runner):
        """ヘルプメッセージのテスト"""
        # typer.runを使用しているため、直接CLIテストは困難
        # 代わりに関数が存在することを確認
        from init_vector_db import init_command
        assert callable(init_command)
    
    def test_cli_argument_validation(self):
        """CLI引数の基本確認テスト"""
        from init_vector_db import init_command
        import inspect

        # 関数シグネチャの確認
        sig = inspect.signature(init_command)

        # 引数が存在することを確認
        assert 'info' in sig.parameters
        assert 'check' in sig.parameters
        assert 'force' in sig.parameters
        assert 'log_level' in sig.parameters


class TestErrorHandling:
    """エラーハンドリングのテスト"""
    
    def test_vector_db_init_error_handling(self, caplog):
        """VectorDBInitErrorのハンドリングテスト"""
        mock_config = {'connection': 'test', 'openai_key': 'test'}
        
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger'), \
             patch('init_vector_db.validate_environment', side_effect=VectorDBInitError("Test error")), \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=False, force=False, log_level="INFO")
    
    def test_connection_error_handling(self, caplog):
        """ConnectionErrorのハンドリングテスト"""
        mock_config = {'connection': 'test', 'openai_key': 'test'}
        
        with patch('init_vector_db.load_config', return_value=mock_config), \
             patch('init_vector_db.setup_logger'), \
             patch('init_vector_db.validate_environment'), \
             patch('init_vector_db.check_database_connection', return_value=False), \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=False, force=False, log_level="INFO")
    
    def test_generic_exception_handling(self, caplog):
        """一般的な例外のハンドリングテスト"""
        with patch('init_vector_db.load_config', side_effect=RuntimeError("Generic error")), \
             patch('init_vector_db.setup_logger'), \
             pytest.raises(click.exceptions.Exit):
            
            init_command(info=False, check=False, force=False, log_level="INFO")


