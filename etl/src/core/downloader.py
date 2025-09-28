"""Wikipedia dump downloader using curl with bandwidth control"""

import subprocess
import time
from pathlib import Path
from typing import Optional, Callable
import signal
import sys

from ..utils.config import config
from ..utils.logger import setup_logger
from ..utils.file_manager import FileManager

logger = setup_logger('downloader')


class DownloadError(Exception):
    """Download operation error"""
    pass


class WikipediaDownloader:
    """Download Wikipedia dump files with bandwidth control"""
    
    def __init__(self):
        self.rate_limit = config.get('DOWNLOAD_RATE_LIMIT')
        self.timeout = config.get('DOWNLOAD_TIMEOUT')
        self.retries = config.get('DOWNLOAD_RETRIES')
        self.file_manager = FileManager()
        self._download_process = None
    
    def _validate_wikipedia_url(self, url: str) -> bool:
        """Validate that URL is from trusted Wikipedia domains"""
        try:
            from urllib.parse import urlparse
            
            parsed = urlparse(url)
            
            # プロトコルチェック（HTTPまたはHTTPSのみ許可）
            if parsed.scheme.lower() not in ['http', 'https']:
                return False
            
            # ドメインチェック
            allowed_domains = config.get('ALLOWED_DOMAINS', 'dumps.wikimedia.org,download.wikimedia.org').split(',')
            allowed_domains = [domain.strip().lower() for domain in allowed_domains]
            
            return parsed.netloc.lower() in allowed_domains
        except Exception:
            return False
    
    def download(
        self,
        url: str,
        output_filename: Optional[str] = None,
        force: bool = False,
        progress_callback: Optional[Callable[[str], None]] = None
    ) -> Path:
        """
        Download file from specified URL
        
        Args:
            url: Direct URL to download (required, must be from Wikipedia domains)
            output_filename: Custom output filename (optional)
            force: Force download even if file exists
            progress_callback: Function to call with progress updates
        
        Returns:
            Path to downloaded file
        
        Raises:
            DownloadError: If download fails or URL is not from Wikipedia
        """
        try:
            if not url:
                raise DownloadError("URL is required for download")
            
            # URL検証
            if not self._validate_wikipedia_url(url):
                allowed_domains = config.get('ALLOWED_DOMAINS', 'dumps.wikimedia.org,download.wikimedia.org')
                raise DownloadError(f"Only Wikipedia dump URLs are allowed. Allowed domains: {allowed_domains}")
            
            # ファイル名決定
            if not output_filename:
                output_filename = self.file_manager.suggest_filename(url)
            
            output_path = self.file_manager.get_download_path(output_filename)
            
            # 既存ファイルチェック
            if not force and output_path.exists():
                logger.info(f"File already exists: {output_path}")
                if self.file_manager.validate_download(output_path):
                    return output_path
                else:
                    logger.warning("Existing file is invalid, re-downloading...")
            
            # ダウンロード実行
            logger.info(f"Starting download: {url}")
            logger.info(f"Output file: {output_path}")
            logger.info(f"Rate limit: {self.rate_limit}")
            
            if progress_callback:
                progress_callback(f"Starting download: {output_filename}")
            
            # リトライループ
            for attempt in range(self.retries + 1):
                try:
                    if attempt > 0:
                        logger.info(f"Retry attempt {attempt}/{self.retries}")
                        if progress_callback:
                            progress_callback(f"Retry attempt {attempt}/{self.retries}")
                    
                    self._download_with_curl(url, output_path, progress_callback)
                    
                    # ダウンロード完了後の検証
                    if self.file_manager.validate_download(output_path):
                        logger.info(f"Download completed successfully: {output_path}")
                        if progress_callback:
                            progress_callback("Download completed successfully")
                        return output_path
                    else:
                        raise DownloadError("Downloaded file validation failed")
                
                except DownloadError as e:
                    if attempt == self.retries:
                        raise e
                    
                    logger.warning(f"Download attempt {attempt + 1} failed: {e}")
                    if progress_callback:
                        progress_callback(f"Attempt {attempt + 1} failed, retrying...")
                    
                    # 部分ファイルのクリーンアップ
                    partial_path = self.file_manager.get_partial_download_path(output_filename)
                    if partial_path.exists():
                        partial_path.unlink()
                    
                    if output_path.exists():
                        output_path.unlink()
                    
                    time.sleep(2 ** attempt)  # 指数バックオフ
            
        except KeyboardInterrupt:
            logger.info("Download interrupted by user")
            self._cleanup_interrupted_download(output_filename)
            raise DownloadError("Download interrupted by user")
        
        except Exception as e:
            logger.error(f"Download failed: {e}")
            raise DownloadError(f"Download failed: {e}")
    
    def _normalize_rate_limit(self, rate_limit: str) -> str:
        """Normalize rate limit format for curl (convert MB/KB to M/K)"""
        if not rate_limit:
            return rate_limit
            
        # Remove spaces and convert to uppercase for consistent processing
        rate_limit = rate_limit.strip().upper()
        
        # Convert user-friendly formats to curl format
        conversions = {
            'GB': 'G',
            'MB': 'M', 
            'KB': 'K',
            'B': 'B'
        }
        
        for user_format, curl_format in conversions.items():
            if rate_limit.endswith(user_format):
                # Extract number and replace unit, removing any trailing spaces
                number = rate_limit[:-len(user_format)].strip()
                return f"{number}{curl_format}"
        
        # If already in curl format (G, M, K, B), return as-is
        if rate_limit[-1:] in ['G', 'M', 'K', 'B'] and rate_limit[:-1].replace('.', '').isdigit():
            return rate_limit
            
        # Default fallback - assume it's already correct
        return rate_limit

    def _download_with_curl(
        self,
        url: str,
        output_path: Path,
        progress_callback: Optional[Callable[[str], None]] = None
    ):
        """Execute download using curl"""
        partial_path = self.file_manager.get_partial_download_path(output_path.name)
        
        # Normalize rate limit for curl
        normalized_rate_limit = self._normalize_rate_limit(self.rate_limit)
        
        # curlコマンド構築
        cmd = [
            'curl',
            '--limit-rate', normalized_rate_limit,
            '--max-time', str(self.timeout),
            '--output', str(partial_path),
            '--location',  # リダイレクト追従
            '--fail',      # HTTPエラーで失敗
            '--show-error',
            '--silent',    # プログレスバー以外は無音
        ]
        
        # レジューム機能（部分ファイルが存在する場合）
        if partial_path.exists():
            cmd.extend(['--continue-at', '-'])
            logger.info("Resuming previous download...")
        
        cmd.append(url)
        
        try:
            # プロセス開始
            logger.debug(f"Executing: {' '.join(cmd)}")
            
            self._download_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # シグナルハンドラ設定（Ctrl+C対応）
            def signal_handler(signum, frame):
                if self._download_process:
                    self._download_process.terminate()
                raise KeyboardInterrupt()
            
            signal.signal(signal.SIGINT, signal_handler)
            
            # プロセス完了まで待機
            stdout, stderr = self._download_process.communicate()
            returncode = self._download_process.returncode
            
            if returncode != 0:
                error_msg = f"curl failed with code {returncode}"
                if stderr:
                    error_msg += f": {stderr.strip()}"
                logger.error(error_msg)
                raise DownloadError(error_msg)
            
            # 部分ファイルを最終ファイルに移動
            if not self.file_manager.move_partial_to_final(output_path.name):
                raise DownloadError("Failed to finalize downloaded file")
            
        except subprocess.TimeoutExpired:
            if self._download_process:
                self._download_process.kill()
            raise DownloadError(f"Download timeout after {self.timeout} seconds")
        
        except Exception as e:
            if self._download_process:
                self._download_process.terminate()
            raise DownloadError(f"Download process failed: {e}")
        
        finally:
            self._download_process = None
    
    def _cleanup_interrupted_download(self, filename: str):
        """Clean up files after interrupted download"""
        try:
            partial_path = self.file_manager.get_partial_download_path(filename)
            if partial_path.exists():
                logger.info(f"Keeping partial file for resume: {partial_path}")
            
            output_path = self.file_manager.get_download_path(filename)
            if output_path.exists() and output_path.stat().st_size == 0:
                output_path.unlink()
                logger.info(f"Removed empty file: {output_path}")
        
        except Exception as e:
            logger.error(f"Failed to cleanup interrupted download: {e}")
    
    def get_download_info(self, url: str) -> Optional[dict]:
        """Get information about a download without actually downloading"""
        try:
            if not url:
                return None
            
            # URL検証
            if not self._validate_wikipedia_url(url):
                logger.error(f"Invalid URL domain: {url}")
                return None
            
            # HEADリクエストでファイル情報取得
            import requests
            
            response = requests.head(url, timeout=30)
            response.raise_for_status()
            
            content_length = response.headers.get('content-length')
            last_modified = response.headers.get('last-modified')
            
            filename = self.file_manager.suggest_filename(url)
            output_path = self.file_manager.get_download_path(filename)
            
            return {
                'url': url,
                'filename': filename,
                'output_path': str(output_path),
                'content_length': int(content_length) if content_length else None,
                'content_length_formatted': self._format_size(int(content_length)) if content_length else None,
                'last_modified': last_modified,
                'file_exists': output_path.exists(),
                'estimated_time': self._estimate_download_time(int(content_length)) if content_length else None
            }
        
        except Exception as e:
            logger.error(f"Failed to get download info: {e}")
            return None
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f}{unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f}TB"
    
    def _estimate_download_time(self, size_bytes: int) -> str:
        """Estimate download time based on rate limit"""
        try:
            # レート制限を解析（例: "1MB" -> 1048576 bytes/sec）
            rate_str = self.rate_limit.upper()
            if rate_str.endswith('KB'):
                rate_bps = float(rate_str[:-2]) * 1024
            elif rate_str.endswith('MB'):
                rate_bps = float(rate_str[:-2]) * 1024 * 1024
            elif rate_str.endswith('GB'):
                rate_bps = float(rate_str[:-2]) * 1024 * 1024 * 1024
            else:
                # デフォルト値を使用
                rate_bps = 1048576  # 1MB/s
            
            seconds = size_bytes / rate_bps
            
            if seconds < 60:
                return f"{seconds:.0f} seconds"
            elif seconds < 3600:
                return f"{seconds/60:.1f} minutes"
            else:
                return f"{seconds/3600:.1f} hours"
        
        except Exception:
            return "Unknown"
