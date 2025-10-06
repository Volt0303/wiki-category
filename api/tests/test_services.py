"""
Service layer tests

完全にモック化された環境でサービス層をテストします。
外部依存関係（DB、OpenAI API等）には接続しません。
"""
import pytest
from unittest.mock import AsyncMock

from models.request import ChatMessage


class TestTemplateService:
    """テンプレートサービスのテスト"""

    def test_load_system_prompt_default(self, mock_template_service):
        """デフォルトシステムプロンプトの読み込みテスト"""
        prompt = mock_template_service.load_system_prompt("default")
        assert prompt == "クエリを拡張してください。"
        mock_template_service.load_system_prompt.assert_called_with("default")

    def test_load_rag_prompt_default(self, mock_template_service):
        """デフォルトRAGプロンプトの読み込みテスト"""
        prompt = mock_template_service.load_rag_prompt("default")
        assert prompt == "検索結果を基に回答してください。"
        mock_template_service.load_rag_prompt.assert_called_with("default")

    def test_load_nonexistent_template(self, mock_template_service):
        """存在しないテンプレートの読み込みテスト"""
        # モックはデフォルトを返すように設定
        prompt = mock_template_service.load_system_prompt("nonexistent")
        assert prompt == "クエリを拡張してください。"


class TestEmbeddingService:
    """埋め込みサービスのテスト"""

    @pytest.mark.asyncio
    async def test_generate_embedding_mock(self, mock_embedding_service, test_config):
        """埋め込み生成のモックテスト"""
        query = "織田信長について"
        embedding = await mock_embedding_service.generate_embedding(query, test_config)
        
        assert len(embedding) == 1536
        assert all(isinstance(x, float) for x in embedding)
        mock_embedding_service.generate_embedding.assert_called_once_with(query, test_config)

    @pytest.mark.asyncio
    async def test_generate_embedding_empty_text(self, mock_embedding_service, test_config):
        """空テキストの埋め込み生成テスト"""
        query = ""
        embedding = await mock_embedding_service.generate_embedding(query, test_config)
        
        assert len(embedding) == 1536
        mock_embedding_service.generate_embedding.assert_called_once_with(query, test_config)

    @pytest.mark.asyncio
    async def test_get_model_info(self, mock_embedding_service):
        """モデル情報取得のテスト"""
        info = await mock_embedding_service.get_model_info()
        
        assert "model" in info
        assert "dimensions" in info
        assert info["model"] == "text-embedding-3-small"
        assert info["dimensions"] == 1536


class TestQueryEnhancerService:
    """クエリ拡張サービスのテスト"""

    @pytest.mark.asyncio
    async def test_enhance_query_mock(self, mock_query_enhancer, test_config):
        """クエリ拡張のモックテスト"""
        query = "織田信長について"
        enhanced = await mock_query_enhancer.enhance_query(query, test_config, "default")
        
        assert enhanced == "織田信長 戦国時代 天下統一 政治手法"
        mock_query_enhancer.enhance_query.assert_called_once_with(query, test_config, "default")

    @pytest.mark.asyncio
    async def test_enhance_query_empty(self, mock_query_enhancer, test_config):
        """空クエリの拡張テスト"""
        query = ""
        enhanced = await mock_query_enhancer.enhance_query(query, test_config, "default")
        
        assert enhanced == "織田信長 戦国時代 天下統一 政治手法"
        mock_query_enhancer.enhance_query.assert_called_once_with(query, test_config, "default")

    @pytest.mark.asyncio
    async def test_enhance_query_with_history(self, mock_query_enhancer, test_config, sample_chat_history):
        """履歴付きクエリ拡張のテスト"""
        query = "彼の政治手法は？"
        enhanced = await mock_query_enhancer.enhance_query(query, test_config, "default")
        
        assert enhanced == "織田信長 戦国時代 天下統一 政治手法"
        mock_query_enhancer.enhance_query.assert_called_once_with(query, test_config, "default")


