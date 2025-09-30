"""Unit tests for file_scanner module"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from src.utils.file_scanner import FileScanner


class TestFileScanner:
    """FileScannerクラスのテスト"""
    
    @pytest.fixture
    def temp_json_dir(self):
        """テスト用一時ディレクトリ構造作成"""
        with tempfile.TemporaryDirectory() as temp_dir:
            json_dir = Path(temp_dir) / 'json'
            json_dir.mkdir()
            
            # AA ディレクトリ
            aa_dir = json_dir / 'AA'
            aa_dir.mkdir()
            (aa_dir / 'wiki_00').touch()
            (aa_dir / 'wiki_01').touch()
            (aa_dir / 'wiki_02').touch()
            
            # AB ディレクトリ
            ab_dir = json_dir / 'AB'
            ab_dir.mkdir()
            (ab_dir / 'wiki_00').touch()
            (ab_dir / 'wiki_01').touch()
            
            # 隠しディレクトリ（除外されるべき）
            hidden_dir = json_dir / '.hidden'
            hidden_dir.mkdir()
            
            # 通常ファイル（除外されるべき）
            (json_dir / 'readme.txt').touch()
            
            yield json_dir
    
    @pytest.fixture
    def file_scanner(self, temp_json_dir):
        """FileScannerインスタンス"""
        return FileScanner(temp_json_dir)
    
    @pytest.fixture
    def empty_scanner(self):
        """存在しないディレクトリのFileScanner"""
        return FileScanner(Path('/nonexistent/path'))
    
    def test_scan_json_directories(self, file_scanner):
        """JSONディレクトリスキャンテスト"""
        directories = file_scanner.scan_json_directories()
        
        assert len(directories) == 2
        assert 'AA' in directories
        assert 'AB' in directories
        assert '.hidden' not in directories
        assert directories == sorted(directories)  # ソート確認
    
    def test_scan_json_directories_not_exists(self, empty_scanner):
        """存在しないディレクトリのスキャンテスト"""
        with patch('src.utils.file_scanner.logger') as mock_logger:
            directories = empty_scanner.scan_json_directories()
            
            assert directories == []
            mock_logger.warning.assert_called_once()
    
    def test_get_wiki_files(self, file_scanner):
        """wiki_xxファイル取得テスト"""
        files = file_scanner.get_wiki_files('AA')
        
        assert len(files) == 3
        assert 'wiki_00' in files
        assert 'wiki_01' in files
        assert 'wiki_02' in files
        assert files == sorted(files)  # ソート確認
    
    def test_get_wiki_files_different_directory(self, file_scanner):
        """異なるディレクトリのwiki_xxファイル取得テスト"""
        files = file_scanner.get_wiki_files('AB')
        
        assert len(files) == 2
        assert 'wiki_00' in files
        assert 'wiki_01' in files
    
    def test_get_wiki_files_not_exists(self, file_scanner):
        """存在しないディレクトリのファイル取得テスト"""
        with patch('src.utils.file_scanner.logger') as mock_logger:
            files = file_scanner.get_wiki_files('nonexistent')
            
            assert files == []
            mock_logger.warning.assert_called_once()
    
    def test_get_all_file_pairs_all_directories(self, file_scanner, temp_json_dir):
        """全ディレクトリのファイルペア取得テスト"""
        file_pairs = file_scanner.get_all_file_pairs()
        
        # AA: 3ファイル + AB: 2ファイル = 5ペア
        assert len(file_pairs) == 5
        
        # 入力パスと出力パスの形式確認
        for input_path, output_path in file_pairs:
            assert input_path.exists()
            assert input_path.parent.name in ['AA', 'AB']
            assert input_path.name.startswith('wiki_')
            assert output_path.name.endswith('_chunks.jsonl')
            assert output_path.parent == temp_json_dir.parent / 'chunked'
    
    def test_get_all_file_pairs_specific_directory(self, file_scanner, temp_json_dir):
        """特定ディレクトリのファイルペア取得テスト"""
        file_pairs = file_scanner.get_all_file_pairs('AA')
        
        assert len(file_pairs) == 3
        for input_path, output_path in file_pairs:
            assert input_path.parent.name == 'AA'
            assert 'AA_wiki_' in output_path.name
    
    def test_get_all_file_pairs_invalid_directory(self, file_scanner):
        """存在しないディレクトリ指定のファイルペア取得テスト"""
        file_pairs = file_scanner.get_all_file_pairs('nonexistent')
        assert file_pairs == []
    
    def test_check_existing_outputs_no_force(self, file_scanner, temp_json_dir):
        """既存出力ファイルチェック（強制上書きなし）テスト"""
        # テスト用出力ディレクトリ作成
        chunked_dir = temp_json_dir.parent / 'chunked'
        chunked_dir.mkdir()
        
        file_pairs = file_scanner.get_all_file_pairs()
        
        # 一部の出力ファイルを作成
        existing_output = file_pairs[0][1]
        existing_output.touch()
        
        filtered_pairs = file_scanner.check_existing_outputs(file_pairs, force=False)
        
        # 既存ファイルは除外される
        assert len(filtered_pairs) == len(file_pairs) - 1
        assert file_pairs[0] not in filtered_pairs
    
    def test_check_existing_outputs_force(self, file_scanner, temp_json_dir):
        """既存出力ファイルチェック（強制上書き）テスト"""
        chunked_dir = temp_json_dir.parent / 'chunked'
        chunked_dir.mkdir()
        
        file_pairs = file_scanner.get_all_file_pairs()
        
        # 一部の出力ファイルを作成
        existing_output = file_pairs[0][1]
        existing_output.touch()
        
        filtered_pairs = file_scanner.check_existing_outputs(file_pairs, force=True)
        
        # 強制モードでは全ファイルが対象
        assert len(filtered_pairs) == len(file_pairs)
    
    def test_validate_input_files_all_valid(self, file_scanner):
        """入力ファイル検証（全て有効）テスト"""
        file_pairs = file_scanner.get_all_file_pairs()
        valid_pairs = file_scanner.validate_input_files(file_pairs)
        
        assert len(valid_pairs) == len(file_pairs)
    
    def test_validate_input_files_some_invalid(self, file_scanner, temp_json_dir):
        """入力ファイル検証（一部無効）テスト"""
        file_pairs = file_scanner.get_all_file_pairs()
        
        # 一つのファイルを削除
        invalid_file = file_pairs[0][0]
        invalid_file.unlink()
        
        with patch('src.utils.file_scanner.logger') as mock_logger:
            valid_pairs = file_scanner.validate_input_files(file_pairs)
            
            assert len(valid_pairs) == len(file_pairs) - 1
            mock_logger.error.assert_called_once()
            mock_logger.warning.assert_called_once()
    
    def test_output_filename_format(self, file_scanner):
        """出力ファイル名形式テスト"""
        file_pairs = file_scanner.get_all_file_pairs()
        
        for input_path, output_path in file_pairs:
            directory = input_path.parent.name
            wiki_file = input_path.name
            expected_name = f"{directory}_{wiki_file}_chunks.jsonl"
            
            assert output_path.name == expected_name
    
    def test_empty_directory_handling(self, temp_json_dir):
        """空ディレクトリの処理テスト"""
        # 空のディレクトリを作成
        empty_dir = temp_json_dir / 'EMPTY'
        empty_dir.mkdir()
        
        scanner = FileScanner(temp_json_dir)
        directories = scanner.scan_json_directories()
        
        # 空ディレクトリも含まれる
        assert 'EMPTY' in directories
        
        # 空ディレクトリのファイル取得
        files = scanner.get_wiki_files('EMPTY')
        assert files == []
    
    def test_non_wiki_files_ignored(self, temp_json_dir):
        """wiki_xx以外のファイルが無視されることのテスト"""
        aa_dir = temp_json_dir / 'AA'
        (aa_dir / 'other_file.txt').touch()
        (aa_dir / 'wiki_backup').touch()  # これはwiki_で始まるので含まれる
        (aa_dir / 'not_wiki_00').touch()
        (aa_dir / 'wiki_00').touch()  # 正規のwikiファイル
        
        scanner = FileScanner(temp_json_dir)
        files = scanner.get_wiki_files('AA')
        
        # wiki_で始まるファイルのみが含まれる
        assert 'other_file.txt' not in files
        assert 'not_wiki_00' not in files
        # wiki_backupはwiki_で始まるので含まれる（実装通り）
        assert 'wiki_backup' in files
        assert 'wiki_00' in files
        assert len([f for f in files if f.startswith('wiki_')]) == len(files)
