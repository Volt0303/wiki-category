"""
Environment-specific logging configuration

開発環境ではローカルファイル、本番環境では環境変数で出力先を制御
tmp_refのsetup_logger関数を参考にした実装
"""
import logging
import logging.handlers
from pathlib import Path
from typing import Optional
from enum import Enum
import os
import sys
import json
from datetime import datetime


class LogEnvironment(Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class LogDestination(Enum):
    LOCAL_FILE = "local_file"
    STDOUT = "stdout"
    SYSLOG = "syslog"
    CLOUD_LOGGING = "cloud_logging"
    CUSTOM = "custom"


def setup_logger(
    name: str = __name__,
    level: str = "INFO",
    environment: str = "development"
) -> logging.Logger:
    """
    環境に応じたログ設定
    tmp_refのsetup_logger関数を参考にした実装
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    
    # 既存ハンドラーをクリア（重複防止）
    if logger.handlers:
        logger.handlers.clear()
    
    # 環境別ログハンドラー設定
    env = LogEnvironment(environment.lower())
    
    if env == LogEnvironment.DEVELOPMENT:
        _setup_development_logging(logger, name, level)
    elif env == LogEnvironment.STAGING:
        _setup_staging_logging(logger, name, level)
    elif env == LogEnvironment.PRODUCTION:
        _setup_production_logging(logger, name, level)
    
    return logger


def _setup_development_logging(logger: logging.Logger, name: str, level: str):
    """開発環境: 統合メインログ + 分離エラーログ"""
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # カラーコンソール出力
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, level.upper()))
    console_handler.setFormatter(_get_colored_formatter())
    logger.addHandler(console_handler)
    
    # ローカルファイル出力
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # 統合メインログファイル（INFO以上の全ログ）
    main_handler = logging.handlers.RotatingFileHandler(
        log_dir / "main.log",  # 全サービスのINFO以上を統合
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    main_handler.setLevel(getattr(logging, level.upper()))
    main_handler.setFormatter(formatter)
    logger.addHandler(main_handler)
    
    # エラー専用ファイル（ERROR以上のみ）
    error_handler = logging.handlers.RotatingFileHandler(
        log_dir / "errors.log",  # エラーログは分離
        maxBytes=10*1024*1024,
        backupCount=10,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)  # ERRORとCRITICALのみ
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)


def _setup_staging_logging(logger: logging.Logger, name: str, level: str):
    """ステージング環境: 本番に近い設定"""
    _setup_production_logging(logger, name, level)


def _setup_production_logging(logger: logging.Logger, name: str, level: str):
    """本番環境: 環境変数で出力先を制御"""
    
    log_destination = os.getenv('LOG_DESTINATION', 'stdout').lower()
    
    if log_destination == 'stdout':
        _setup_stdout_logging(logger, level)
    elif log_destination == 'syslog':
        _setup_syslog_logging(logger, level)
    elif log_destination == 'cloud_logging':
        _setup_cloud_logging(logger, level)
    elif log_destination == 'custom':
        _setup_custom_logging(logger, name, level)
    else:
        # フォールバック: stdout
        _setup_stdout_logging(logger, level)


def _setup_stdout_logging(logger: logging.Logger, level: str):
    """標準出力への出力（Docker/Kubernetes/Cloud Run対応）"""
    
    # Cloud Run環境の検出
    is_cloud_run = bool(os.getenv('K_SERVICE'))
    
    if is_cloud_run:
        # Cloud Logging最適化フォーマッター
        json_formatter = _get_cloud_logging_formatter()
    else:
        # 一般的なJSON構造化ログ
        json_formatter = _get_json_formatter()
    
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(getattr(logging, level.upper()))
    stdout_handler.setFormatter(json_formatter)
    logger.addHandler(stdout_handler)


def _setup_syslog_logging(logger: logging.Logger, level: str):
    """syslogへの出力"""
    
    syslog_address = os.getenv('SYSLOG_ADDRESS', '/dev/log')
    facility = getattr(
        logging.handlers.SysLogHandler, 
        f"LOG_{os.getenv('SYSLOG_FACILITY', 'LOCAL0')}"
    )
    
    try:
        syslog_handler = logging.handlers.SysLogHandler(
            address=syslog_address,
            facility=facility
        )
        syslog_handler.setLevel(getattr(logging, level.upper()))
        
        # syslog用フォーマッター
        syslog_formatter = logging.Formatter(
            'history-chatbot[%(process)d]: %(name)s - %(levelname)s - %(message)s'
        )
        syslog_handler.setFormatter(syslog_formatter)
        logger.addHandler(syslog_handler)
        
    except Exception as e:
        # syslog接続失敗時はstdoutにフォールバック
        print(f"Failed to setup syslog: {e}, falling back to stdout")
        _setup_stdout_logging(logger, level)


def _setup_cloud_logging(logger: logging.Logger, level: str):
    """クラウドロギング（AWS CloudWatch、GCP Cloud Logging等）"""
    
    cloud_provider = os.getenv('CLOUD_PROVIDER', '').lower()
    
    if cloud_provider == 'gcp':
        _setup_stdout_logging(logger, level)  # GCP Cloud Runはstdout
    elif cloud_provider == 'aws':
        _setup_stdout_logging(logger, level)  # AWS ECSもstdout
    elif cloud_provider == 'azure':
        _setup_stdout_logging(logger, level)  # Azure Container Instancesもstdout
    else:
        # クラウドプロバイダー未指定時はstdoutにフォールバック
        print("Cloud provider not specified, falling back to stdout")
        _setup_stdout_logging(logger, level)


def _setup_custom_logging(logger: logging.Logger, name: str, level: str):
    """カスタムログ出力先"""
    
    custom_log_path = os.getenv('CUSTOM_LOG_PATH')
    if not custom_log_path:
        print("CUSTOM_LOG_PATH not specified, falling back to stdout")
        _setup_stdout_logging(logger, level)
        return
    
    try:
        # カスタムパスへのファイル出力
        custom_handler = logging.handlers.RotatingFileHandler(
            custom_log_path,
            maxBytes=50*1024*1024,  # 50MB
            backupCount=10,
            encoding='utf-8'
        )
        custom_handler.setLevel(getattr(logging, level.upper()))
        
        json_formatter = _get_json_formatter()
        custom_handler.setFormatter(json_formatter)
        logger.addHandler(custom_handler)
        
    except Exception as e:
        print(f"Failed to setup custom logging: {e}, falling back to stdout")
        _setup_stdout_logging(logger, level)


def _get_colored_formatter():
    """開発環境用カラーフォーマッター"""
    
    class ColoredFormatter(logging.Formatter):
        COLORS = {
            'DEBUG': '\033[36m',    # Cyan
            'INFO': '\033[32m',     # Green
            'WARNING': '\033[33m',  # Yellow
            'ERROR': '\033[31m',    # Red
            'CRITICAL': '\033[35m', # Magenta
            'RESET': '\033[0m'      # Reset
        }
        
        def format(self, record):
            log_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            record.levelname = f"{log_color}{record.levelname}{self.COLORS['RESET']}"
            return super().format(record)
    
    return ColoredFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def _get_json_formatter():
    """本番環境用JSON形式フォーマッター"""
    
    class JSONFormatter(logging.Formatter):
        def format(self, record):
            log_entry = {
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage(),
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno,
                'process_id': record.process,
                'thread_id': record.thread
            }
            
            # 例外情報があれば追加
            if record.exc_info:
                log_entry['exception'] = self.formatException(record.exc_info)
            
            # カスタム属性があれば追加
            for key, value in record.__dict__.items():
                if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 
                              'pathname', 'filename', 'module', 'lineno', 
                              'funcName', 'created', 'msecs', 'relativeCreated', 
                              'thread', 'threadName', 'processName', 'process',
                              'exc_info', 'exc_text', 'stack_info']:
                    log_entry[key] = value
            
            return json.dumps(log_entry, ensure_ascii=False)
    
    return JSONFormatter()


def _get_cloud_logging_formatter():
    """Cloud Logging最適化JSON形式"""
    
    class CloudLoggingFormatter(logging.Formatter):
        def format(self, record):
            # Cloud Loggingが認識する構造
            log_entry = {
                # Cloud Loggingの標準フィールド
                'severity': record.levelname,
                'message': record.getMessage(),
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                
                # カスタムフィールド
                'logger': record.name,
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno,
                
                # Cloud Run環境情報
                'service': os.getenv('K_SERVICE', 'history-chatbot'),
                'revision': os.getenv('K_REVISION', 'unknown'),
                'configuration': os.getenv('K_CONFIGURATION', 'unknown')
            }
            
            # 例外情報があれば追加
            if record.exc_info:
                log_entry['exception'] = self.formatException(record.exc_info)
            
            # リクエスト情報があれば追加
            if hasattr(record, 'request_id'):
                log_entry['request_id'] = record.request_id
            
            if hasattr(record, 'trace_id'):
                log_entry['trace_id'] = record.trace_id
            
            return json.dumps(log_entry, ensure_ascii=False)
    
    return CloudLoggingFormatter()


def setup_external_loggers():
    """
    tmp_refと同様に外部ライブラリのログを抑制
    """
    # 外部ライブラリのログレベルを調整
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("asyncpg").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("langchain").setLevel(logging.WARNING)
