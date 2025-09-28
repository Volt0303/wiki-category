"""Logging setup for the Wikipedia processor"""

import logging
import sys
from pathlib import Path
from typing import Optional

from .config import config


def setup_logger(name: str, log_file: Optional[str] = None) -> logging.Logger:
    """Set up logger with console and optional file output"""
    logger = logging.getLogger(name)
    
    # 既存のハンドラを削除（重複防止）
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # ログレベル設定
    log_level = getattr(logging, config.get('LOG_LEVEL', 'INFO').upper())
    logger.setLevel(log_level)
    
    # フォーマッター
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # コンソールハンドラ
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # ファイルハンドラ（指定された場合）
    if log_file:
        logs_dir = Path('logs')
        logs_dir.mkdir(exist_ok=True)
        
        file_handler = logging.FileHandler(logs_dir / log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


# メインロガー
main_logger = setup_logger('wiki_processor', 'wiki_processor.log')
download_logger = setup_logger('downloader', 'download.log')
