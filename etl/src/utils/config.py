"""Configuration management using python-dotenv"""

import os
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv


class Config:
    """Configuration manager for the Wikipedia processor"""
    
    def __init__(self):
        self._load_environment()
        self.config = self._build_config()
    
    def _load_environment(self):
        """Load environment variables from .env file"""
        env_path = Path('.env')
        if env_path.exists():
            load_dotenv(dotenv_path=env_path, override=False)
    
    def _build_config(self) -> Dict[str, Any]:
        """Build configuration dictionary with defaults"""
        return {
            # Wikipedia設定
            'WIKI_LANGUAGE': os.getenv('WIKI_LANGUAGE', 'jawiki'),
            'WIKI_BASE_URL': os.getenv('WIKI_BASE_URL', 'https://dumps.wikimedia.org'),
            
            # セキュリティ設定
            'ALLOWED_DOMAINS': os.getenv('ALLOWED_DOMAINS', 'dumps.wikimedia.org,download.wikimedia.org'),
            'STRICT_DOMAIN_CHECK': os.getenv('STRICT_DOMAIN_CHECK', 'true').lower() == 'true',
            
            # ダウンロード設定
            'DOWNLOAD_RATE_LIMIT': os.getenv('DOWNLOAD_RATE_LIMIT', '1MB'),
            'DOWNLOAD_TIMEOUT': int(os.getenv('DOWNLOAD_TIMEOUT', '3600')),
            'DOWNLOAD_RETRIES': int(os.getenv('DOWNLOAD_RETRIES', '3')),
            
            # プロジェクト設定
            'DATA_DIR': os.getenv('DATA_DIR', './data'),
            'LOG_LEVEL': os.getenv('LOG_LEVEL', 'INFO'),
            'DEBUG_MODE': os.getenv('DEBUG_MODE', 'false').lower() == 'true',
            
            # カテゴリフィルタリング設定
            'FILTER_CATEGORIES': os.getenv('FILTER_CATEGORIES', 'コンピュータ,技術,プログラミング,ソフトウェア'),
            'FILTER_OUTPUT_DIR': os.getenv('FILTER_OUTPUT_DIR', './data/filtered'),
            
            # WikiExtractor設定
            'EXTRACTOR_PROCESSES': int(os.getenv('EXTRACTOR_PROCESSES', '4')),
            'EXTRACTOR_JSON': os.getenv('EXTRACTOR_JSON', 'true').lower() in ('true', '1', 'yes'),
            'EXTRACTOR_BLOCK_SIZE': os.getenv('EXTRACTOR_BLOCK_SIZE', '500M'),
            'EXTRACTOR_OUTPUT_DIR': os.getenv('EXTRACTOR_OUTPUT_DIR', './data/json'),
            'EXTRACTOR_DECODE_UNICODE': os.getenv('EXTRACTOR_DECODE_UNICODE', 'true').lower() in ('true', '1', 'yes'),
            
            # チャンク化設定
            'CHUNK_SIZE': int(os.getenv('CHUNK_SIZE', '1000')),
            'CHUNK_OVERLAP': int(os.getenv('CHUNK_OVERLAP', '200')),
            'CHUNK_MIN_SIZE': int(os.getenv('CHUNK_MIN_SIZE', '100')),
            'CHUNK_OUTPUT_DIR': os.getenv('CHUNK_OUTPUT_DIR', './data/chunked'),
            'CHUNK_PARALLEL_WORKERS': int(os.getenv('CHUNK_PARALLEL_WORKERS', '4')),
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return self.config.get(key, default)
    
    def get_data_dir(self) -> Path:
        """Get data directory as Path object"""
        return Path(self.get('DATA_DIR'))
    
    def get_raw_data_dir(self) -> Path:
        """Get raw data directory"""
        return self.get_data_dir() / 'raw'
    
    def get_filtered_data_dir(self) -> Path:
        """Get filtered data directory"""
        return Path(self.get('FILTER_OUTPUT_DIR'))
    
    def get_filter_categories(self) -> list[str]:
        """Get filter categories as list"""
        categories_str = self.get('FILTER_CATEGORIES', '')
        return [cat.strip() for cat in categories_str.split(',') if cat.strip()]
    
    def get_json_data_dir(self) -> Path:
        """Get JSON output directory"""
        return Path(self.get('EXTRACTOR_OUTPUT_DIR'))
    
    def get_chunked_data_dir(self) -> Path:
        """Get chunked data directory"""
        return Path(self.get('CHUNK_OUTPUT_DIR'))
    
    def get_chunk_config(self) -> dict[str, Any]:
        """Get chunk configuration"""
        return {
            'chunk_size': self.get('CHUNK_SIZE'),
            'chunk_overlap': self.get('CHUNK_OVERLAP'),
            'min_size': self.get('CHUNK_MIN_SIZE'),
            'parallel_workers': self.get('CHUNK_PARALLEL_WORKERS')
        }
    
    def validate(self) -> bool:
        """Validate configuration"""
        # Phase 1では基本的な検証のみ
        data_dir = self.get_data_dir()
        
        # データディレクトリ作成（存在しない場合）
        data_dir.mkdir(parents=True, exist_ok=True)
        self.get_raw_data_dir().mkdir(parents=True, exist_ok=True)
        self.get_filtered_data_dir().mkdir(parents=True, exist_ok=True)
        self.get_json_data_dir().mkdir(parents=True, exist_ok=True)
        self.get_chunked_data_dir().mkdir(parents=True, exist_ok=True)
        
        return True


# グローバル設定インスタンス
config = Config()
