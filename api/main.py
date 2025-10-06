"""
FastAPI main application

歴史チャットボットAPIのメインアプリケーション
tmp_refのロジックを踏襲し、環境別ログ設定と依存性注入を統合
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from pathlib import Path

from core.config import get_settings
from core.logging_config import setup_logger, setup_external_loggers
from core.exceptions import ConfigurationError
from api.router import router
from api.dependencies import initialize_services, cleanup_services

# ログディレクトリの確保
Path("logs").mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    アプリケーションライフサイクル管理
    起動時と終了時の処理を定義
    """
    # 起動時処理
    try:
        # 設定読み込み
        settings = get_settings()
        
        # ログ設定
        logger = setup_logger(
            "main", 
            level=settings.log_level,
            environment=settings.environment
        )
        
        # 各サービスのログ設定も初期化
        setup_logger("api.router", level=settings.log_level, environment=settings.environment)
        setup_logger("api.dependencies", level=settings.log_level, environment=settings.environment)
        setup_logger("services.chatbot_service", level=settings.log_level, environment=settings.environment)
        setup_logger("services.query_enhancer", level=settings.log_level, environment=settings.environment)
        setup_logger("services.embedding_service", level=settings.log_level, environment=settings.environment)
        setup_logger("services.rag_service", level=settings.log_level, environment=settings.environment)
        setup_logger("services.template_service", level=settings.log_level, environment=settings.environment)
        setup_logger("database.connection", level=settings.log_level, environment=settings.environment)
        
        setup_external_loggers()
        
        logger.info("🚀 Starting History Chatbot API")
        logger.info(f"🌍 Environment: {settings.environment}")
        logger.info(f"📝 Log destination: {settings.log_destination}")
        logger.info(f"🔧 Vector search config: limit={settings.vector_search_limit}, threshold={settings.vector_search_threshold}")
        
        # Cloud Run環境の検出
        if settings.is_cloud_run:
            logger.info("🌤️ Running on Cloud Run, logs will be sent to Cloud Logging")
        
        # 全サービス初期化
        init_result = await initialize_services()
        logger.info(f"✅ Service initialization completed: {init_result['status']}")
        
        # アプリケーション状態に設定を保存
        app.state.settings = settings
        app.state.logger = logger
        
        # 開発用のデバッグ情報表示
        if settings.environment == "development":
            logger.info("🔧 Development mode debug info:")
            logger.info(f"   - Template directory: templates")
            logger.info(f"   - Log directory: logs")
            logger.info(f"   - Enhancement model: {settings.enhancement_model}")
            logger.info(f"   - RAG model: {settings.rag_model}")
            logger.info(f"   - Vector search: limit={settings.vector_search_limit}, threshold={settings.vector_search_threshold}")
        
        logger.info("🎉 History Chatbot API started successfully")
        
    except ConfigurationError as e:
        print(f"❌ Configuration error during startup: {e}")
        raise
    except Exception as e:
        print(f"❌ Unexpected error during startup: {e}")
        raise
    
    yield
    
    # 終了時処理
    try:
        logger = getattr(app.state, 'logger', None)
        if logger:
            logger.info("🛑 Shutting down History Chatbot API")
        
        # サービスクリーンアップ
        await cleanup_services()
        
        if logger:
            logger.info("✅ History Chatbot API shutdown completed")
        
    except Exception as e:
        if logger:
            logger.error(f"❌ Error during shutdown: {e}")
        else:
            print(f"❌ Error during shutdown: {e}")


def create_app() -> FastAPI:
    """FastAPIアプリケーションを作成"""
    
    app = FastAPI(
        title="History Chatbot API",
        description="RAG-based History Chatbot API using Japanese Wikipedia",
        version="1.0.0",
        lifespan=lifespan,
        # OpenAPI設定
        openapi_tags=[
            {
                "name": "chat",
                "description": "チャットボット関連のエンドポイント"
            }
        ]
    )
    
    # CORS設定
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 本番環境では適切に制限する
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # ルーター登録
    app.include_router(router)
    
    # グローバル例外ハンドラー
    @app.exception_handler(ConfigurationError)
    async def configuration_error_handler(request, exc):
        return JSONResponse(
            status_code=500,
            content={
                "error": "ConfigurationError",
                "message": "設定エラーが発生しました",
                "detail": str(exc)
            }
        )
    
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        logger = getattr(app.state, 'logger', None)
        if logger:
            logger.error(f"❌ Unhandled exception: {exc}", exc_info=True)
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "InternalServerError", 
                "message": "予期しないエラーが発生しました",
                "detail": "システム管理者にお問い合わせください"
            }
        )
    
    # ルートエンドポイント
    @app.get("/")
    async def root():
        """ルートエンドポイント"""
        return {
            "service": "History Chatbot API",
            "version": "1.0.0",
            "description": "RAG-based History Chatbot using Japanese Wikipedia",
            "endpoints": {
                "chat": "/api/v1/chat",
                "health": "/api/v1/health", 
                "info": "/api/v1/info",
                "docs": "/docs",
                "openapi": "/openapi.json"
            }
        }
    
    # ヘルスチェック用シンプルエンドポイント
    @app.get("/health")
    async def simple_health():
        """シンプルなヘルスチェック"""
        return {"status": "healthy", "service": "history-chatbot"}
    
    return app


# アプリケーションインスタンス作成
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    # 設定読み込み
    try:
        settings = get_settings()
        
        # 開発サーバー起動
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=settings.port,
            reload=True if settings.environment == "development" else False,
            log_level=settings.log_level.lower()
        )
        
    except ConfigurationError as e:
        print(f"❌ Configuration error: {e}")
        exit(1)
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        exit(1)
