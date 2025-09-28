"""Tests for file manager functionality"""

import pytest
import tempfile
import bz2
from pathlib import Path
from unittest.mock import patch, Mock

from src.utils.file_manager import FileManager


class TestFileManager:
    """Test file manager functionality"""
    
    @pytest.fixture
    def file_manager_with_temp_dir(self):
        """Create file manager with properly injected temporary directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            raw_path = temp_path / 'raw'
            
            # FileManagerを初期化する前にconfigをモック
            with patch('src.utils.file_manager.config') as mock_config:
                mock_config.get_data_dir.return_value = temp_path
                mock_config.get_raw_data_dir.return_value = raw_path
                mock_config.get.return_value = str(temp_path)
                
                file_manager = FileManager()
                # モック後に実際のパスを設定
                file_manager.data_dir = temp_path
                file_manager.raw_dir = raw_path
                
                yield file_manager, temp_path, raw_path
    
    def test_get_file_info_existing_file(self, file_manager_with_temp_dir):
        """Test file info for existing file"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        # テストファイル作成
        raw_dir.mkdir(parents=True, exist_ok=True)
        test_file = raw_dir / 'test.txt'
        test_file.write_text('test content')
        
        file_info = file_manager.get_file_info(test_file)
        
        assert file_info is not None
        assert file_info['name'] == 'test.txt'
        assert file_info['size'] == 12  # 'test content' length
        assert file_info['exists'] is True
        assert file_info['readable'] is True
        assert 'modified' in file_info
    
    def test_get_file_info_non_existent(self, file_manager_with_temp_dir):
        """Test file info for non-existent file"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        non_existent = temp_path / 'non_existent.txt'
        file_info = file_manager.get_file_info(non_existent)
        
        assert file_info is None
    
    def test_check_bz2_validity_valid(self, file_manager_with_temp_dir):
        """Test bz2 file validity check for valid file"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        # 有効なbz2ファイル作成
        raw_dir.mkdir(parents=True, exist_ok=True)
        test_file = raw_dir / 'test.bz2'
        
        with bz2.open(test_file, 'wt', encoding='utf-8') as f:
            f.write('test content for bz2 file')
        
        file_info = file_manager.get_file_info(test_file)
        
        assert file_info is not None
        assert file_info['is_valid_bz2'] is True
    
    def test_check_bz2_validity_invalid(self, file_manager_with_temp_dir):
        """Test bz2 file validity check for invalid file"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        # 無効なbz2ファイル作成（普通のテキストファイル）
        raw_dir.mkdir(parents=True, exist_ok=True)
        test_file = raw_dir / 'invalid.bz2'
        test_file.write_text('this is not a bz2 file')
        
        file_info = file_manager.get_file_info(test_file)
        
        assert file_info is not None
        assert file_info['is_valid_bz2'] is False
    
    def test_find_existing_files(self, file_manager_with_temp_dir):
        """Test finding existing files with pattern"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        raw_dir.mkdir(parents=True, exist_ok=True)
        
        # テストファイル作成
        (raw_dir / 'test1.xml.bz2').write_text('test')
        (raw_dir / 'test2.xml.bz2').write_text('test')
        (raw_dir / 'other.txt').write_text('test')
        
        xml_files = file_manager.find_existing_files('*.xml.bz2')
        
        assert len(xml_files) == 2
        assert all(f.suffix == '.bz2' for f in xml_files)
        assert all(f.name.endswith('.xml.bz2') for f in xml_files)
    
    def test_suggest_filename_from_url(self, file_manager_with_temp_dir):
        """Test filename suggestion from URL"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        url = "https://dumps.wikimedia.org/jawiki/20241201/jawiki-20241201-pages-articles.xml.bz2"
        filename = file_manager.suggest_filename(url)
        
        assert filename == "jawiki-20241201-pages-articles.xml.bz2"
    
    def test_suggest_filename_no_filename_in_url(self, file_manager_with_temp_dir):
        """Test filename suggestion when URL has no clear filename"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        url = "https://example.com/"
        filename = file_manager.suggest_filename(url)
        
        assert filename == "downloaded_file.bz2"
    
    def test_get_download_path(self, file_manager_with_temp_dir):
        """Test download path generation"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        download_path = file_manager.get_download_path("test.xml.bz2")
        expected_path = raw_dir / 'test.xml.bz2'
        
        assert download_path == expected_path
    
    def test_check_file_exists(self, file_manager_with_temp_dir):
        """Test file existence check"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        # ファイル作成
        raw_dir.mkdir(parents=True, exist_ok=True)
        test_file = raw_dir / 'existing.xml.bz2'
        test_file.write_text('test')
        
        assert file_manager.check_file_exists('existing.xml.bz2') is True
        assert file_manager.check_file_exists('non_existing.xml.bz2') is False
    
    def test_move_partial_to_final(self, file_manager_with_temp_dir):
        """Test moving partial file to final location"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        raw_dir.mkdir(parents=True, exist_ok=True)
        
        # パーシャルファイル作成
        partial_file = raw_dir / 'test.xml.bz2.partial'
        partial_file.write_text('partial content')
        
        # 移動実行
        result = file_manager.move_partial_to_final('test.xml.bz2')
        
        assert result is True
        assert not partial_file.exists()
        assert (raw_dir / 'test.xml.bz2').exists()
        assert (raw_dir / 'test.xml.bz2').read_text() == 'partial content'
    
    def test_cleanup_partial_files(self, file_manager_with_temp_dir):
        """Test cleanup of partial files"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        raw_dir.mkdir(parents=True, exist_ok=True)
        
        # パーシャルファイル作成
        partial1 = raw_dir / 'test1.xml.bz2.partial'
        partial2 = raw_dir / 'test2.xml.bz2.partial'
        normal_file = raw_dir / 'normal.xml.bz2'
        
        partial1.write_text('partial1')
        partial2.write_text('partial2')
        normal_file.write_text('normal')
        
        # クリーンアップ実行
        file_manager.cleanup_partial_files()
        
        # パーシャルファイルが削除され、通常ファイルは残る
        assert not partial1.exists()
        assert not partial2.exists()
        assert normal_file.exists()
    
    def test_list_downloaded_files(self, file_manager_with_temp_dir):
        """Test listing downloaded files"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        raw_dir.mkdir(parents=True, exist_ok=True)
        
        # ダウンロードファイル作成
        (raw_dir / 'dump1.xml.bz2').write_text('dump1')
        (raw_dir / 'dump2.xml.bz2').write_text('dump2')
        (raw_dir / 'other.txt').write_text('other')  # 対象外
        
        files = file_manager.list_downloaded_files()
        
        assert len(files) == 2
        assert all('xml.bz2' in f['name'] for f in files)
        assert all('size' in f for f in files)
        assert all('modified' in f for f in files)
    
    def test_validate_download_success(self, file_manager_with_temp_dir):
        """Test successful download validation"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        raw_dir.mkdir(parents=True, exist_ok=True)
        test_file = raw_dir / 'test.xml.bz2'
        
        # 有効なbz2ファイル作成
        with bz2.open(test_file, 'wt', encoding='utf-8') as f:
            f.write('test content')
        
        result = file_manager.validate_download(test_file)
        
        assert result is True
    
    def test_validate_download_non_existent(self, file_manager_with_temp_dir):
        """Test download validation for non-existent file"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        non_existent = raw_dir / 'non_existent.xml.bz2'
        result = file_manager.validate_download(non_existent)
        
        assert result is False
    
    def test_get_partial_download_path(self, file_manager_with_temp_dir):
        """Test partial download path generation"""
        file_manager, temp_path, raw_dir = file_manager_with_temp_dir
        
        partial_path = file_manager.get_partial_download_path("test.xml.bz2")
        expected_path = raw_dir / 'test.xml.bz2.partial'
        
        assert partial_path == expected_path
