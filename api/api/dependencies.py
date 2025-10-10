"""
Dependency injection configuration for FastAPI

サービス層の依存性注入を管理
"""
from functools import lru_cache
from typing import Dict, Any
import logging
from fastapi import Header, HTTPException, status, Depends
from core.config import Settings, get_settings
from core.exceptions import ConfigurationError
from services.template_service import TemplateService
from services.embedding_service import EmbeddingService
from services.query_enhancer import QueryEnhancerService
from services.rag_service import RAGService
from services.chatbot_service import ChatbotService
from database.connection import AsyncVectorDBService

logger = logging.getLogger(__name__)


# API認証用の依存関数
async def verify_api_key(
    x_api_key: str = Header(None, alias="X-API-Key"),
    settings: Settings = Depends(get_settings)
) -> None:
    """
    X-API-Keyヘッダーを検証
    
    Args:
        x_api_key: リクエストヘッダーのX-API-Key
        settings: アプリケーション設定
        
    Raises:
        HTTPException: 認証が有効で、キーが無効または存在しない場合
    """
    # 認証が無効の場合はスキップ
    if not settings.enable_auth:
        logger.debug("🔓 API authentication is disabled (ENABLE_AUTH=false)")
        return
    
    # 認証が有効な場合
    logger.debug("🔐 API authentication is enabled (ENABLE_AUTH=true)")
    
    if not x_api_key or x_api_key.strip() == "":
        logger.warning("⚠️  X-API-Key header is missing or empty")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": "Unauthorized",
                "message": "X-API-Key header is required"
            }
        )
    
    if x_api_key != settings.internal_api_key:
        logger.warning(f"⚠️  Invalid API key provided")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "Forbidden",
                "message": "Invalid API key"
            }
        )
    
    logger.debug("✅ API key validation passed")


# サービスインスタンスのキャッシュ
_template_service: TemplateService = None
_embedding_service: EmbeddingService = None
_query_enhancer_service: QueryEnhancerService = None
_rag_service: RAGService = None
_vector_db_service: AsyncVectorDBService = None
_chatbot_service: ChatbotService = None


@lru_cache()
def get_template_service() -> TemplateService:
    """テンプレートサービスのシングルトンインスタンスを取得"""
    global _template_service
    if _template_service is None:
        _template_service = TemplateService()
        logger.info("🔧 Template service dependency created")
    return _template_service


@lru_cache()
def get_embedding_service() -> EmbeddingService:
    """埋め込みサービスのシングルトンインスタンスを取得"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
        logger.info("🔧 Embedding service dependency created")
    return _embedding_service


def get_query_enhancer_service(
    template_service: TemplateService = None
) -> QueryEnhancerService:
    """クエリ拡張サービスのシングルトンインスタンスを取得"""
    global _query_enhancer_service
    if _query_enhancer_service is None:
        if template_service is None:
            template_service = get_template_service()
        _query_enhancer_service = QueryEnhancerService(template_service)
        logger.info("🔧 Query enhancer service dependency created")
    return _query_enhancer_service


def get_rag_service(
    template_service: TemplateService = None
) -> RAGService:
    """RAGサービスのシングルトンインスタンスを取得"""
    global _rag_service
    if _rag_service is None:
        if template_service is None:
            template_service = get_template_service()
        _rag_service = RAGService(template_service)
        logger.info("🔧 RAG service dependency created")
    return _rag_service


async def get_vector_db_service(
    settings: Settings = None
) -> AsyncVectorDBService:
    """ベクトルDBサービスのシングルトンインスタンスを取得"""
    global _vector_db_service
    if _vector_db_service is None:
        if settings is None:
            settings = get_settings()
        
        config = settings.model_dump()
        _vector_db_service = AsyncVectorDBService(config)
        
        # 接続プールを初期化
        await _vector_db_service.initialize_pool()
        logger.info("🔧 Vector DB service dependency created and initialized")
    
    return _vector_db_service


async def get_chatbot_service(
    settings: Settings = None
) -> ChatbotService:
    """チャットボットサービスのシングルトンインスタンスを取得"""
    global _chatbot_service
    if _chatbot_service is None:
        if settings is None:
            settings = get_settings()
        
        # 依存サービスを取得
        template_service = get_template_service()
        embedding_service = get_embedding_service()
        query_enhancer_service = get_query_enhancer_service(template_service)
        rag_service = get_rag_service(template_service)
        vector_db_service = await get_vector_db_service(settings)
        
        _chatbot_service = ChatbotService(
            query_enhancer=query_enhancer_service,
            embedding_service=embedding_service,
            rag_service=rag_service,
            vector_db_service=vector_db_service
        )
        logger.info("🔧 Chatbot service dependency created")
    
    return _chatbot_service


# FastAPI依存性注入用のヘルパー関数
async def get_chatbot_service_dependency() -> ChatbotService:
    """FastAPI依存性注入用のチャットボットサービス取得"""
    return await get_chatbot_service()


def get_config_dict(settings: Settings = None) -> Dict[str, Any]:
    """設定辞書を取得"""
    if settings is None:
        settings = get_settings()
    return settings.model_dump()


# アプリケーション初期化用の関数
async def initialize_services() -> Dict[str, Any]:
    """
    全サービスを初期化
    アプリケーション起動時に呼び出される
    """
    logger.info("🚀 Initializing all services...")
    
    try:
        # 設定を読み込み
        settings = get_settings()
        logger.info("✅ Settings loaded")
        
        # 各サービスを初期化
        template_service = get_template_service()
        embedding_service = get_embedding_service()
        query_enhancer_service = get_query_enhancer_service(template_service)
        rag_service = get_rag_service(template_service)
        vector_db_service = await get_vector_db_service(settings)
        chatbot_service = await get_chatbot_service(settings)
        
        logger.info("✅ All services initialized successfully")
        
        return {
            "status": "success",
            "services": {
                "template": "initialized",
                "embedding": "initialized", 
                "query_enhancer": "initialized",
                "rag": "initialized",
                "vector_db": "initialized",
                "chatbot": "initialized"
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Service initialization failed: {e}")
        raise ConfigurationError(f"Service initialization failed: {e}")


async def cleanup_services():
    """
    全サービスのクリーンアップ
    アプリケーション終了時に呼び出される
    """
    global _vector_db_service
    
    logger.info("🧹 Cleaning up services...")
    
    try:
        # データベース接続プールを閉じる
        if _vector_db_service:
            await _vector_db_service.close()
            logger.info("✅ Vector DB service cleaned up")
        
        # キャッシュをクリア（サービスに該当メソッドがある場合のみ）
        if _chatbot_service and hasattr(_chatbot_service, 'clear_all_caches'):
            _chatbot_service.clear_all_caches()
            logger.info("✅ Service caches cleared")
        
        logger.info("✅ All services cleaned up successfully")
        
    except Exception as e:
        logger.error(f"❌ Service cleanup failed: {e}")


# 開発・テスト用のヘルパー関数
def reset_all_services():
    """
    全サービスインスタンスをリセット
    テスト時に使用
    """
    global _template_service, _embedding_service, _query_enhancer_service
    global _rag_service, _vector_db_service, _chatbot_service
    
    _template_service = None
    _embedding_service = None
    _query_enhancer_service = None
    _rag_service = None
    _vector_db_service = None
    _chatbot_service = None
    
    # lru_cacheもクリア
    get_template_service.cache_clear()
    get_embedding_service.cache_clear()
    
    logger.info("🔄 All service instances reset")
