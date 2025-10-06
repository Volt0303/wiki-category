"""
Pydantic models for API requests

履歴対応のチャットリクエストモデル
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime


class ChatMessage(BaseModel):
    """単一のチャットメッセージ"""
    role: str = Field(..., description="user or assistant")
    content: str = Field(..., description="メッセージ内容")
    timestamp: Optional[datetime] = Field(default=None, description="メッセージのタイムスタンプ")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "role": "user",
                "content": "織田信長について教えて",
                "timestamp": "2024-01-01T12:00:00Z"
            }
        }
    )


class ChatRequest(BaseModel):
    """チャットリクエストモデル（履歴対応）"""
    query: str = Field(
        ..., 
        min_length=1, 
        max_length=1000,
        description="ユーザーの質問（日本語）"
    )
    template_name: Optional[str] = Field(
        default="default",
        description="使用するRAGテンプレート"
    )
    history: Optional[List[ChatMessage]] = Field(
        default=None, 
        description="会話履歴（直近6件程度を推奨）"
    )
    
    # 将来の拡張用（現在は未使用）
    search_limit: Optional[int] = Field(
        default=None, 
        ge=1, 
        le=20, 
        description="検索結果の最大件数（環境変数をオーバーライド）"
    )
    search_threshold: Optional[float] = Field(
        default=None, 
        ge=0.0, 
        le=1.0, 
        description="類似度閾値（環境変数をオーバーライド）"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "彼の政治手法の特徴は？",
                "template_name": "default",
                "history": [
                    {
                        "role": "user",
                        "content": "織田信長について教えて"
                    },
                    {
                        "role": "assistant", 
                        "content": "織田信長（1534年-1582年）は戦国時代の武将で..."
                    }
                ]
            }
        }
    )
