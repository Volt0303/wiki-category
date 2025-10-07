"""
Main chatbot service orchestrating the entire RAG pipeline

tmp_refのsearch_commandの処理フローを踏襲し、
履歴対応と環境変数対応の検索パラメータを追加
"""
from typing import Dict, Any, Optional, List, Tuple, AsyncIterator
import logging
import time
from core.exceptions import ChatbotError
from services.query_enhancer import QueryEnhancerService
from services.embedding_service import EmbeddingService
from services.rag_service import RAGService
from database.connection import AsyncVectorDBService

logger = logging.getLogger(__name__)


class ChatbotService:
    """
    チャットボットのメイン処理フローサービス
    tmp_refのsearch_commandのロジックを踏襲
    """
    
    def __init__(
        self,
        query_enhancer: QueryEnhancerService,
        embedding_service: EmbeddingService,
        rag_service: RAGService,
        vector_db_service: AsyncVectorDBService
    ):
        self.query_enhancer = query_enhancer
        self.embedding_service = embedding_service
        self.rag_service = rag_service
        self.vector_db_service = vector_db_service
        
        logger.info("🤖 Chatbot service initialized")
    
    async def _prepare_search_results(
        self,
        query: str,
        config: Dict[str, Any],
        template_name: str = "default",
        search_limit: Optional[int] = None,
        search_threshold: Optional[float] = None
    ) -> Tuple[str, List[Tuple[str, str, str, float]]]:
        """
        Phase 1-3 の共通処理: クエリ拡張 → 埋め込み → ベクトル検索
        
        Args:
            query: ユーザーの質問
            config: 設定辞書
            template_name: 使用するテンプレート名
            search_limit: 検索結果の最大件数
            search_threshold: 類似度閾値
            
        Returns:
            Tuple[enhanced_query, search_results]
        """
        # Phase 1: クエリ拡張
        logger.info("🚀 Phase 1: Query enhancement")
        enhanced_query = await self.query_enhancer.enhance_query(
            query, config, template_name
        )
        
        # Phase 2: 埋め込みベクトル生成
        logger.info("🚀 Phase 2: Embedding generation")
        query_vector = await self.embedding_service.generate_embedding(
            enhanced_query, config
        )
        
        # Phase 3: ベクトル検索
        logger.info("🚀 Phase 3: Vector search")
        search_results = await self.vector_db_service.search_similar_documents(
            query_vector,
            limit=search_limit,
            threshold=search_threshold
        )
        
        logger.info(f"📊 Found {len(search_results)} sources")
        
        return enhanced_query, search_results
    
    async def process_query(
        self, 
        query: str, 
        config: Dict[str, Any],
        template_name: str = "default",
        history: Optional[List[Dict[str, str]]] = None,
        # 検索パラメータのオーバーライド（オプション）
        search_limit: Optional[int] = None,
        search_threshold: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        クエリ処理のメインパイプライン
        tmp_refのsearch_commandの処理フローを踏襲し、履歴対応を追加
        
        Args:
            query: ユーザーの質問
            config: 設定辞書
            template_name: 使用するテンプレート名
            history: 会話履歴（オプション）
            search_limit: 検索結果の最大件数（環境変数をオーバーライド）
            search_threshold: 類似度閾値（環境変数をオーバーライド）
        
        Returns:
            Dict[str, Any]: 処理結果
        """
        if not query or not query.strip():
            raise ChatbotError("Empty query provided")
        
        start_time = time.time()
        logger.info(f"🔍 Processing query: \"{query[:50]}...\"")
        
        if history:
            logger.info(f"📝 Using conversation history ({len(history)} messages)")
        
        try:
            # Phase 1-3: 共通処理
            enhanced_query, search_results = await self._prepare_search_results(
                query, config, template_name, search_limit, search_threshold
            )
            
            # Phase 4: RAG回答生成（通常版）
            logger.info("🚀 Phase 4: RAG answer generation")
            answer = await self.rag_service.generate_answer(
                query, search_results, config, template_name, history
            )
            
            # 処理時間計算
            processing_time = time.time() - start_time
            
            # 結果構築
            result = {
                "answer": answer,
                "sources": [
                    {
                        "title": result[1],
                        "url": result[2],
                        "similarity": round(result[3], 3)  # 小数点3桁に丸める
                    }
                    for result in search_results
                ],
                "metadata": {
                    "enhanced_query": enhanced_query,
                    "source_count": len(search_results),
                    "processing_time": round(processing_time, 2),
                    "search_limit": search_limit or config.get('vector_search_limit', 5),
                    "search_threshold": search_threshold or config.get('vector_search_threshold', 0.4),
                    "template_name": template_name,
                    "has_history": bool(history)
                }
            }
            
            logger.info(f"✅ Query processed successfully in {processing_time:.2f}s")
            logger.info(f"📊 Found {len(search_results)} sources, generated {len(answer)} char answer")
            
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"❌ Query processing failed after {processing_time:.2f}s: {e}")
            raise ChatbotError(f"Query processing failed: {e}")
    
    async def process_query_stream(
        self, 
        query: str, 
        config: Dict[str, Any],
        template_name: str = "default",
        history: Optional[List[Dict[str, str]]] = None,
        search_limit: Optional[int] = None,
        search_threshold: Optional[float] = None
    ) -> AsyncIterator[str]:
        """
        クエリ処理のストリーミング版
        
        Phase 1-3 は通常通り実行し、Phase 4 のみストリーミング
        
        Args:
            query: ユーザーの質問
            config: 設定辞書
            template_name: 使用するテンプレート名
            history: 会話履歴（オプション）
            search_limit: 検索結果の最大件数
            search_threshold: 類似度閾値
            
        Yields:
            str: 生成されたテキストチャンク
        """
        if not query or not query.strip():
            raise ChatbotError("Empty query provided")
        
        start_time = time.time()
        logger.info(f"🔍 Processing streaming query: \"{query[:50]}...\"")
        
        if history:
            logger.info(f"📝 Using conversation history ({len(history)} messages)")
        
        try:
            # Phase 1-3: 共通処理（通常版と同じメソッドを使用）
            enhanced_query, search_results = await self._prepare_search_results(
                query, config, template_name, search_limit, search_threshold
            )
            
            # Phase 4: RAG回答生成（ストリーミング版）
            logger.info("🚀 Phase 4: Streaming RAG answer generation")
            async for chunk in self.rag_service.generate_answer_stream(
                query, search_results, config, template_name, history
            ):
                yield chunk
            
            processing_time = time.time() - start_time
            logger.info(f"✅ Streaming query processed in {processing_time:.2f}s")
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"❌ Streaming query failed after {processing_time:.2f}s: {e}")
            raise ChatbotError(f"Streaming query processing failed: {e}")
    
    async def health_check(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        サービス全体のヘルスチェック
        """
        health_status = {
            "chatbot_service": "healthy",
            "components": {},
            "timestamp": time.time()
        }
        
        try:
            # データベースサービスのヘルスチェック
            logger.info("🔍 Checking database service health...")
            db_health = await self.vector_db_service.health_check()
            health_status["components"]["database"] = {
                "status": "healthy" if db_health.get("database_connected") else "unhealthy",
                "details": db_health
            }
            
            # 埋め込みサービスのテスト
            logger.info("🔍 Testing embedding service...")
            embedding_test = await self.embedding_service.test_embedding(config)
            health_status["components"]["embedding"] = {
                "status": "healthy" if embedding_test else "unhealthy",
                "model_info": self.embedding_service.get_model_info()
            }
            
            # クエリ拡張サービスのテスト
            logger.info("🔍 Testing query enhancement...")
            enhancement_test = await self.query_enhancer.test_enhancement(config)
            health_status["components"]["query_enhancer"] = {
                "status": "healthy" if enhancement_test else "unhealthy",
                "client_info": self.query_enhancer.get_client_info()
            }
            
            # RAGサービスのテスト
            logger.info("🔍 Testing RAG generation...")
            rag_test = await self.rag_service.test_generation(config)
            health_status["components"]["rag"] = {
                "status": "healthy" if rag_test else "unhealthy",
                "client_info": self.rag_service.get_client_info()
            }
            
            # 全体のステータス判定
            all_healthy = all(
                comp["status"] == "healthy" 
                for comp in health_status["components"].values()
            )
            
            if not all_healthy:
                health_status["chatbot_service"] = "degraded"
                logger.warning("⚠️ Some components are unhealthy")
            else:
                logger.info("✅ All components are healthy")
            
        except Exception as e:
            logger.error(f"❌ Health check failed: {e}")
            health_status["chatbot_service"] = "unhealthy"
            health_status["error"] = str(e)
        
        return health_status
    
    async def get_service_info(self) -> Dict[str, Any]:
        """
        サービス情報を取得
        """
        return {
            "service": "history_chatbot",
            "version": "1.0.0",
            "components": {
                "query_enhancer": self.query_enhancer.get_client_info(),
                "embedding": self.embedding_service.get_model_info(),
                "rag": self.rag_service.get_client_info(),
                "database": {
                    "pool_initialized": self.vector_db_service.pool is not None
                }
            }
        }
    
    def clear_all_caches(self):
        """
        全サービスのキャッシュをクリア
        """
        logger.info("🗑️ Clearing all service caches...")
        
        self.query_enhancer.clear_cache()
        self.rag_service.clear_cache()
        
        logger.info("✅ All service caches cleared")
