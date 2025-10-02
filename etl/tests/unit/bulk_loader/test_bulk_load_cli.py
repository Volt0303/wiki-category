"""
Tests for bulk loader CLI functionality
"""

import pytest
from unittest.mock import patch, Mock
from typer.testing import CliRunner
import typer

from bulk_load_embeddings import bulk_load_command, BulkLoadError


class TestBulkLoadCLI:
    """CLI command tests"""
    
    def setup_method(self):
        """Setup test runner"""
        self.runner = CliRunner()
        self.app = typer.Typer()
        self.app.command()(bulk_load_command)
    
    @patch('bulk_load_embeddings.load_config')
    @patch('bulk_load_embeddings.get_target_files')
    @patch('bulk_load_embeddings.count_lines')
    def test_dry_run_mode(self, mock_count_lines, mock_get_target_files, mock_load_config):
        """Test dry run mode"""
        # Setup mocks
        mock_load_config.return_value = {
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_password',
            'table_name': 'test_table'
        }
        mock_get_target_files.return_value = ['/path/to/file1.jsonl', '/path/to/file2.jsonl']
        mock_count_lines.side_effect = [100, 200]
        
        result = self.runner.invoke(self.app, ['--dry-run'])
        
        # dry-runが正常に実行されることを確認
        assert result.exit_code == 0
    
    @patch('bulk_load_embeddings.load_config')
    @patch('bulk_load_embeddings.get_target_files')
    @patch('bulk_load_embeddings.psycopg.connect')
    @patch('bulk_load_embeddings.process_files')
    def test_normal_execution(self, mock_process_files, mock_connect, mock_get_target_files, mock_load_config):
        """Test normal execution"""
        # Setup mocks
        mock_load_config.return_value = {
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_password',
            'table_name': 'test_table'
        }
        mock_get_target_files.return_value = ['/path/to/file.jsonl']
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        
        result = self.runner.invoke(self.app, [])
        
        assert result.exit_code == 0
        mock_connect.assert_called_once_with(
            host='localhost',
            port='5432',
            dbname='test_db',
            user='test_user',
            password='test_password'
        )
        mock_process_files.assert_called_once_with(mock_connection, ['/path/to/file.jsonl'], 'test_table')
        mock_connection.close.assert_called_once()
    
    @patch('bulk_load_embeddings.load_config')
    def test_configuration_error(self, mock_load_config):
        """Test configuration error handling"""
        mock_load_config.side_effect = BulkLoadError("Missing required configuration: VECTOR_DB_HOST")
        
        result = self.runner.invoke(self.app, [])
        
        assert result.exit_code == 1
        # エラーメッセージはログに出力されるため、例外が発生することを確認
    
    @patch('bulk_load_embeddings.load_config')
    @patch('bulk_load_embeddings.get_target_files')
    def test_file_not_found_error(self, mock_get_target_files, mock_load_config):
        """Test file not found error handling"""
        mock_load_config.return_value = {
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_password',
            'table_name': 'test_table'
        }
        mock_get_target_files.side_effect = FileNotFoundError("No JSONL files found in /path/to/dir")
        
        result = self.runner.invoke(self.app, [])
        
        assert result.exit_code == 1
        # エラーメッセージはログに出力されるため、例外が発生することを確認
    
    @patch('bulk_load_embeddings.load_config')
    @patch('bulk_load_embeddings.get_target_files')
    def test_custom_data_dir(self, mock_get_target_files, mock_load_config):
        """Test custom data directory"""
        mock_load_config.return_value = {
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_password',
            'table_name': 'test_table'
        }
        mock_get_target_files.return_value = []
        
        result = self.runner.invoke(self.app, ['--data-dir', '/custom/path', '--dry-run'])
        
        mock_get_target_files.assert_called_with('/custom/path', None)
    
    @patch('bulk_load_embeddings.load_config')
    @patch('bulk_load_embeddings.get_target_files')
    def test_specific_file(self, mock_get_target_files, mock_load_config):
        """Test specific file processing"""
        mock_load_config.return_value = {
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_password',
            'table_name': 'test_table'
        }
        mock_get_target_files.return_value = []
        
        result = self.runner.invoke(self.app, ['--file', 'specific.jsonl', '--dry-run'])
        
        mock_get_target_files.assert_called_with('/app/data/embedded', 'specific.jsonl')
    
    @patch('bulk_load_embeddings.load_config')
    @patch('bulk_load_embeddings.get_target_files')
    @patch('bulk_load_embeddings.psycopg.connect')
    @patch('bulk_load_embeddings.process_files')
    def test_keyboard_interrupt(self, mock_process_files, mock_connect, mock_get_target_files, mock_load_config):
        """Test keyboard interrupt handling"""
        mock_load_config.return_value = {
            'host': 'localhost',
            'port': '5432',
            'dbname': 'test_db',
            'user': 'test_user',
            'password': 'test_password',
            'table_name': 'test_table'
        }
        mock_get_target_files.return_value = ['/path/to/file.jsonl']
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        mock_process_files.side_effect = KeyboardInterrupt()
        
        result = self.runner.invoke(self.app, [])
        
        assert result.exit_code == 1
        # エラーメッセージはログに出力されるため、例外が発生することを確認
