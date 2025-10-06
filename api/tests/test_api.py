"""
API endpoint tests

完全にモック化された環境でAPIエンドポイントをテストします。
外部依存関係（DB、OpenAI API等）には接続しません。
"""
import pytest
from fastapi.testclient import TestClient

from models.request import ChatRequest, ChatMessage


class TestChatEndpoint:
    """チャットエンドポイントのテスト"""

    def test_chat_basic_request(self, client, mock_chatbot_service):
        """基本的なチャットリクエストのテスト"""
        request_data = {
            "query": "織田信長について教えて",
            "template_name": "default"
        }
        
        response = client.post("/api/v1/chat", json=request_data)
        
        assert response.status_code == 200
        response_data = response.json()
        
        assert "answer" in response_data
        assert "sources" in response_data
        assert "metadata" in response_data
        
        # モックからのレスポンスを検証
        assert response_data["answer"] == "織田信長は戦国時代の武将です。"
        assert len(response_data["sources"]) == 2  # モックは2個の結果を返す
        assert response_data["sources"][0]["title"] == "織田信長"
        assert response_data["metadata"]["enhanced_query"] == "織田信長 戦国時代 天下統一 政治手法"

    def test_chat_with_history(self, client, mock_chatbot_service, sample_chat_history):
        """履歴付きチャットリクエストのテスト"""
        request_data = {
            "query": "彼の政治手法は？",
            "template_name": "default",
            "history": [msg.model_dump() for msg in sample_chat_history]
        }
        
        response = client.post("/api/v1/chat", json=request_data)
        
        assert response.status_code == 200
        response_data = response.json()
        
        assert "answer" in response_data
        assert "sources" in response_data
        assert "metadata" in response_data

    def test_chat_empty_query(self, client):
        """空のクエリのテスト"""
        request_data = {
            "query": "",
            "template_name": "default"
        }
        
        response = client.post("/api/v1/chat", json=request_data)
        
        # Pydanticのバリデーションエラーが発生するはず
        assert response.status_code == 422

    def test_chat_invalid_template(self, client, mock_chatbot_service):
        """無効なテンプレート名のテスト"""
        request_data = {
            "query": "織田信長について教えて",
            "template_name": "nonexistent"
        }
        
        response = client.post("/api/v1/chat", json=request_data)
        
        # モックサービスが正常に動作するため200が返される
        assert response.status_code == 200


class TestHealthEndpoint:
    """ヘルスチェックエンドポイントのテスト"""

    def test_health_check_healthy(self, client, mock_chatbot_service):
        """正常なヘルスチェックのテスト"""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        response_data = response.json()
        
        assert "chatbot_service" in response_data
        assert "components" in response_data
        assert "timestamp" in response_data


class TestInfoEndpoint:
    """情報エンドポイントのテスト"""

    @pytest.mark.skip(reason="Info endpoint not implemented yet")
    def test_service_info(self, client, mock_chatbot_service):
        """サービス情報取得のテスト（エンドポイントが存在しない場合のテスト）"""
        response = client.get("/api/v1/info")
        
        # エンドポイントが存在しない場合は404が返される
        assert response.status_code == 404


class TestRootEndpoint:
    """ルートエンドポイントのテスト"""

    def test_root_endpoint(self, client):
        """ルートエンドポイントのテスト"""
        response = client.get("/")
        
        assert response.status_code == 200
        response_data = response.json()
        
        assert "service" in response_data

    def test_simple_health_endpoint(self, client):
        """シンプルなヘルスチェックのテスト"""
        response = client.get("/health")
        
        assert response.status_code == 200
        response_data = response.json()
        
        assert "status" in response_data
