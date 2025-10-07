"""
RAG answer generation service

tmp_refのgenerate_rag_answer関数を非同期化し、履歴対応を追加
"""
from typing import Dict, Any, List, Tuple, Optional, AsyncIterator
from langchain_openai import ChatOpenAI
import logging
import time
from core.exceptions import RAGError
from services.template_service import TemplateService

logger = logging.getLogger(__name__)


class RAGService:
    """
    RAG回答生成サービス
    tmp_refのgenerate_rag_answer関数のロジックを踏襲
    """
    
    def __init__(self, template_service: TemplateService):
        self.template_service = template_service
        self._chat_clients: Dict[str, ChatOpenAI] = {}
        
        logger.info("🤖 RAG service initialized")
    
    async def _get_chat_client(
        self, 
        model: str, 
        temperature: float, 
        max_tokens: int,
        api_key: str
    ) -> ChatOpenAI:
        """
        チャットクライアントを取得（設定でキャッシュ）
        """
        client_key = f"{model}_{temperature}_{max_tokens}"
        
        if client_key not in self._chat_clients:
            self._chat_clients[client_key] = ChatOpenAI(
                model=model,
                api_key=api_key,
                temperature=temperature,
                max_tokens=max_tokens
            )
            logger.info(f"🔧 RAG chat client created: {model} (temp: {temperature}, max_tokens: {max_tokens})")
        
        return self._chat_clients[client_key]
    
    def _format_search_results(self, results: List[Tuple[str, str, str, float]]) -> str:
        """
        検索結果をLLM用にフォーマット
        tmp_refのformat_search_results関数を踏襲
        """
        if not results:
            return "検索結果がありません。"
        
        formatted = []
        for document, title, url, similarity in results:
            # 空の値をチェック（tmp_refと同様）
            title = title or "タイトルなし"
            url = url or "URLなし"
            document = document or "内容なし"
            
            formatted.append(f"""タイトル: {title}
URL: {url}
内容: {document}""")
        
        return "\n\n---\n\n".join(formatted)
    
    def _build_user_prompt(
        self, 
        query: str, 
        search_results: List[Tuple[str, str, str, float]],
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        ユーザープロンプト構築（履歴対応）
        """
        # 検索結果フォーマット
        formatted_results = self._format_search_results(search_results)
        
        # 履歴がある場合は含める
        if history and len(history) > 0:
            # 直近6件（3往復）の履歴を使用
            recent_history = history[-6:]
            history_text = "\n".join([
                f"{msg.get('role', 'unknown')}: {msg.get('content', '')}" 
                for msg in recent_history
            ])
            
            return f"""会話履歴:
{history_text}

現在の質問: {query}

上記の会話の流れを踏まえて、以下の検索結果を参考に回答してください:

{formatted_results}"""
        
        # 履歴がない場合は通常のプロンプト（tmp_refと同様）
        return f"""質問: {query}

以下の検索結果を参考に回答してください:

{formatted_results}"""
    
    def _validate_rag_config(self, config: Dict[str, Any]) -> None:
        """
        RAG設定の妥当性をチェック
        tmp_refのvalidate_rag_config関数を踏襲
        """
        required_keys = ['openai_api_key', 'rag_model']
        for key in required_keys:
            if not config.get(key):
                raise RAGError(f"Missing required RAG configuration: {key}")
        
        # 温度パラメータの範囲チェック
        temperature = config.get('rag_temperature', 0.3)
        if not 0.0 <= temperature <= 2.0:
            raise RAGError(f"RAG temperature must be between 0.0 and 2.0, got: {temperature}")
        
        # 最大トークン数のチェック
        max_tokens = config.get('rag_max_tokens', 2000)
        if not isinstance(max_tokens, int) or max_tokens <= 0:
            raise RAGError(f"RAG max_tokens must be a positive integer, got: {max_tokens}")
    
    async def generate_answer(
        self,
        original_query: str,
        search_results: List[Tuple[str, str, str, float]],
        config: Dict[str, Any],
        template_name: str = "default",
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        RAG回答生成のメイン関数
        tmp_refのgenerate_rag_answer関数を非同期化し、履歴対応を追加
        
        Args:
            original_query: 拡張前のオリジナルクエリ
            search_results: 検索結果（document, title, url, similarity）
            config: 設定辞書（rag_model, rag_temperature等を含む）
            template_name: 使用するテンプレート名
            history: 会話履歴（オプション）
            
        Returns:
            str: 生成されたRAG回答
        """
        try:
            # 設定検証
            self._validate_rag_config(config)
            
            # 検索結果チェック
            if not search_results:
                return "申し訳ございませんが、関連する情報が見つかりませんでした。別の質問をお試しください。"
            
            logger.info(f"🤖 Generating RAG answer with {config.get('rag_model', 'gpt-4o-mini')} using template: {template_name}")
            if history:
                logger.info(f"📝 Using conversation history ({len(history)} messages)")
            
            # チャットクライアント取得
            chat_client = await self._get_chat_client(
                config.get('rag_model', 'gpt-4o-mini'),
                config.get('rag_temperature', 0.3),
                config.get('rag_max_tokens', 2000),
                config['openai_api_key']
            )
            
            # テンプレート読み込み
            system_prompt = self.template_service.load_rag_prompt(template_name)
            
            # ユーザープロンプト構築（履歴対応）
            user_prompt = self._build_user_prompt(original_query, search_results, history)
            
            # LLM呼び出し（tmp_refと同様の構造）
            start_time = time.time()
            response = await chat_client.ainvoke([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ])
            elapsed = time.time() - start_time
            
            rag_answer = response.content.strip()
            
            if not rag_answer:
                logger.warning("⚠️ LLM returned empty answer")
                return "申し訳ございませんが、適切な回答を生成できませんでした。"
            
            logger.info(f"✅ RAG answer generated in {elapsed:.2f}s (length: {len(rag_answer)} chars)")
            return rag_answer
            
        except RAGError:
            # RAGErrorはそのまま再発生
            raise
        except Exception as e:
            error_msg = f"RAG answer generation failed: {e}"
            logger.error(f"❌ {error_msg}")
            
            # 本番環境では詳細なエラーを隠す
            return "申し訳ございませんが、回答の生成に失敗しました。しばらく時間をおいて再度お試しください。"
    
    async def generate_answer_stream(
        self,
        original_query: str,
        search_results: List[Tuple[str, str, str, float]],
        config: Dict[str, Any],
        template_name: str = "default",
        history: Optional[List[Dict[str, str]]] = None
    ) -> AsyncIterator[str]:
        """
        RAG回答をストリーミング生成
        
        generate_answer() のストリーミング版
        LangChain の astream() を使用してチャンクごとに yield
        
        Args:
            original_query: 拡張前のオリジナルクエリ
            search_results: 検索結果（document, title, url, similarity）
            config: 設定辞書
            template_name: 使用するテンプレート名
            history: 会話履歴（オプション）
            
        Yields:
            str: 生成されたテキストチャンク
        """
        try:
            # 設定検証
            self._validate_rag_config(config)
            
            # 検索結果チェック
            if not search_results:
                yield "申し訳ございませんが、関連する情報が見つかりませんでした。"
                return
            
            logger.info(f"🤖 Generating streaming RAG answer with {config.get('rag_model', 'gpt-4o-mini')}")
            if history:
                logger.info(f"📝 Using conversation history ({len(history)} messages)")
            
            # チャットクライアント取得
            chat_client = await self._get_chat_client(
                config.get('rag_model', 'gpt-4o-mini'),
                config.get('rag_temperature', 0.3),
                config.get('rag_max_tokens', 2000),
                config['openai_api_key']
            )
            
            # テンプレート読み込み
            system_prompt = self.template_service.load_rag_prompt(template_name)
            
            # ユーザープロンプト構築
            user_prompt = self._build_user_prompt(original_query, search_results, history)
            
            # ストリーミング実行
            start_time = time.time()
            total_chars = 0
            
            async for chunk in chat_client.astream([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]):
                content = chunk.content
                if content:
                    total_chars += len(content)
                    yield content
            
            elapsed = time.time() - start_time
            logger.info(f"✅ RAG streaming completed in {elapsed:.2f}s (total: {total_chars} chars)")
            
        except RAGError:
            raise
        except Exception as e:
            error_msg = f"RAG streaming failed: {e}"
            logger.error(f"❌ {error_msg}")
            yield "申し訳ございませんが、回答の生成に失敗しました。"
    
    async def test_generation(self, config: Dict[str, Any]) -> bool:
        """
        RAG回答生成のテスト
        """
        try:
            # テスト用の検索結果を作成
            test_results = [
                (
                    "織田信長（1534年-1582年）は戦国時代の武将で、天下統一を目指した。",
                    "織田信長",
                    "https://ja.wikipedia.org/wiki/織田信長",
                    0.8
                )
            ]
            
            test_query = "織田信長について教えて"
            answer = await self.generate_answer(test_query, test_results, config)
            
            # 基本的な検証
            if not answer:
                logger.error("❌ RAG generation test failed: empty answer")
                return False
            
            if "申し訳ございません" in answer:
                logger.error("❌ RAG generation test failed: error response")
                return False
            
            logger.info(f"✅ RAG generation test successful")
            logger.info(f"📝 Query: \"{test_query}\"")
            logger.info(f"📝 Answer: \"{answer[:200]}...\"")
            return True
            
        except Exception as e:
            logger.error(f"❌ RAG generation test failed: {e}")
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
        logger.info("🗑️ RAG service client cache cleared")
