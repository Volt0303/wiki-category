"""
Streaming functionality tests

ストリーミング機能の単体テストを実装します。
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import List, Tuple, Dict, Any

from services.rag_service import RAGService
from services.chatbot_service import ChatbotService
from core.exceptions import ChatbotError


class TestRAGServiceStreaming:
    """RAGService のストリーミング機能テスト"""
    
    @pytest.fixture
    def mock_template_service(self):
        """モックテンプレートサービス"""
        mock = MagicMock()
        mock.load_rag_prompt.return_value = "あなたは親切なアシスタントです。"
        return mock
    
    @pytest.fixture
    def rag_service(self, mock_template_service):
        """RAGServiceインスタンス"""
        return RAGService(template_service=mock_template_service)
    
    @pytest.fixture
    def sample_search_results(self) -> List[Tuple[str, str, str, float]]:
        """サンプル検索結果"""
        return [
            (
                "織田信長（1534年-1582年）は戦国時代の武将です。",
                "織田信長",
                "https://ja.wikipedia.org/wiki/織田信長",
                0.85
            ),
            (
                "本能寺の変で明智光秀に討たれました。",
                "本能寺の変",
                "https://ja.wikipedia.org/wiki/本能寺の変",
                0.78
            )
        ]
    
    @pytest.fixture
    def sample_config(self) -> Dict[str, Any]:
        """サンプル設定"""
        return {
            'openai_api_key': 'test-api-key',
            'rag_model': 'gpt-4o-mini',
            'rag_temperature': 0.3,
            'rag_max_tokens': 2000
        }
    
    @pytest.mark.asyncio
    async def test_generate_answer_stream_basic(
        self, 
        rag_service, 
        sample_search_results, 
        sample_config
    ):
        """基本的なストリーミング生成のテスト"""
        # モッククライアントの作成
        mock_client = AsyncMock()
        
        # ストリーミングレスポンスをモック
        async def mock_astream(*args, **kwargs):
            chunks = ["織田", "信長", "は", "戦国", "時代", "の", "武将", "です。"]
            for chunk_text in chunks:
                mock_chunk = MagicMock()
                mock_chunk.content = chunk_text
                yield mock_chunk
        
        mock_client.astream = mock_astream
        
        # _get_chat_client をモック
        with patch.object(rag_service, '_get_chat_client', return_value=mock_client):
            chunks = []
            async for chunk in rag_service.generate_answer_stream(
                "織田信長について教えて",
                sample_search_results,
                sample_config
            ):
                chunks.append(chunk)
        
        # 検証
        assert len(chunks) == 8
        assert "".join(chunks) == "織田信長は戦国時代の武将です。"
    
    @pytest.mark.asyncio
    async def test_generate_answer_stream_with_history(
        self, 
        rag_service, 
        sample_search_results, 
        sample_config
    ):
        """履歴付きストリーミング生成のテスト"""
        history = [
            {"role": "user", "content": "こんにちは"},
            {"role": "assistant", "content": "こんにちは！"}
        ]
        
        mock_client = AsyncMock()
        
        async def mock_astream(*args, **kwargs):
            chunks = ["彼", "は", "天下統一", "を", "目指", "しました。"]
            for chunk_text in chunks:
                mock_chunk = MagicMock()
                mock_chunk.content = chunk_text
                yield mock_chunk
        
        mock_client.astream = mock_astream
        
        with patch.object(rag_service, '_get_chat_client', return_value=mock_client):
            chunks = []
            async for chunk in rag_service.generate_answer_stream(
                "彼の政治手法は？",
                sample_search_results,
                sample_config,
                history=history
            ):
                chunks.append(chunk)
        
        assert len(chunks) == 6
        assert "".join(chunks) == "彼は天下統一を目指しました。"
    
    @pytest.mark.asyncio
    async def test_generate_answer_stream_empty_results(
        self, 
        rag_service, 
        sample_config
    ):
        """空の検索結果でのストリーミングのテスト"""
        chunks = []
        async for chunk in rag_service.generate_answer_stream(
            "織田信長について教えて",
            [],  # 空の検索結果
            sample_config
        ):
            chunks.append(chunk)
        
        assert len(chunks) == 1
        assert "申し訳ございません" in chunks[0]


class TestChatbotServiceStreaming:
    """ChatbotService のストリーミング機能テスト"""
    
    @pytest.fixture
    def mock_services(self):
        """モックサービス群"""
        return {
            'query_enhancer': AsyncMock(),
            'embedding_service': AsyncMock(),
            'vector_db_service': AsyncMock(),
            'rag_service': AsyncMock()
        }
    
    @pytest.fixture
    def chatbot_service(self, mock_services):
        """ChatbotServiceインスタンス"""
        return ChatbotService(
            query_enhancer=mock_services['query_enhancer'],
            embedding_service=mock_services['embedding_service'],
            rag_service=mock_services['rag_service'],
            vector_db_service=mock_services['vector_db_service']
        )
    
    @pytest.fixture
    def sample_config(self) -> Dict[str, Any]:
        """サンプル設定"""
        return {
            'openai_api_key': 'test-api-key',
            'rag_model': 'gpt-4o-mini',
            'vector_search_limit': 5,
            'vector_search_threshold': 0.4
        }
    
    @pytest.mark.asyncio
    async def test_prepare_search_results(
        self, 
        chatbot_service, 
        mock_services, 
        sample_config
    ):
        """_prepare_search_results のテスト"""
        # モック設定
        mock_services['query_enhancer'].enhance_query.return_value = "織田信長 戦国時代"
        mock_services['embedding_service'].generate_embedding.return_value = [0.1, 0.2, 0.3]
        mock_services['vector_db_service'].search_similar_documents.return_value = [
            ("doc1", "title1", "url1", 0.9),
            ("doc2", "title2", "url2", 0.8)
        ]
        
        # 実行
        enhanced_query, search_results = await chatbot_service._prepare_search_results(
            "織田信長について",
            sample_config,
            "default"
        )
        
        # 検証
        assert enhanced_query == "織田信長 戦国時代"
        assert len(search_results) == 2
        assert search_results[0][0] == "doc1"
        
        # 各サービスが呼ばれたことを確認
        mock_services['query_enhancer'].enhance_query.assert_called_once()
        mock_services['embedding_service'].generate_embedding.assert_called_once()
        mock_services['vector_db_service'].search_similar_documents.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_query_stream(
        self, 
        chatbot_service, 
        mock_services, 
        sample_config
    ):
        """process_query_stream のテスト"""
        # モック設定
        mock_services['query_enhancer'].enhance_query.return_value = "織田信長 戦国時代"
        mock_services['embedding_service'].generate_embedding.return_value = [0.1, 0.2, 0.3]
        mock_services['vector_db_service'].search_similar_documents.return_value = [
            ("doc1", "title1", "url1", 0.9)
        ]
        
        # RAGサービスのストリーミングをモック
        async def mock_generate_answer_stream(*args, **kwargs):
            chunks = ["織田", "信長", "です。"]
            for chunk in chunks:
                yield chunk
        
        mock_services['rag_service'].generate_answer_stream = mock_generate_answer_stream
        
        # 実行
        chunks = []
        async for chunk in chatbot_service.process_query_stream(
            "織田信長について",
            sample_config,
            "default"
        ):
            chunks.append(chunk)
        
        # 検証
        assert len(chunks) == 3
        assert "".join(chunks) == "織田信長です。"
    
    @pytest.mark.asyncio
    async def test_process_query_stream_empty_query(
        self, 
        chatbot_service, 
        sample_config
    ):
        """空のクエリでのエラー処理のテスト"""
        with pytest.raises(ChatbotError, match="Empty query provided"):
            async for _ in chatbot_service.process_query_stream(
                "",
                sample_config
            ):
                pass


class TestAPIStreamingEndpoint:
    """API ストリーミングエンドポイントのテスト"""
    
    @pytest.mark.asyncio
    async def test_streaming_endpoint(self, client, mock_chatbot_service):
        """ストリーミングエンドポイントの基本テスト"""
        # モックのストリーミングレスポンス設定
        async def mock_stream(*args, **kwargs):
            chunks = ["こんにちは", "世界"]
            for chunk in chunks:
                yield chunk
        
        mock_chatbot_service.process_query_stream = mock_stream
        
        # リクエスト
        request_data = {
            "query": "テスト質問",
            "template_name": "default"
        }
        
        response = client.post(
            "/api/v1/chat?streaming=true",
            json=request_data
        )
        
        # 検証
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
        
        # ストリーミング内容を確認
        content = response.text
        assert "data:" in content
        assert "[DONE]" in content
    
    @pytest.mark.asyncio
    async def test_non_streaming_endpoint(self, client, mock_chatbot_service):
        """通常（非ストリーミング）エンドポイントのテスト"""
        request_data = {
            "query": "織田信長について教えて",
            "template_name": "default"
        }
        
        response = client.post(
            "/api/v1/chat?streaming=false",
            json=request_data
        )
        
        # 検証
        assert response.status_code == 200
        response_data = response.json()
        
        # 通常のレスポンス形式を確認
        assert "answer" in response_data
        assert "sources" in response_data
        assert "metadata" in response_data

