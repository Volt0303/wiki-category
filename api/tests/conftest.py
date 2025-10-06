"""
Test fixtures and configuration

完全にモック化されたテスト環境を提供し、外部依存関係（DB、OpenAI API等）には接続しません。
"""
import pytest
import sys
import os
from unittest.mock import MagicMock, AsyncMock, patch
from httpx import AsyncClient
from fastapi.testclient import TestClient

from main import app
from core.config import Settings
from database.connection import AsyncVectorDBService
from services.template_service import TemplateService
from services.embedding_service import EmbeddingService
from services.query_enhancer import QueryEnhancerService
from services.rag_service import RAGService
from services.chatbot_service import ChatbotService
from models.request import ChatMessage


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture
def mock_settings():
    """モック設定オブジェクト - 実際の.env.dbファイルは読み込まない"""
    return Settings(
        # データベース設定（テスト用ダミー値）
        vector_db_host="mock_host",
        vector_db_port=5432,
        vector_db_name="mock_db",
        vector_db_user="mock_user",
        vector_db_password="mock_password",
        vector_db_table="mock_table",
        
        # OpenAI設定（テスト用ダミー値）
        openai_api_key="mock_api_key",
        
        # モデル設定
        enhancement_model="mock_enhancement_model",
        enhancement_temperature=0.1,
        rag_model="mock_rag_model",
        rag_temperature=0.3,
        rag_max_tokens=2000,
        
        # 検索設定
        vector_search_limit=5,
        vector_search_threshold=0.4,
        
        # ログ設定
        environment="test",
        log_level="DEBUG",
        log_destination="stdout"
    )


@pytest.fixture
def test_config(mock_settings):
    """テスト用設定辞書"""
    return mock_settings.model_dump()


@pytest.fixture
def sample_chat_history():
    """テスト用チャット履歴"""
    return [
        ChatMessage(role="user", content="織田信長について教えて"),
        ChatMessage(role="assistant", content="織田信長（1534年-1582年）は戦国時代の武将で...")
    ]


@pytest.fixture
def mock_template_service():
    """モックテンプレートサービス"""
    mock = MagicMock()  # specを削除してより柔軟なモックにする
    
    # システムプロンプトのモック
    mock.load_system_prompt.return_value = "クエリを拡張してください。"
    
    # RAGプロンプトのモック
    mock.load_rag_prompt.return_value = "検索結果を基に回答してください。"
    
    return mock


@pytest.fixture
def mock_embedding_service():
    """モック埋め込みサービス"""
    mock = MagicMock()
    
    # 埋め込み生成のモック（1536次元のダミーベクトル）
    mock.generate_embedding = AsyncMock(return_value=[0.1] * 1536)
    
    # モデル情報のモック
    mock.get_model_info = AsyncMock(return_value={
        "model": "text-embedding-3-small",
        "dimensions": 1536
    })
    
    return mock


@pytest.fixture
def mock_vector_db_service():
    """モックベクトルDBサービス"""
    mock = MagicMock()
    
    # 類似度検索のモック
    mock.search_similar_documents = AsyncMock(return_value=[
        ("織田信長は戦国時代の武将で...", "織田信長", "https://ja.wikipedia.org/wiki/織田信長", 0.85),
        ("本能寺の変について...", "本能寺の変", "https://ja.wikipedia.org/wiki/本能寺の変", 0.75)
    ])
    
    # ヘルスチェックのモック
    mock.health_check = AsyncMock(return_value={
        "status": "healthy",
        "connection_pool": {"active": 5, "idle": 15}
    })
    
    # 初期化・終了処理のモック
    mock.initialize_pool = AsyncMock()
    mock.close = AsyncMock()
    
    return mock


@pytest.fixture
def mock_query_enhancer():
    """モッククエリ拡張サービス"""
    mock = MagicMock()
    
    # クエリ拡張のモック
    mock.enhance_query = AsyncMock(return_value="織田信長 戦国時代 天下統一 政治手法")
    
    # テスト用メソッドのモック
    mock.test_enhancement = AsyncMock(return_value=True)
    
    return mock


@pytest.fixture
def mock_rag_service():
    """モックRAGサービス"""
    mock = MagicMock()
    
    # RAG回答生成のモック
    mock.generate_answer = AsyncMock(return_value="織田信長は戦国時代の武将です。")
    
    # 検索結果フォーマットのモック
    mock._format_search_results = MagicMock(return_value="タイトル: 織田信長\nURL: https://ja.wikipedia.org/wiki/織田信長\n内容: 織田信長は戦国時代の武将で...")
    
    # テスト用メソッドのモック
    mock.test_generation = AsyncMock(return_value=True)
    
    return mock


@pytest.fixture
def mock_chatbot_service(
    mock_query_enhancer,
    mock_embedding_service, 
    mock_rag_service,
    mock_vector_db_service
):
    """モックチャットボットサービス"""
    mock = MagicMock()
    
    # メイン処理のモック
    mock.process_query = AsyncMock(return_value={
        "answer": "織田信長は戦国時代の武将です。",
        "sources": [
            {
                "title": "織田信長",
                "url": "https://ja.wikipedia.org/wiki/織田信長",
                "similarity": 0.85
            }
        ],
        "metadata": {
            "enhanced_query": "織田信長 戦国時代",
            "source_count": 1,
            "processing_time": 1.5,
            "search_limit": 5,
            "search_threshold": 0.4,
            "template_name": "default",
            "has_history": False
        }
    })
    
    # ヘルスチェックのモック
    mock.health_check = AsyncMock(return_value={
        "chatbot_service": "healthy",
        "components": {
            "database": {"status": "healthy"},
            "embedding": {"status": "healthy"},
            "query_enhancer": {"status": "healthy"},
            "rag": {"status": "healthy"}
        },
        "timestamp": 1234567890.0
    })
    
    # サービス情報のモック
    mock.get_service_info = AsyncMock(return_value={
        "service": "history_chatbot",
        "version": "1.0.0",
        "components": {
            "query_enhancer": {"cached_clients": 1},
            "embedding": {"model": "text-embedding-3-small"}
        }
    })
    
    return mock


@pytest.fixture
def client():
    """テストクライアント"""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """非同期テストクライアント"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture(autouse=True)
def mock_dependencies(
    mock_settings,
    mock_template_service,
    mock_embedding_service,
    mock_vector_db_service,
    mock_query_enhancer,
    mock_rag_service,
    mock_chatbot_service
):
    """
    テスト実行時に自動的に依存関係をモックに置き換える
    外部サービス（DB、OpenAI API等）への実際の接続を防ぐ
    """
    with patch('core.config.load_settings', return_value=mock_settings), \
         patch('api.dependencies.get_settings', return_value=mock_settings), \
         patch('api.dependencies.get_template_service', return_value=mock_template_service), \
         patch('api.dependencies.get_embedding_service', return_value=mock_embedding_service), \
         patch('api.dependencies.get_vector_db_service', return_value=mock_vector_db_service), \
         patch('api.dependencies.get_query_enhancer_service', return_value=mock_query_enhancer), \
         patch('api.dependencies.get_rag_service', return_value=mock_rag_service), \
         patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
        
        # アプリケーションの状態もモック化
        app.state.db_service = mock_vector_db_service
        
        yield
        
        # クリーンアップ
        if hasattr(app.state, 'db_service'):
            delattr(app.state, 'db_service')