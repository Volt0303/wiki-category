"""
FastAPI router for the history chatbot API

履歴対応のチャットエンドポイントとヘルスチェックエンドポイント
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import Dict, Any
import logging
import time
import uuid
from contextvars import ContextVar

from models.request import ChatRequest
from models.response import (
    ChatResponse, 
    HealthCheckResponse, 
    ServiceInfoResponse, 
    ErrorResponse
)
from core.config import Settings, get_settings
from core.exceptions import ChatbotError, ConfigurationError
from api.dependencies import get_chatbot_service_dependency
from services.chatbot_service import ChatbotService

# リクエストIDの管理
request_id_var: ContextVar[str] = ContextVar('request_id')

router = APIRouter(prefix="/api/v1", tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    http_request: Request,
    chatbot_service: ChatbotService = Depends(get_chatbot_service_dependency),
    settings: Settings = Depends(get_settings)
) -> ChatResponse:
    """
    歴史チャットボットのメインエンドポイント
    履歴対応のシンプルで高速な処理
    """
    # リクエストIDを生成・設定
    request_id = str(uuid.uuid4())
    request_id_var.set(request_id)
    
    # Cloud Loggingのトレース情報取得
    trace_header = http_request.headers.get('X-Cloud-Trace-Context', '')
    trace_id = trace_header.split('/')[0] if trace_header else None
    
    # 構造化ログ出力
    logger.info(
        "📥 Chat request received",
        extra={
            'request_id': request_id,
            'trace_id': trace_id,
            'query_length': len(request.query),
            'has_history': bool(request.history),
            'history_length': len(request.history) if request.history else 0,
            'template_name': request.template_name,
            'search_limit': request.search_limit,
            'search_threshold': request.search_threshold
        }
    )
    
    try:
        start_time = time.time()
        
        # 設定を辞書形式に変換
        config = settings.model_dump()
        
        # 履歴を辞書形式に変換（サービス層で使用するため）
        history_dict = None
        if request.history:
            history_dict = [
                {
                    "role": msg.role,
                    "content": msg.content
                }
                for msg in request.history
            ]
        
        # クエリ処理
        result = await chatbot_service.process_query(
            request.query, 
            config,
            request.template_name or "default",
            history_dict,
            request.search_limit,
            request.search_threshold
        )
        
        processing_time = time.time() - start_time
        
        logger.info(
            "📤 Chat response sent",
            extra={
                'request_id': request_id,
                'trace_id': trace_id,
                'processing_time': processing_time,
                'source_count': len(result['sources']),
                'answer_length': len(result['answer']),
                'enhanced_query_length': len(result['metadata']['enhanced_query'])
            }
        )
        
        return ChatResponse(**result)
        
    except ChatbotError as e:
        processing_time = time.time() - start_time
        logger.error(
            "❌ Chat request failed (ChatbotError)",
            extra={
                'request_id': request_id,
                'trace_id': trace_id,
                'processing_time': processing_time,
                'error_type': type(e).__name__,
                'error_message': str(e)
            }
        )
        raise HTTPException(
            status_code=500, 
            detail={
                "error": "ChatbotError",
                "message": "チャットボット処理でエラーが発生しました",
                "detail": str(e)
            }
        )
    
    except Exception as e:
        processing_time = time.time() - start_time
        logger.error(
            "❌ Chat request failed (Unexpected)",
            extra={
                'request_id': request_id,
                'trace_id': trace_id,
                'processing_time': processing_time,
                'error_type': type(e).__name__,
                'error_message': str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=500, 
            detail={
                "error": "InternalServerError",
                "message": "内部サーバーエラーが発生しました",
                "detail": "システム管理者にお問い合わせください"
            }
        )


@router.get("/health", response_model=HealthCheckResponse)
async def health_check_endpoint(
    chatbot_service: ChatbotService = Depends(get_chatbot_service_dependency),
    settings: Settings = Depends(get_settings)
) -> HealthCheckResponse:
    """
    サービスヘルスチェックエンドポイント
    """
    logger.info("🔍 Health check requested")
    
    try:
        config = settings.model_dump()
        health_status = await chatbot_service.health_check(config)
        
        logger.info(f"✅ Health check completed: {health_status['chatbot_service']}")
        return HealthCheckResponse(**health_status)
        
    except Exception as e:
        logger.error(f"❌ Health check failed: {e}")
        raise HTTPException(
            status_code=503,
            detail={
                "error": "HealthCheckError",
                "message": "ヘルスチェックに失敗しました",
                "detail": str(e)
            }
        )


@router.get("/info", response_model=ServiceInfoResponse)
async def service_info_endpoint(
    chatbot_service: ChatbotService = Depends(get_chatbot_service_dependency)
) -> ServiceInfoResponse:
    """
    サービス情報取得エンドポイント
    """
    logger.info("📊 Service info requested")
    
    try:
        service_info = await chatbot_service.get_service_info()
        logger.info("✅ Service info retrieved")
        return ServiceInfoResponse(**service_info)
        
    except Exception as e:
        logger.error(f"❌ Service info retrieval failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "ServiceInfoError", 
                "message": "サービス情報の取得に失敗しました",
                "detail": str(e)
            }
        )


@router.post("/cache/clear")
async def clear_cache_endpoint(
    chatbot_service: ChatbotService = Depends(get_chatbot_service_dependency)
) -> Dict[str, str]:
    """
    サービスキャッシュクリアエンドポイント（管理用）
    """
    logger.info("🗑️ Cache clear requested")
    
    try:
        chatbot_service.clear_all_caches()
        logger.info("✅ All caches cleared")
        return {"status": "success", "message": "All caches cleared successfully"}
        
    except Exception as e:
        logger.error(f"❌ Cache clear failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "CacheClearError",
                "message": "キャッシュクリアに失敗しました", 
                "detail": str(e)
            }
        )


# 将来の拡張用エンドポイント（現在は無効化）
# @router.post("/chat/batch", response_model=List[ChatResponse])
# async def batch_chat_endpoint(
#     requests: List[ChatRequest],
#     chatbot_service: ChatbotService = Depends(get_chatbot_service_dependency),
#     settings: Settings = Depends(get_settings)
# ) -> List[ChatResponse]:
#     """複数質問の並行処理エンドポイント（将来拡張用）"""
#     pass
