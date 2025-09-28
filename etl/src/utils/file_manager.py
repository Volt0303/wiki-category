"""File management utilities for Wikipedia dump files"""

import os
import hashlib
import bz2
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime

from .config import config
from .logger import setup_logger

logger = setup_logger('file_manager')


class FileManager:
    """Manage downloaded Wikipedia dump files"""
    
    def __init__(self):
        self.data_dir = config.get_data_dir()
        self.raw_dir = config.get_raw_data_dir()
        
        # ディレクトリ作成
        self.raw_dir.mkdir(parents=True, exist_ok=True)
    
    def get_file_info(self, file_path: Path) -> Optional[Dict]:
        """Get detailed information about a file"""
        if not file_path.exists():
            return None
        
        try:
            stat = file_path.stat()
            
            info = {
                'path': str(file_path),
                'name': file_path.name,
                'size': stat.st_size,
                'size_formatted': self._format_file_size(stat.st_size),
                'modified': datetime.fromtimestamp(stat.st_mtime),
                'exists': True,
                'readable': os.access(file_path, os.R_OK),
            }
            
            # bz2ファイルの場合、圧縮形式チェック
            if file_path.suffix == '.bz2':
                info['is_valid_bz2'] = self._check_bz2_validity(file_path)
            
            return info
            
        except Exception as e:
            logger.error(f"Failed to get file info for {file_path}: {e}")
            return None
    
    def _format_file_size(self, size_bytes: int) -> str:
        """Format file size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f}{unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f}TB"
    
    def _check_bz2_validity(self, file_path: Path) -> bool:
        """Check if bz2 file is valid by reading the first few bytes"""
        try:
            with bz2.open(file_path, 'rt', encoding='utf-8') as f:
                # 最初の1KBを試し読み
                f.read(1024)
            return True
        except Exception as e:
            logger.debug(f"bz2 validity check failed for {file_path}: {e}")
            return False
    
    def find_existing_files(self, pattern: str = "*.xml.bz2") -> list[Path]:
        """Find existing dump files matching pattern"""
        try:
            return list(self.raw_dir.glob(pattern))
        except Exception as e:
            logger.error(f"Failed to find files with pattern {pattern}: {e}")
            return []
    
    def suggest_filename(self, url: str) -> str:
        """Suggest appropriate filename for download"""
        # URLから元のファイル名を抽出
        from urllib.parse import urlparse
        parsed = urlparse(url)
        original_name = Path(parsed.path).name
        
        if original_name:
            return original_name
        
        # フォールバック: URLから推測
        return "downloaded_file.bz2"
    
    def get_download_path(self, filename: str) -> Path:
        """Get full path for download file"""
        return self.raw_dir / filename
    
    def check_file_exists(self, filename: str) -> bool:
        """Check if file already exists"""
        return self.get_download_path(filename).exists()
    
    def get_partial_download_path(self, filename: str) -> Path:
        """Get path for partial download (temporary file)"""
        return self.raw_dir / f"{filename}.partial"
    
    def cleanup_partial_files(self):
        """Remove partial download files"""
        try:
            partial_files = list(self.raw_dir.glob("*.partial"))
            for file_path in partial_files:
                file_path.unlink()
                logger.info(f"Removed partial file: {file_path.name}")
        except Exception as e:
            logger.error(f"Failed to cleanup partial files: {e}")
    
    def validate_download(self, file_path: Path, expected_size: Optional[int] = None) -> bool:
        """Validate downloaded file"""
        if not file_path.exists():
            logger.error(f"Downloaded file does not exist: {file_path}")
            return False
        
        file_info = self.get_file_info(file_path)
        if not file_info:
            logger.error(f"Could not get file info: {file_path}")
            return False
        
        # サイズチェック（指定されている場合）
        if expected_size and file_info['size'] != expected_size:
            logger.warning(f"File size mismatch. Expected: {expected_size}, Actual: {file_info['size']}")
        
        # bz2ファイルの有効性チェック
        if file_path.suffix == '.bz2':
            if not file_info.get('is_valid_bz2', False):
                logger.error(f"Invalid bz2 file: {file_path}")
                return False
        
        logger.info(f"File validation successful: {file_path}")
        return True
    
    def move_partial_to_final(self, filename: str) -> bool:
        """Move partial download to final location"""
        try:
            partial_path = self.get_partial_download_path(filename)
            final_path = self.get_download_path(filename)
            
            if partial_path.exists():
                partial_path.rename(final_path)
                logger.info(f"Moved {partial_path.name} to {final_path.name}")
                return True
            else:
                logger.error(f"Partial file does not exist: {partial_path}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to move partial file: {e}")
            return False
    
    def list_downloaded_files(self) -> list[Dict]:
        """List all downloaded dump files with their info"""
        files_info = []
        dump_files = self.find_existing_files("*.xml.bz2")
        
        for file_path in sorted(dump_files, key=lambda x: x.stat().st_mtime, reverse=True):
            info = self.get_file_info(file_path)
            if info:
                files_info.append(info)
        
        return files_info
