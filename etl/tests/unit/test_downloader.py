"""Tests for downloader functionality"""

import pytest
from pathlib import Path
from unittest.mock import patch, Mock, call
import subprocess

from src.core.downloader import WikipediaDownloader, DownloadError


class TestWikipediaDownloader:
    """Test Wikipedia downloader"""
    
    @pytest.fixture
    def downloader(self, mock_config):
        """Create downloader instance with mocked dependencies"""
        with patch('src.core.downloader.FileManager') as mock_fm:
            
            downloader = WikipediaDownloader()
            downloader.file_manager = mock_fm.return_value
            yield downloader
    
    def test_init(self, mock_config):
        """Test downloader initialization"""
        with patch('src.core.downloader.FileManager'):
            
            downloader = WikipediaDownloader()
            
            assert downloader.rate_limit == '1MB'
            assert downloader.timeout == 3600
            assert downloader.retries == 3
    
    def test_download_success(self, downloader):
        """Test successful download"""
        # モックの設定
        downloader.file_manager.suggest_filename.return_value = "test.xml.bz2"
        downloader.file_manager.get_download_path.return_value = Path("/tmp/test.xml.bz2")
        downloader.file_manager.validate_download.return_value = True
        downloader.file_manager.move_partial_to_final.return_value = True
        
        with patch.object(downloader, '_download_with_curl') as mock_curl:
            result = downloader.download(url="https://dumps.wikimedia.org/jawiki/test.xml.bz2")
            
            assert result == Path("/tmp/test.xml.bz2")
            mock_curl.assert_called_once()
    
    def test_download_file_exists_no_force(self, downloader):
        """Test download when file exists and force=False"""
        mock_output_path = Mock(spec=Path)
        mock_output_path.exists.return_value = True
        
        downloader.file_manager.suggest_filename.return_value = "existing.xml.bz2"
        downloader.file_manager.get_download_path.return_value = mock_output_path
        downloader.file_manager.validate_download.return_value = True
        
        result = downloader.download(url="https://dumps.wikimedia.org/jawiki/test.xml.bz2")
        
        assert result == mock_output_path
        # 存在確認が呼ばれる
        mock_output_path.exists.assert_called_once()
    
    def test_download_no_url_failure(self, downloader):
        """Test download with no URL provided"""
        with pytest.raises(DownloadError, match="URL is required for download"):
            downloader.download(url="")
    
    def test_download_with_retries(self, downloader):
        """Test download with retries on failure"""
        downloader.file_manager.suggest_filename.return_value = "test.xml.bz2"
        downloader.file_manager.get_download_path.return_value = Path("/tmp/test.xml.bz2")
        downloader.file_manager.validate_download.side_effect = [False, False, True]  # 3回目で成功
        downloader.file_manager.move_partial_to_final.return_value = True
        downloader.file_manager.get_partial_download_path.return_value = Path("/tmp/test.xml.bz2.partial")
        
        with patch.object(downloader, '_download_with_curl') as mock_curl, \
             patch('time.sleep') as mock_sleep:
            
            result = downloader.download(url="https://dumps.wikimedia.org/jawiki/test.xml.bz2")
            
            assert result == Path("/tmp/test.xml.bz2")
            assert mock_curl.call_count == 3
            assert mock_sleep.call_count == 2  # 最後の成功時はsleepしない
    
    def test_download_with_curl_success(self, downloader):
        """Test successful curl execution"""
        mock_output_path = Mock(spec=Path)
        mock_partial_path = Mock(spec=Path)
        mock_partial_path.exists.return_value = False
        
        downloader.file_manager.get_partial_download_path.return_value = mock_partial_path
        downloader.file_manager.move_partial_to_final.return_value = True
        
        mock_process = Mock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = ("", "")
        
        with patch('subprocess.Popen', return_value=mock_process) as mock_popen, \
             patch('signal.signal'):
            
            downloader._download_with_curl("https://example.com/test.xml.bz2", mock_output_path)
            
            # curlコマンドが正しく呼ばれることを確認
            mock_popen.assert_called_once()
            args, kwargs = mock_popen.call_args
            cmd = args[0]
            
            assert 'curl' in cmd
            assert '--limit-rate' in cmd
            assert '1M' in cmd  # 正規化されて '1MB' -> '1M' になる
            assert 'https://example.com/test.xml.bz2' in cmd
    
    def test_download_with_curl_failure(self, downloader):
        """Test curl execution failure"""
        mock_output_path = Mock(spec=Path)
        mock_partial_path = Mock(spec=Path)
        mock_partial_path.exists.return_value = False
        
        downloader.file_manager.get_partial_download_path.return_value = mock_partial_path
        
        mock_process = Mock()
        mock_process.returncode = 1
        mock_process.communicate.return_value = ("", "curl: error message")
        
        with patch('subprocess.Popen', return_value=mock_process), \
             patch('signal.signal'):
            
            with pytest.raises(DownloadError, match="curl failed with code 1"):
                downloader._download_with_curl("https://example.com/test.xml.bz2", mock_output_path)
    
    def test_download_with_curl_resume(self, downloader):
        """Test curl with resume functionality"""
        mock_output_path = Mock(spec=Path)
        mock_partial_path = Mock(spec=Path)
        mock_partial_path.exists.return_value = True  # パーシャルファイル存在
        
        downloader.file_manager.get_partial_download_path.return_value = mock_partial_path
        downloader.file_manager.move_partial_to_final.return_value = True
        
        mock_process = Mock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = ("", "")
        
        with patch('subprocess.Popen', return_value=mock_process) as mock_popen, \
             patch('signal.signal'):
            
            downloader._download_with_curl("https://example.com/test.xml.bz2", mock_output_path)
            
            # レジュームオプションが含まれることを確認
            args, kwargs = mock_popen.call_args
            cmd = args[0]
            
            assert '--continue-at' in cmd
            assert '-' in cmd
    
    def test_get_download_info_success(self, downloader):
        """Test successful download info retrieval"""
        mock_output_path = Mock(spec=Path)
        mock_output_path.exists.return_value = False
        
        downloader.file_manager.suggest_filename.return_value = "test.xml.bz2"
        downloader.file_manager.get_download_path.return_value = mock_output_path
        
        mock_response = Mock()
        mock_response.headers = {
            'content-length': '3456789012',
            'last-modified': 'Mon, 01 Dec 2024 10:30:00 GMT'
        }
        mock_response.raise_for_status.return_value = None
        
        test_url = "https://dumps.wikimedia.org/jawiki/test.xml.bz2"
        
        with patch('requests.head', return_value=mock_response) as mock_head:
            
            info = downloader.get_download_info(url=test_url)
            
            assert info is not None
            assert info['url'] == test_url
            assert info['filename'] == "test.xml.bz2"
            assert info['content_length'] == 3456789012
            assert info['content_length_formatted'] == "3.2GB"
            assert info['file_exists'] is False
            mock_head.assert_called_once_with(test_url, timeout=30)
    
    def test_get_download_info_failure(self, downloader):
        """Test download info retrieval failure"""
        info = downloader.get_download_info(url="")
        
        assert info is None
    
    def test_format_size(self, downloader):
        """Test file size formatting"""
        assert downloader._format_size(1024) == "1.0KB"
        assert downloader._format_size(1024 * 1024) == "1.0MB"
        assert downloader._format_size(1024 * 1024 * 1024) == "1.0GB"
        assert downloader._format_size(512) == "512.0B"
    
    def test_estimate_download_time(self, downloader):
        """Test download time estimation"""
        # 1MB at 1MB/s = 1 second
        assert "1 second" in downloader._estimate_download_time(1024 * 1024)
        
        # 60MB at 1MB/s = 1 minute
        assert "1.0 minute" in downloader._estimate_download_time(60 * 1024 * 1024)
        
        # 3600MB at 1MB/s = 1 hour
        assert "1.0 hour" in downloader._estimate_download_time(3600 * 1024 * 1024)
    
    def test_cleanup_interrupted_download(self, downloader):
        """Test cleanup after interrupted download"""
        mock_partial_path = Mock(spec=Path)
        mock_partial_path.exists.return_value = True
        
        mock_output_path = Mock(spec=Path) 
        mock_output_path.exists.return_value = True
        mock_stat = Mock()
        mock_stat.st_size = 0  # 空ファイル
        mock_output_path.stat.return_value = mock_stat
        
        downloader.file_manager.get_partial_download_path.return_value = mock_partial_path
        downloader.file_manager.get_download_path.return_value = mock_output_path
        
        downloader._cleanup_interrupted_download("test.xml.bz2")
        
        # 空ファイルが削除される
        mock_output_path.unlink.assert_called_once()
    
    def test_validate_wikipedia_url_valid(self, downloader):
        """Test validation of valid Wikipedia URLs"""
        valid_urls = [
            "https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-pages-articles.xml.bz2",
            "https://dumps.wikimedia.org/enwiki/20241201/enwiki-20241201-pages-articles.xml.bz2",
            "https://download.wikimedia.org/jawiki/test.xml.bz2",
            "http://dumps.wikimedia.org/jawiki/test.xml.bz2",  # HTTPも許可
        ]
        
        for url in valid_urls:
            assert downloader._validate_wikipedia_url(url) is True, f"Should allow {url}"
    
    def test_validate_wikipedia_url_invalid(self, downloader):
        """Test validation rejects non-Wikipedia URLs"""
        invalid_urls = [
            "https://example.com/malicious.xml.bz2",
            "https://evil.dumps.wikimedia.org/fake.xml.bz2",  # サブドメイン攻撃
            "https://dumps.wikimedia.org.evil.com/fake.xml.bz2",  # ドメイン偽装
            "https://malicious.com/dumps.wikimedia.org/fake.xml.bz2",  # パス偽装
            "ftp://dumps.wikimedia.org/test.xml.bz2",  # 異なるプロトコル
            "",  # 空URL
            "not-a-url",  # 無効URL
        ]
        
        for url in invalid_urls:
            assert downloader._validate_wikipedia_url(url) is False, f"Should reject {url}"
    
    def test_download_invalid_url_rejection(self, downloader):
        """Test download rejects invalid URLs"""
        with pytest.raises(DownloadError, match="Only Wikipedia dump URLs are allowed"):
            downloader.download(url="https://malicious.example.com/fake.xml.bz2")
    
    def test_get_download_info_invalid_url_rejection(self, downloader):
        """Test get_download_info rejects invalid URLs"""
        result = downloader.get_download_info(url="https://malicious.example.com/fake.xml.bz2")
        assert result is None
    
    def test_normalize_rate_limit_user_friendly_formats(self, downloader):
        """Test rate limit normalization from user-friendly to curl format"""
        test_cases = [
            ("5MB", "5M"),
            ("500KB", "500K"),
            ("2GB", "2G"),
            ("1024B", "1024B"),
            ("1.5MB", "1.5M"),
            ("100kb", "100K"),  # lowercase
            ("50 MB", "50M"),   # with space
        ]
        
        for input_rate, expected_output in test_cases:
            result = downloader._normalize_rate_limit(input_rate)
            assert result == expected_output, f"Input: {input_rate}, Expected: {expected_output}, Got: {result}"
    
    def test_normalize_rate_limit_curl_formats(self, downloader):
        """Test rate limit normalization preserves curl formats"""
        curl_formats = ["5M", "500K", "2G", "1024B", "1.5M"]
        
        for rate in curl_formats:
            result = downloader._normalize_rate_limit(rate)
            assert result == rate, f"Curl format {rate} should be preserved, got {result}"
    
    def test_normalize_rate_limit_edge_cases(self, downloader):
        """Test rate limit normalization edge cases"""
        # Empty or None
        assert downloader._normalize_rate_limit("") == ""
        assert downloader._normalize_rate_limit("   ") == ""
        
        # Invalid formats should be returned as-is (fallback behavior)
        invalid_formats = ["invalid", "5XB", "notanumber"]
        for invalid in invalid_formats:
            result = downloader._normalize_rate_limit(invalid)
            assert result == invalid.strip().upper(), f"Invalid format {invalid} should be returned as-is"