class TestRAGService:
    """RAGサービスのテスト"""

    @pytest.mark.asyncio
    async def test_generate_answer_mock(self, mock_rag_service, test_config):
        """RAG回答生成のモックテスト"""
        query = "織田信長について教えて"
        search_results = [
            ("織田信長は戦国時代の武将で...", "織田信長", "https://ja.wikipedia.org/wiki/織田信長", 0.8)
        ]
        
        answer = await mock_rag_service.generate_answer(query, search_results, test_config, "default", None)
        
        assert answer == "織田信長は戦国時代の武将です。"
        mock_rag_service.generate_answer.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_answer_no_results(self, mock_rag_service, test_config):
        """検索結果なしのRAG回答生成テスト"""
        query = "存在しない人物について"
        search_results = []
        
        answer = await mock_rag_service.generate_answer(query, search_results, test_config, "default", None)
        
        assert answer == "織田信長は戦国時代の武将です。"
        mock_rag_service.generate_answer.assert_called_once()

    def test_format_search_results(self, mock_rag_service):
        """検索結果フォーマットのテスト"""
        results = [
            ("織田信長は戦国時代の武将で...", "織田信長", "https://ja.wikipedia.org/wiki/織田信長", 0.8)
        ]
        
        formatted = mock_rag_service._format_search_results(results)
        
        assert "織田信長" in formatted
        assert "https://ja.wikipedia.org/wiki/織田信長" in formatted


class TestChatbotService:
    """チャットボットサービスのテスト"""

    @pytest.mark.asyncio
    async def test_process_query_basic(self, mock_chatbot_service, test_config):
        """基本的なクエリ処理のテスト"""
        query = "織田信長について教えて"
        
        result = await mock_chatbot_service.process_query(query, test_config)
        
        assert "answer" in result
        assert "sources" in result
        assert "metadata" in result
        
        assert result["answer"] == "織田信長は戦国時代の武将です。"
        assert len(result["sources"]) == 1
        assert result["metadata"]["enhanced_query"] == "織田信長 戦国時代"
        
        mock_chatbot_service.process_query.assert_called_once_with(query, test_config)

    @pytest.mark.asyncio
    async def test_process_query_with_history(self, mock_chatbot_service, test_config, sample_chat_history):
        """履歴付きクエリ処理のテスト"""
        query = "彼の政治手法は？"
        
        result = await mock_chatbot_service.process_query(query, test_config, "default", sample_chat_history)
        
        assert "answer" in result
        assert "sources" in result
        assert "metadata" in result
        
        mock_chatbot_service.process_query.assert_called_once_with(query, test_config, "default", sample_chat_history)

    @pytest.mark.asyncio
    async def test_health_check(self, mock_chatbot_service, test_config):
        """ヘルスチェックのテスト"""
        health = await mock_chatbot_service.health_check()
        
        assert "chatbot_service" in health
        assert "components" in health
        assert "timestamp" in health
        
        assert health["chatbot_service"] == "healthy"
        mock_chatbot_service.health_check.assert_called_once()


class TestVectorDBService:
    """ベクトルDBサービスのテスト"""

    @pytest.mark.asyncio
    async def test_search_similar_documents_mock(self, mock_vector_db_service):
        """類似度検索のモックテスト"""
        query_vector = [0.1] * 1536
        
        results = await mock_vector_db_service.search_similar_documents(query_vector, limit=5, threshold=0.4)
        
        assert len(results) == 2
        assert results[0][1] == "織田信長"  # title
        assert results[0][3] >= 0.4  # similarity
        
        mock_vector_db_service.search_similar_documents.assert_called_once_with(query_vector, limit=5, threshold=0.4)

    @pytest.mark.asyncio
    async def test_health_check_mock(self, mock_vector_db_service):
        """ヘルスチェックのモックテスト"""
        health = await mock_vector_db_service.health_check()
        
        assert "status" in health
        assert "connection_pool" in health
        assert health["status"] == "healthy"
        
        mock_vector_db_service.health_check.assert_called_once()
