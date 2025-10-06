"""
RAG回答生成ユーティリティ

検索結果を基にLLMから包括的な回答を生成する機能を提供します。
"""
import time
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from langchain_openai import ChatOpenAI


class RAGError(Exception):
    """RAG回答生成エラー"""
    pass


def load_rag_template(template_name: str = "default") -> str:
    """RAG用システムプロンプトテンプレートを読み込み"""
    template_path = Path("templates/rag_prompts") / f"{template_name}.txt"
    
    if not template_path.exists():
        # フォールバック: デフォルトテンプレート
        template_path = Path("templates/rag_prompts/default.txt")
        
    if not template_path.exists():
        # 最終フォールバック: ハードコードされたプロンプト
        return """あなたは検索結果に基づいて質問に回答する専門的なアシスタントです。

## 回答方針
- 提供された検索結果を基に、正確で包括的な回答を生成してください
- 検索結果に含まれない推測や憶測は避けてください

## 出力形式
- Markdown形式で回答してください
- 回答は日本語で行ってください

## 参考情報の記載
回答の最後に「## 参考情報」セクションを設け、以下の形式で使用した情報源を列挙してください：
- [記事タイトル](URL)

## 制約
- 検索結果にない情報は推測で補完しないでください
- 回答は2000文字以内に収めてください"""
    
    return template_path.read_text(encoding='utf-8').strip()


def format_search_results(results: List[Tuple[str, str, str, float]]) -> str:
    """検索結果をLLM用にフォーマット（ノイズ除去版）"""
    if not results:
        return "検索結果がありません。"
    
    formatted = []
    for document, title, url, similarity in results:
        # 空の値をチェック
        title = title or "タイトルなし"
        url = url or "URLなし"
        document = document or "内容なし"
        
        formatted.append(f"""タイトル: {title}
URL: {url}
内容: {document}""")
    
    return "\n\n---\n\n".join(formatted)


def validate_rag_config(config: Dict[str, Any]) -> None:
    """RAG設定の妥当性をチェック"""
    required_keys = ['openai_key', 'rag_model']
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


def generate_rag_answer(
    original_query: str,
    search_results: List[Tuple[str, str, str, float]],
    config: Dict[str, Any],
    template_name: str = "default",
    logger = None
) -> str:
    """
    RAG回答生成のメイン関数
    
    Args:
        original_query: 拡張前のオリジナルクエリ
        search_results: 検索結果（document, title, url, similarity）
        config: 設定辞書（rag_model, rag_temperature等を含む）
        template_name: 使用するテンプレート名
        logger: ログ出力用
        
    Returns:
        str: 生成されたRAG回答
        
    Raises:
        RAGError: 設定エラーまたは生成エラー
    """
    try:
        # 設定検証
        validate_rag_config(config)
        
        # 検索結果チェック
        if not search_results:
            return "申し訳ございませんが、検索結果がないため回答を生成できません。"
        
        if logger:
            logger.info(f"🤖 Generating RAG answer with {config.get('rag_model', 'gpt-4o-mini')} using template: {template_name}")
        
        # LLMクライアント初期化
        chat_llm = ChatOpenAI(
            model=config.get('rag_model', 'gpt-4o-mini'),
            api_key=config['openai_key'],
            temperature=config.get('rag_temperature', 0.3),
            max_tokens=config.get('rag_max_tokens', 2000)
        )
        
        # テンプレート読み込み
        system_prompt = load_rag_template(template_name)
        
        # 検索結果フォーマット
        formatted_results = format_search_results(search_results)
        
        # ユーザープロンプト構築
        user_prompt = f"""質問: {original_query}

以下の検索結果を参考に回答してください:

{formatted_results}"""
        
        # LLM呼び出し
        start_time = time.time()
        response = chat_llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        elapsed = time.time() - start_time
        
        rag_answer = response.content.strip()
        
        if logger:
            logger.info(f"✅ RAG answer generated in {elapsed:.2f}s (length: {len(rag_answer)} chars)")
        
        return rag_answer
        
    except Exception as e:
        error_msg = f"RAG answer generation failed: {e}"
        if logger:
            logger.error(f"❌ {error_msg}")
        
        # 本番環境では詳細なエラーを隠す
        return "申し訳ございませんが、回答の生成に失敗しました。しばらく時間をおいて再度お試しください。"


def list_available_rag_templates() -> List[str]:
    """利用可能なRAGテンプレート一覧を取得"""
    template_dir = Path("templates/rag_prompts")
    if not template_dir.exists():
        return ["default"]
    
    templates = [f.stem for f in template_dir.glob("*.txt")]
    return sorted(templates) if templates else ["default"]


def validate_template_name(template_name: str, logger=None) -> str:
    """テンプレート名の妥当性をチェック"""
    available_templates = list_available_rag_templates()
    if template_name not in available_templates:
        if logger:
            logger.warning(f"⚠️  Template '{template_name}' not found, using 'default'")
        return "default"
    return template_name
