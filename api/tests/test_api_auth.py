"""
API認証機能のテスト

X-API-Key検証機能のテストケース
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from main import create_app
from core.config import Settings, get_settings
from api.dependencies import get_chatbot_service_dependency


@pytest.fixture
def mock_settings_auth_disabled():
    """認証無効の設定モック"""
    settings = MagicMock(spec=Settings)
    settings.enable_auth = False
    settings.internal_api_key = "test-api-key-12345"
    settings.environment = "development"
    settings.log_level = "INFO"
    settings.vector_search_limit = 5
    settings.vector_search_threshold = 0.4
    settings.model_dump.return_value = {
        "enable_auth": False,
        "internal_api_key": "test-api-key-12345",
        "environment": "development"
    }
    return settings


@pytest.fixture
def mock_settings_auth_enabled():
    """認証有効の設定モック"""
    settings = MagicMock(spec=Settings)
    settings.enable_auth = True
    settings.internal_api_key = "test-api-key-12345"
    settings.environment = "production"
    settings.log_level = "INFO"
    settings.vector_search_limit = 5
    settings.vector_search_threshold = 0.4
    settings.model_dump.return_value = {
        "enable_auth": True,
        "internal_api_key": "test-api-key-12345",
        "environment": "production"
    }
    return settings


@pytest.fixture
def mock_chatbot_service():
    """チャットボットサービスのモック"""
    from unittest.mock import AsyncMock
    
    service = MagicMock()
    
    # 非同期メソッドはAsyncMockを使用
    service.process_query = AsyncMock(return_value={
        "answer": "テスト回答",
        "sources": [],
        "enhanced_query": "テストクエリ"
    })
    service.health_check = AsyncMock(return_value={
        "status": "healthy",
        "chatbot_service": "available"
    })
    service.get_service_info = AsyncMock(return_value={
        "service": "chatbot",
        "version": "1.0.0"
    })
    service.clear_all_caches = MagicMock(return_value=None)
    
    return service


class TestAPIAuthenticationDisabled:
    """認証無効時のテスト (ENABLE_AUTH=false)"""
    
    def test_chat_without_api_key_auth_disabled(self, mock_settings_auth_disabled, mock_chatbot_service):
        """認証無効時: X-API-Keyなしでチャットエンドポイントにアクセス可能"""
        with patch('core.config.get_settings', return_value=mock_settings_auth_disabled):
            with patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
                app = create_app()
                client = TestClient(app)
                
                response = client.post(
                    "/api/v1/chat",
                    json={"query": "テストクエリ"}
                )
                
                assert response.status_code == 200
                assert "answer" in response.json()
    
    def test_chat_with_api_key_auth_disabled(self, mock_settings_auth_disabled, mock_chatbot_service):
        """認証無効時: X-API-Keyありでもアクセス可能（キーは無視される）"""
        with patch('core.config.get_settings', return_value=mock_settings_auth_disabled):
            with patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
                app = create_app()
                client = TestClient(app)
                
                response = client.post(
                    "/api/v1/chat",
                    json={"query": "テストクエリ"},
                    headers={"X-API-Key": "any-key"}
                )
                
                assert response.status_code == 200
                assert "answer" in response.json()
    
    def test_health_check_auth_disabled(self, mock_settings_auth_disabled, mock_chatbot_service):
        """認証無効時: ヘルスチェックエンドポイントは常にアクセス可能"""
        with patch('core.config.get_settings', return_value=mock_settings_auth_disabled):
            with patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
                app = create_app()
                client = TestClient(app)
                
                response = client.get("/api/v1/health")
                
                # ヘルスチェックは認証対象外なので常に200
                assert response.status_code == 200


class TestAPIAuthenticationEnabled:
    """認証有効時のテスト (ENABLE_AUTH=true)"""
    
    def test_chat_without_api_key_auth_enabled(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時: X-API-Keyなしでチャットエンドポイントにアクセス不可（401）"""
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: mock_settings_auth_enabled
        app.dependency_overrides[get_chatbot_service_dependency] = lambda: mock_chatbot_service
        
        client = TestClient(app)
        
        response = client.post(
            "/api/v1/chat",
            json={"query": "テストクエリ"}
        )
        
        assert response.status_code == 401
        assert "Unauthorized" in str(response.json())
        
        app.dependency_overrides.clear()
    
    def test_chat_with_invalid_api_key_auth_enabled(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時: 無効なX-API-Keyでチャットエンドポイントにアクセス不可（403）"""
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: mock_settings_auth_enabled
        app.dependency_overrides[get_chatbot_service_dependency] = lambda: mock_chatbot_service
        
        client = TestClient(app)
        
        response = client.post(
            "/api/v1/chat",
            json={"query": "テストクエリ"},
            headers={"X-API-Key": "invalid-key"}
        )
        
        assert response.status_code == 403
        assert "Forbidden" in str(response.json())
        
        app.dependency_overrides.clear()
    
    def test_chat_with_valid_api_key_auth_enabled(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時: 有効なX-API-Keyでチャットエンドポイントにアクセス可能（200）"""
        with patch('core.config.get_settings', return_value=mock_settings_auth_enabled):
            with patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
                app = create_app()
                client = TestClient(app)
                
                response = client.post(
                    "/api/v1/chat",
                    json={"query": "テストクエリ"},
                    headers={"X-API-Key": "test-api-key-12345"}
                )
                
                assert response.status_code == 200
                assert "answer" in response.json()
    
    def test_stream_without_api_key_auth_enabled(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時: X-API-Keyなしでストリームエンドポイントにアクセス不可（401）"""
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: mock_settings_auth_enabled
        app.dependency_overrides[get_chatbot_service_dependency] = lambda: mock_chatbot_service
        
        client = TestClient(app)
        
        response = client.post(
            "/api/v1/chat/stream",
            json={"query": "テストクエリ"}
        )
        
        assert response.status_code == 401
        
        app.dependency_overrides.clear()
    
    def test_cache_clear_without_api_key_auth_enabled(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時: X-API-Keyなしでキャッシュクリアエンドポイントにアクセス不可（401）"""
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: mock_settings_auth_enabled
        app.dependency_overrides[get_chatbot_service_dependency] = lambda: mock_chatbot_service
        
        client = TestClient(app)
        
        response = client.post("/api/v1/cache/clear")
        
        assert response.status_code == 401
        
        app.dependency_overrides.clear()
    
    def test_cache_clear_with_valid_api_key_auth_enabled(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時: 有効なX-API-Keyでキャッシュクリアエンドポイントにアクセス可能（200）"""
        mock_chatbot_service.clear_all_caches.return_value = None
        
        with patch('core.config.get_settings', return_value=mock_settings_auth_enabled):
            with patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
                app = create_app()
                client = TestClient(app)
                
                response = client.post(
                    "/api/v1/cache/clear",
                    headers={"X-API-Key": "test-api-key-12345"}
                )
                
                assert response.status_code == 200
                assert response.json()["status"] == "success"
    
    def test_health_check_no_auth_required(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時でも: ヘルスチェックエンドポイントは認証不要でアクセス可能"""
        with patch('core.config.get_settings', return_value=mock_settings_auth_enabled):
            with patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
                app = create_app()
                client = TestClient(app)
                
                # X-API-Keyなしでアクセス
                response = client.get("/api/v1/health")
                
                # ヘルスチェックは認証対象外なので常に200
                assert response.status_code == 200
    
    def test_info_no_auth_required(self, mock_settings_auth_enabled, mock_chatbot_service):
        """認証有効時でも: サービス情報エンドポイントは認証不要でアクセス可能"""
        # サービス情報メソッドが非同期レスポンスを返すように修正
        from unittest.mock import AsyncMock
        mock_chatbot_service.get_service_info = AsyncMock(return_value={
            "service": "chatbot",
            "version": "1.0.0",
            "components": {
                "query_enhancer": "available",
                "rag": "available",
                "database": "available"
            }
        })
        
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: mock_settings_auth_enabled
        app.dependency_overrides[get_chatbot_service_dependency] = lambda: mock_chatbot_service
        
        client = TestClient(app)
        
        # X-API-Keyなしでアクセス
        response = client.get("/api/v1/info")
        
        # サービス情報は認証対象外なので常に200
        assert response.status_code == 200
        
        app.dependency_overrides.clear()


class TestAPIKeyHeaderVariations:
    """X-API-Keyヘッダーのバリエーションテスト"""
    
    def test_api_key_case_sensitivity(self, mock_settings_auth_enabled, mock_chatbot_service):
        """X-API-Keyヘッダー名の大文字小文字は正しく処理される"""
        with patch('core.config.get_settings', return_value=mock_settings_auth_enabled):
            with patch('api.dependencies.get_chatbot_service_dependency', return_value=mock_chatbot_service):
                app = create_app()
                client = TestClient(app)
                
                # FastAPIは自動的にヘッダー名を正規化するため、これも動作するはず
                response = client.post(
                    "/api/v1/chat",
                    json={"query": "テストクエリ"},
                    headers={"x-api-key": "test-api-key-12345"}  # 小文字
                )
                
                assert response.status_code == 200
    
    def test_empty_api_key(self, mock_settings_auth_enabled, mock_chatbot_service):
        """空のX-API-Keyは401エラー"""
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: mock_settings_auth_enabled
        app.dependency_overrides[get_chatbot_service_dependency] = lambda: mock_chatbot_service
        
        client = TestClient(app)
        
        response = client.post(
            "/api/v1/chat",
            json={"query": "テストクエリ"},
            headers={"X-API-Key": ""}
        )
        
        assert response.status_code == 401
        
        app.dependency_overrides.clear()

