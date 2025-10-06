"""
LLMクエリ拡張ユーティリティ
"""
from typing import Dict, Any, Optional
from pathlib import Path
from langchain_openai import ChatOpenAI


def load_system_prompt_template(template_name: str = "default") -> str:
    """システムプロンプトテンプレートを読み込み"""
    template_path = Path("templates/system_prompts") / f"{template_name}.txt"
    
    if not template_path.exists():
        # フォールバック: デフォルトテンプレート
        template_path = Path("templates/system_prompts/default.txt")
        
    if not template_path.exists():
        # 最終フォールバック: ハードコードされたプロンプト
        return "検索クエリ拡張の専門家として、関連キーワードを追加してクエリを拡張してください。拡張されたクエリのみを返し、説明は不要です。"
    
    return template_path.read_text(encoding='utf-8').strip()


def enhance_query_with_llm(
    query: str, 
    config: Dict[str, Any], 
    template_name: str = "default",
    logger = None
) -> str:
    """LLMでクエリを拡張"""
    try:
        chat_llm = ChatOpenAI(
            model=config.get('enhancement_model', 'gpt-5-mini'),
            api_key=config['openai_key'],
            temperature=config.get('enhancement_temperature', 0.1)
        )
        
        system_prompt = load_system_prompt_template(template_name)
        
        if logger:
            logger.info(f"🤖 Enhancing query with {config.get('enhancement_model', 'gpt-5-mini')} using template: {template_name}")
        
        response = chat_llm.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query}
        ])
        
        enhanced = response.content.strip()
        
        if logger:
            logger.info(f"✅ Query enhanced: '{query}' → '{enhanced}'")
        
        return enhanced
        
    except Exception as e:
        if logger:
            logger.warning(f"⚠️  Query enhancement failed: {e}, using original query")
        return query


def list_available_templates() -> list:
    """利用可能なテンプレート一覧を取得"""
    template_dir = Path("templates/system_prompts")
    if not template_dir.exists():
        return ["default"]
    
    return [f.stem for f in template_dir.glob("*.txt")]
