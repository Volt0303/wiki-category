"""
Core configuration management using pydantic-settings

環境変数から設定を読み込み、型安全性とバリデーションを提供します。
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    """
    アプリケーション設定クラス
    .env.dbファイルから環境変数を読み込み
    """
    
    # データベース接続設定
    vector_db_host: str
    vector_db_port: int = 5432
    vector_db_name: str
    vector_db_user: str
    vector_db_password: str
    vector_db_table: str
    
    # OpenAI設定
    openai_api_key: str
    
    # クエリ拡張設定
    enhancement_model: str
    enhancement_temperature: float = Field(ge=0.0, le=2.0)
    
    # RAG設定
    rag_model: str
    rag_temperature: float = Field(ge=0.0, le=2.0)
    rag_max_tokens: int = Field(gt=0)
    
    # ベクトル検索設定
    vector_search_limit: int = Field(
        default=5, 
        ge=1, 
        le=20, 
        description="ベクトル検索の最大取得件数"
    )
    vector_search_threshold: float = Field(
        default=0.4, 
        ge=0.0, 
        le=1.0, 
        description="ベクトル検索の類似度閾値"
    )
    
    # ログ設定
    environment: str = "development"
    log_level: str = "INFO"
    log_destination: str = "local_file"
    
    # Cloud Run環境の自動検出
    is_cloud_run: bool = Field(
        default_factory=lambda: bool(Path("/var").exists() and Path("/tmp").exists())
    )
    
    # Cloud Run用ポート設定
    port: int = Field(
        default_factory=lambda: int(Path.cwd().name == "app" and "8000" or "8080")
    )
    
    # API認証設定
    enable_auth: bool = Field(
        default=False, 
        description="API認証の有効化フラグ（開発: false, 本番: true）"
    )
    internal_api_key: Optional[str] = Field(
        default=None, 
        description="内部API認証キー"
    )
    
    # クラウドロギング設定（オプション）
    cloud_provider: Optional[str] = None
    custom_log_path: Optional[str] = None
    syslog_address: str = "/dev/log"
    syslog_facility: str = "LOCAL0"
    
    model_config = SettingsConfigDict(
        env_file=".env.db",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    @field_validator('enhancement_temperature', 'rag_temperature')
    @classmethod
    def validate_temperature(cls, v):
        """温度パラメータの範囲チェック"""
        if not 0.0 <= v <= 2.0:
            raise ValueError('Temperature must be between 0.0 and 2.0')
        return v
    
    @field_validator('vector_search_limit')
    @classmethod
    def validate_search_limit(cls, v):
        """検索件数の範囲チェック"""
        if not 1 <= v <= 20:
            raise ValueError('VECTOR_SEARCH_LIMIT must be between 1 and 20')
        return v
    
    @field_validator('vector_search_threshold')
    @classmethod
    def validate_search_threshold(cls, v):
        """類似度閾値の範囲チェック"""
        if not 0.0 <= v <= 1.0:
            raise ValueError('VECTOR_SEARCH_THRESHOLD must be between 0.0 and 1.0')
        return v
    
    @field_validator('rag_max_tokens')
    @classmethod
    def validate_max_tokens(cls, v):
        """最大トークン数の範囲チェック"""
        if v <= 0:
            raise ValueError('RAG_MAX_TOKENS must be a positive integer')
        return v


class ConfigurationError(Exception):
    """設定エラー"""
    pass


def load_settings() -> Settings:
    """
    設定を読み込み、tmp_refのロジックを踏襲した検証を実行
    """
    try:
        # .env.dbファイルの存在確認
        env_path = Path('.env.db')
        if not env_path.exists():
            raise ConfigurationError("⚠️  .env.db file not found")
        
        # 設定を読み込み
        settings = Settings()
        
        # 必須設定チェック（tmp_refと同様）
        required_configs = {
            'openai_api_key': 'OPENAI_API_KEY',
            'vector_db_host': 'VECTOR_DB_HOST',
            'vector_db_name': 'VECTOR_DB_NAME',
            'vector_db_user': 'VECTOR_DB_USER',
            'vector_db_password': 'VECTOR_DB_PASSWORD',
            'vector_db_table': 'VECTOR_DB_TABLE'
        }
        
        missing_configs = []
        for attr_name, env_var_name in required_configs.items():
            if not getattr(settings, attr_name, None):
                missing_configs.append(env_var_name)
        
        if missing_configs:
            raise ConfigurationError(f"Missing required configuration: {', '.join(missing_configs)}")
        
        return settings
        
    except Exception as e:
        if isinstance(e, ConfigurationError):
            raise
        raise ConfigurationError(f"Failed to load configuration: {e}")


# シングルトンインスタンス用
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """設定のシングルトンインスタンスを取得"""
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings
