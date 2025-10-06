"""
Embedding service for generating query vectors

tmp_refのgenerate_query_embedding関数を非同期化した実装
"""
from typing import List, Dict, Any
from langchain_openai import OpenAIEmbeddings
import logging
import time
from core.exceptions import EmbeddingError

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    埋め込みベクトル生成サービス
    tmp_refのgenerate_query_embedding関数のロジックを踏襲
    """
    
    def __init__(self):
        self._embeddings_client: OpenAIEmbeddings = None
        self._current_config: Dict[str, Any] = None
        
        logger.info("🤖 Embedding service initialized")
    
    async def _get_embeddings_client(self, config: Dict[str, Any]) -> OpenAIEmbeddings:
        """
        埋め込みクライアントを取得（設定変更時は再作成）
        """
        # 設定が変更された場合は新しいクライアントを作成
        if (self._embeddings_client is None or 
            self._current_config != config):
            
            embedding_model = config.get('embedding_model', 'text-embedding-3-small')
            
            self._embeddings_client = OpenAIEmbeddings(
                model=embedding_model,
                openai_api_key=config['openai_api_key']
            )
            
            self._current_config = config.copy()
            logger.info(f"🔧 Embeddings client created with model: {embedding_model}")
        
        return self._embeddings_client
    
    async def generate_embedding(
        self, 
        text: str, 
        config: Dict[str, Any]
    ) -> List[float]:
        """
        テキストの埋め込みベクトルを生成
        tmp_refのgenerate_query_embedding関数を非同期化
        
        Args:
            text: 埋め込みベクトルを生成するテキスト
            config: 設定辞書（openai_api_key、embedding_modelを含む）
        
        Returns:
            List[float]: 埋め込みベクトル
        """
        if not text or not text.strip():
            raise EmbeddingError("Empty text provided for embedding generation")
        
        try:
            logger.info(f"🤖 Generating embedding for text: \"{text[:50]}...\"")
            
            # 埋め込みクライアント取得
            embeddings_client = await self._get_embeddings_client(config)
            
            # 埋め込み生成（tmp_refと同様の処理）
            start_time = time.time()
            query_vector = await embeddings_client.aembed_query(text)
            elapsed = time.time() - start_time
            
            if not query_vector:
                raise EmbeddingError("Embedding generation returned empty vector")
            
            logger.info(f"✅ Embedding generated in {elapsed:.2f}s (dimension: {len(query_vector)})")
            return query_vector
            
        except Exception as e:
            logger.error(f"❌ Embedding generation failed: {e}")
            raise EmbeddingError(f"Embedding generation failed: {e}")
    
    async def generate_embeddings_batch(
        self, 
        texts: List[str], 
        config: Dict[str, Any]
    ) -> List[List[float]]:
        """
        複数テキストの埋め込みベクトルを一括生成
        
        Args:
            texts: 埋め込みベクトルを生成するテキストのリスト
            config: 設定辞書
        
        Returns:
            List[List[float]]: 埋め込みベクトルのリスト
        """
        if not texts:
            raise EmbeddingError("Empty text list provided for batch embedding generation")
        
        # 空文字列をフィルタリング
        valid_texts = [text for text in texts if text and text.strip()]
        if not valid_texts:
            raise EmbeddingError("No valid texts provided for batch embedding generation")
        
        try:
            logger.info(f"🤖 Generating embeddings for {len(valid_texts)} texts")
            
            # 埋め込みクライアント取得
            embeddings_client = await self._get_embeddings_client(config)
            
            # バッチ埋め込み生成
            start_time = time.time()
            embeddings = await embeddings_client.aembed_documents(valid_texts)
            elapsed = time.time() - start_time
            
            if not embeddings or len(embeddings) != len(valid_texts):
                raise EmbeddingError("Batch embedding generation returned invalid results")
            
            logger.info(f"✅ Batch embeddings generated in {elapsed:.2f}s for {len(embeddings)} texts")
            return embeddings
            
        except Exception as e:
            logger.error(f"❌ Batch embedding generation failed: {e}")
            raise EmbeddingError(f"Batch embedding generation failed: {e}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        現在の埋め込みモデル情報を取得
        """
        if self._current_config:
            return {
                'model': self._current_config.get('embedding_model', 'text-embedding-3-small'),
                'api_key_configured': bool(self._current_config.get('openai_api_key')),
                'client_initialized': self._embeddings_client is not None
            }
        else:
            return {
                'model': None,
                'api_key_configured': False,
                'client_initialized': False
            }
    
    async def test_embedding(self, config: Dict[str, Any]) -> bool:
        """
        埋め込み生成のテスト
        """
        try:
            test_text = "This is a test for embedding generation."
            embedding = await self.generate_embedding(test_text, config)
            
            # 基本的な検証
            if not embedding or len(embedding) == 0:
                logger.error("❌ Embedding test failed: empty embedding")
                return False
            
            # 次元数の確認（text-embedding-3-smallは1536次元）
            expected_dim = 1536
            if len(embedding) != expected_dim:
                logger.warning(f"⚠️ Unexpected embedding dimension: {len(embedding)} (expected: {expected_dim})")
            
            logger.info(f"✅ Embedding test successful: {len(embedding)} dimensions")
            return True
            
        except Exception as e:
            logger.error(f"❌ Embedding test failed: {e}")
            return False
