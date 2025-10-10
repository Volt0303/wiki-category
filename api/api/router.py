"""
FastAPI router for the history chatbot API

履歴対応のチャットエンドポイントとヘルスチェックエンドポイント
"""
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import StreamingResponse
from typing import Dict, Any, List, Optional, AsyncIterator
import logging
import time
import uuid
import json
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
from api.dependencies import get_chatbot_service_dependency, verify_api_key
from services.chatbot_service import ChatbotService

# リクエストIDの管理
request_id_var: ContextVar[str] = ContextVar('request_id')

router = APIRouter(prefix="/api/v1", tags=["chat"])
logger = logging.getLogger(__name__)


def _prepare_request_data(
    request: ChatRequest,
    settings: Settings
) -> tuple[Dict[str, Any], Optional[List[Dict[str, str]]]]:
    """
    リクエストデータの準備（共通処理）
    
    Args:
        request: チャットリクエスト
        settings: アプリケーション設定
        
    Returns:
        tuple[config, history_dict]
    """
    config = settings.model_dump()
    
    history_dict = None
    if request.history:
        history_dict = [
            {"role": msg.role, "content": msg.content}
            for msg in request.history
        ]
    
    return config, history_dict


async def _generate_sse_stream(
    chatbot_service: ChatbotService,
    request: ChatRequest,
    config: Dict[str, Any],
    history_dict: Optional[List[Dict[str, str]]],
    request_id: str,
    trace_id: Optional[str]
) -> AsyncIterator[str]:
    """
    OpenAI 互換の SSE ストリームを生成
    
    Args:
        chatbot_service: チャットボットサービス
        request: チャットリクエスト
        config: 設定辞書
        history_dict: 会話履歴
        request_id: リクエストID
        trace_id: トレースID
        
    Yields:
        str: SSE 形式のチャンク
    """
    chat_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
    created = int(time.time())
    model = config.get('rag_model', 'gpt-4o-mini')
    
    try:
        # ストリーミング処理
        async for chunk in chatbot_service.process_query_stream(
            request.query,
            config,
            request.template_name or "default",
            history_dict,
            request.search_limit,
            request.search_threshold
        ):
            # OpenAI 互換形式のチャンクを生成
            chunk_data = {
                "id": chat_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{
                    "index": 0,
                    "delta": {"content": chunk},
                    "finish_reason": None
                }]
            }
            yield f"data: {json.dumps(chunk_data, ensure_ascii=False)}\n\n"
        
        # 終了チャンク
        final_chunk = {
            "id": chat_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {},
                "finish_reason": "stop"
            }]
        }
        yield f"data: {json.dumps(final_chunk, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"
        
        logger.info(
            "📤 Streaming completed",
            extra={'request_id': request_id, 'trace_id': trace_id}
        )
        
    except ChatbotError as e:
        logger.error(
            f"❌ Streaming failed: {e}",
            extra={'request_id': request_id, 'trace_id': trace_id}
        )
        error_data = {
            "error": {
                "message": str(e),
                "type": "chatbot_error",
                "code": "processing_failed"
            }
        }
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
    
    except Exception as e:
        logger.error(
            f"❌ Streaming failed (unexpected): {e}",
            extra={'request_id': request_id, 'trace_id': trace_id},
            exc_info=True
        )
        error_data = {
            "error": {
                "message": "内部サーバーエラー",
                "type": "internal_error"
            }
        }
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(verify_api_key)])
async def chat_endpoint(
    request: ChatRequest,
    http_request: Request = None,
    chatbot_service: ChatbotService = Depends(get_chatbot_service_dependency),
    settings: Settings = Depends(get_settings)
):
    """
    チャットエンドポイント（通常モード）
    
    Args:
        request: チャットリクエスト
        http_request: HTTPリクエスト
        chatbot_service: チャットボットサービス
        settings: アプリケーション設定
        
    Returns:
        ChatResponse: チャットレスポンス
    """
    # リクエストIDを生成・設定
    request_id = str(uuid.uuid4())
    request_id_var.set(request_id)
    
    # Cloud Loggingのトレース情報取得
    trace_header = http_request.headers.get('X-Cloud-Trace-Context', '') if http_request else ''
    trace_id = trace_header.split('/')[0] if trace_header else None
    
    # 構造化ログ出力
    logger.info(
        "📥 Chat request (non-streaming)",
        extra={
            'request_id': request_id,
            'trace_id': trace_id,
            'streaming': False,
            'query_length': len(request.query),
            'has_history': bool(request.history)
        }
    )
    
    # リクエストデータ準備
    config, history_dict = _prepare_request_data(request, settings)
    
    try:
        start_time = time.time()
        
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
            "📤 Response sent",
            extra={
                'request_id': request_id,
                'processing_time': processing_time,
                'source_count': len(result['sources'])
            }
        )
        
        return ChatResponse(**result)
        
    except ChatbotError as e:
        logger.error(f"❌ Chat failed: {e}", extra={'request_id': request_id})
        raise HTTPException(
            status_code=500, 
            detail={
                "error": "ChatbotError",
                "message": "チャットボット処理でエラーが発生しました",
                "detail": str(e)
            }
        )
    
    except Exception as e:
        logger.error(
            f"❌ Unexpected: {e}",
            extra={'request_id': request_id},
            exc_info=True
        )
        raise HTTPException(
            status_code=500, 
            detail={
                "error": "InternalServerError",
                "message": "内部サーバーエラーが発生しました"
            }
        )


@router.post(
    "/chat/stream",
    response_class=StreamingResponse,
    dependencies=[Depends(verify_api_key)],
    responses={
        200: {
            "description": "Server-Sent Events (SSE) ストリーム。OpenAI互換形式のチャンクを返します。",
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                        "description": "SSE形式のストリーム。各行は 'data: {json}' 形式で、最後に 'data: [DONE]' が送信されます。"
                    }
                }
            }
        }
    },
    response_model=None
)
async def chat_stream_endpoint(
    request: ChatRequest,
    http_request: Request = None,
    chatbot_service: ChatbotService = Depends(get_chatbot_service_dependency),
    settings: Settings = Depends(get_settings)
):
    """
    チャットストリーミングエンドポイント
    
    Args:
        request: チャットリクエスト
        http_request: HTTPリクエスト
        chatbot_service: チャットボットサービス
        settings: アプリケーション設定
        
    Returns:
        StreamingResponse: SSE形式のストリーミングレスポンス
    """
    # リクエストIDを生成・設定
    request_id = str(uuid.uuid4())
    request_id_var.set(request_id)
    
    # Cloud Loggingのトレース情報取得
    trace_header = http_request.headers.get('X-Cloud-Trace-Context', '') if http_request else ''
    trace_id = trace_header.split('/')[0] if trace_header else None
    
    # 構造化ログ出力
    logger.info(
        "📥 Chat request (streaming)",
        extra={
            'request_id': request_id,
            'trace_id': trace_id,
            'streaming': True,
            'query_length': len(request.query),
            'has_history': bool(request.history)
        }
    )
    
    # リクエストデータ準備
    config, history_dict = _prepare_request_data(request, settings)
    
    return StreamingResponse(
        _generate_sse_stream(
            chatbot_service, request, config, history_dict,
            request_id, trace_id
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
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


@router.post("/cache/clear", dependencies=[Depends(verify_api_key)])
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
