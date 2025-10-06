"""
Pydantic models for API responses
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Optional


class SourceInfo(BaseModel):
    """検索結果の情報源"""
    title: str = Field(..., description="記事のタイトル")
    url: str = Field(..., description="記事のURL")
    similarity: float = Field(..., ge=0.0, le=1.0, description="類似度スコア")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "織田信長",
                "url": "https://ja.wikipedia.org/wiki/織田信長",
                "similarity": 0.85
            }
        }
    )


class ResponseMetadata(BaseModel):
    """レスポンスのメタデータ"""
    enhanced_query: str = Field(..., description="拡張されたクエリ")
    source_count: int = Field(..., ge=0, description="検索結果の件数")
    processing_time: float = Field(..., ge=0.0, description="処理時間（秒）")
    search_limit: int = Field(..., ge=1, le=20, description="使用した検索件数制限")
    search_threshold: float = Field(..., ge=0.0, le=1.0, description="使用した類似度閾値")
    template_name: str = Field(..., description="使用したテンプレート名")
    has_history: bool = Field(..., description="会話履歴が使用されたかどうか")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "enhanced_query": "織田信長 政治手法 戦国時代 天下統一",
                "source_count": 3,
                "processing_time": 2.5,
                "search_limit": 5,
                "search_threshold": 0.4,
                "template_name": "default",
                "has_history": True
            }
        }
    )


class ChatResponse(BaseModel):
    """チャットレスポンスモデル"""
    answer: str = Field(..., description="AI生成の回答")
    sources: List[SourceInfo] = Field(..., description="参考にした情報源")
    metadata: ResponseMetadata = Field(..., description="処理に関するメタデータ")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "answer": "織田信長の政治手法は、従来の慣習にとらわれない革新的なものでした...",
                "sources": [
                    {
                        "title": "織田信長",
                        "url": "https://ja.wikipedia.org/wiki/織田信長",
                        "similarity": 0.85
                    }
                ],
                "metadata": {
                    "enhanced_query": "織田信長 政治手法 戦国時代 天下統一",
                    "source_count": 3,
                    "processing_time": 2.5,
                    "search_limit": 5,
                    "search_threshold": 0.4,
                    "template_name": "default",
                    "has_history": True
                }
            }
        }
    )


class HealthCheckResponse(BaseModel):
    """ヘルスチェックレスポンス"""
    chatbot_service: str = Field(..., description="サービス全体のステータス")
    components: Dict[str, Dict[str, Any]] = Field(..., description="各コンポーネントのステータス")
    timestamp: float = Field(..., description="チェック実行時刻")
    error: Optional[str] = Field(default=None, description="エラーメッセージ（存在する場合）")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "chatbot_service": "healthy",
                "components": {
                    "database": {
                        "status": "healthy",
                        "details": {
                            "database_connected": True,
                            "table_exists": True
                        }
                    },
                    "embedding": {
                        "status": "healthy",
                        "model_info": {
                            "model": "text-embedding-3-small",
                            "api_key_configured": True
                        }
                    }
                },
                "timestamp": 1704067200.0
            }
        }
    )


class ServiceInfoResponse(BaseModel):
    """サービス情報レスポンス"""
    service: str = Field(..., description="サービス名")
    version: str = Field(..., description="バージョン")
    components: Dict[str, Any] = Field(..., description="コンポーネント情報")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "service": "history_chatbot",
                "version": "1.0.0",
                "components": {
                    "query_enhancer": {
                        "cached_clients": 1
                    },
                    "embedding": {
                        "model": "text-embedding-3-small"
                    }
                }
            }
        }
    )


class ErrorResponse(BaseModel):
    """エラーレスポンス"""
    error: str = Field(..., description="エラーの種類")
    message: str = Field(..., description="エラーメッセージ")
    detail: Optional[str] = Field(default=None, description="詳細情報")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "ChatbotError",
                "message": "Query processing failed",
                "detail": "Database connection timeout"
            }
        }
    )
