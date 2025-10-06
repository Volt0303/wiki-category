"""
Query enhancement service

tmp_refのenhance_query_with_llm関数を非同期化し、
履歴対応は将来拡張として準備
"""
from typing import Dict, Any, Optional, List
from langchain_openai import ChatOpenAI
import logging
import time
from core.exceptions import QueryEnhancementError
from services.template_service import TemplateService

logger = logging.getLogger(__name__)


class QueryEnhancerService:
    """
    クエリ拡張サービス
    tmp_refのenhance_query_with_llm関数のロジックを踏襲
    """
    
    def __init__(self, template_service: TemplateService):
        self.template_service = template_service
        self._chat_clients: Dict[str, ChatOpenAI] = {}
        
        logger.info("🤖 Query enhancer service initialized")
    
    async def _get_chat_client(
        self, 
        model: str, 
        temperature: float, 
        api_key: str
    ) -> ChatOpenAI:
        """
        チャットクライアントを取得（設定でキャッシュ）
        """
        client_key = f"{model}_{temperature}"
        
        if client_key not in self._chat_clients:
            self._chat_clients[client_key] = ChatOpenAI(
                model=model,
                api_key=api_key,
                temperature=temperature
            )
            logger.info(f"🔧 Chat client created: {model} (temp: {temperature})")
        
        return self._chat_clients[client_key]
    
    async def enhance_query(
        self, 
        query: str, 
        config: Dict[str, Any], 
        template_name: str = "default"
    ) -> str:
        """
        LLMでクエリを拡張
        tmp_refのenhance_query_with_llm関数を非同期化
        
        Args:
            query: 元のクエリ
            config: 設定辞書（enhancement_model、enhancement_temperature等を含む）
            template_name: 使用するテンプレート名
        
        Returns:
            str: 拡張されたクエリ
        """
        if not query or not query.strip():
            logger.warning("⚠️ Empty query provided, returning as-is")
            return query
        
        try:
            # チャットクライアント取得
            chat_client = await self._get_chat_client(
                config.get('enhancement_model', 'gpt-4o-mini'),
                config.get('enhancement_temperature', 0.1),
                config['openai_api_key']
            )
            
            # システムプロンプト読み込み
            system_prompt = self.template_service.load_system_prompt(template_name)
            
            logger.info(f"🤖 Enhancing query with {config.get('enhancement_model', 'gpt-4o-mini')} using template: {template_name}")
            logger.info(f"🔍 Original query: \"{query[:100]}...\"")
            
            # LLM呼び出し（tmp_refと同様の構造）
            start_time = time.time()
            response = await chat_client.ainvoke([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ])
            elapsed = time.time() - start_time
            
            enhanced = response.content.strip()
            
            if not enhanced:
                logger.warning("⚠️ LLM returned empty enhancement, using original query")
                return query
            
            logger.info(f"✅ Query enhanced in {elapsed:.2f}s")
            logger.info(f"🔍 Enhanced query: \"{enhanced[:100]}...\"")
            
            return enhanced
            
        except Exception as e:
            logger.warning(f"⚠️ Query enhancement failed: {e}, using original query")
            # tmp_refと同様にフォールバックとして元のクエリを返す
            return query
    
    async def enhance_query_with_history(
        self, 
        query: str, 
        config: Dict[str, Any],
        history: Optional[List[Dict[str, str]]] = None,
        template_name: str = "default"
    ) -> str:
        """
        履歴を考慮したクエリ拡張（将来拡張用）
        現在はシンプルに履歴を無視して通常の拡張を実行
        
        Args:
            query: 現在のクエリ
            config: 設定辞書
            history: 会話履歴（現在は未使用）
            template_name: テンプレート名
        
        Returns:
            str: 拡張されたクエリ
        """
        # 現在は履歴を使わずシンプルに拡張
        # 将来的には履歴を考慮したプロンプト構築を実装
        if history:
            logger.info(f"📝 History provided ({len(history)} messages) but not used in current implementation")
        
        return await self.enhance_query(query, config, template_name)
    
    def _summarize_history(self, messages: List[Dict[str, str]]) -> str:
        """
        会話履歴を要約（将来拡張用）
        """
        if not messages:
            return ""
        
        # 簡単な要約（将来的にはより高度な要約を実装）
        summary_parts = []
        for msg in messages[-6:]:  # 直近6件（3往復）
            role = msg.get('role', 'unknown')
            content = msg.get('content', '')[:100]  # 100文字に制限
            summary_parts.append(f"{role}: {content}")
        
        return "\n".join(summary_parts)
    
    async def test_enhancement(self, config: Dict[str, Any]) -> bool:
        """
        クエリ拡張のテスト
        """
        try:
            test_query = "織田信長について教えて"
            enhanced = await self.enhance_query(test_query, config)
            
            # 基本的な検証
            if not enhanced:
                logger.error("❌ Enhancement test failed: empty result")
                return False
            
            if enhanced == test_query:
                logger.warning("⚠️ Enhancement test: query unchanged (may be normal)")
            
            logger.info(f"✅ Enhancement test successful")
            logger.info(f"📝 Original: \"{test_query}\"")
            logger.info(f"📝 Enhanced: \"{enhanced[:200]}...\"")
            return True
            
        except Exception as e:
            logger.error(f"❌ Enhancement test failed: {e}")
            return False
    
    def get_client_info(self) -> Dict[str, Any]:
        """
        クライアント情報を取得
        """
        return {
            'cached_clients': len(self._chat_clients),
            'client_keys': list(self._chat_clients.keys())
        }
    
    def clear_cache(self):
        """
        クライアントキャッシュをクリア
        """
        self._chat_clients.clear()
        logger.info("🗑️ Query enhancer client cache cleared")
