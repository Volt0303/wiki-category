"""
Template service for managing prompt templates

tmp_refのテンプレート読み込みロジックを踏襲した実装
"""
from pathlib import Path
from typing import Dict, Optional, List
import logging
from core.exceptions import TemplateError

logger = logging.getLogger(__name__)


class TemplateService:
    """
    プロンプトテンプレート管理サービス
    tmp_refのload_system_prompt_template、load_rag_templateロジックを踏襲
    """
    
    def __init__(self, template_dir: str = "templates"):
        self.template_dir = Path(template_dir)
        self._template_cache: Dict[str, str] = {}
        
        logger.info(f"🗂️ Template service initialized with directory: {self.template_dir}")
    
    def load_system_prompt(self, template_name: str = "default") -> str:
        """
        クエリ拡張用のシステムプロンプトを読み込み
        tmp_refのload_system_prompt_template関数のロジックを踏襲
        """
        cache_key = f"system_prompts_{template_name}"
        
        if cache_key not in self._template_cache:
            template_path = self.template_dir / "system_prompts" / f"{template_name}.txt"
            
            if not template_path.exists():
                logger.warning(f"⚠️ System prompt template '{template_name}' not found, using default")
                template_path = self.template_dir / "system_prompts" / "default.txt"
            
            if template_path.exists():
                try:
                    self._template_cache[cache_key] = template_path.read_text(encoding='utf-8').strip()
                    logger.info(f"📄 Loaded system prompt template: {template_name}")
                except Exception as e:
                    logger.error(f"❌ Failed to load system prompt template {template_name}: {e}")
                    raise TemplateError(f"Failed to load system prompt template {template_name}: {e}")
            else:
                # 最終フォールバック: ハードコードされたプロンプト
                logger.warning(f"⚠️ Using fallback system prompt for {template_name}")
                self._template_cache[cache_key] = (
                    "埋め込みベクトルDBの検索クエリ拡張の専門家として、"
                    "関連キーワード・同義語・類義語を追加してクエリを拡張してください。\\n\\n"
                    "拡張方針:\\n"
                    "- 関連するキーワードを追加\\n"
                    "- 同義語や類義語を含める\\n"
                    "- 専門用語がある場合は関連概念も追加\\n"
                    "- 学術用語・専門用語を重視\\n"
                    "- 元の質問の文章を拡張した文章も含める。\\n\\n"
                    "制約:\\n"
                    "- 元の意図を変えない\\n"
                    "- 300文字以内に収める\\n"
                    "- 拡張されたクエリのみを返し、説明は不要"
                )
        
        return self._template_cache[cache_key]
    
    def load_rag_prompt(self, template_name: str = "default") -> str:
        """
        RAG用のシステムプロンプトを読み込み
        tmp_refのload_rag_template関数のロジックを踏襲
        """
        cache_key = f"rag_prompts_{template_name}"
        
        if cache_key not in self._template_cache:
            template_path = self.template_dir / "rag_prompts" / f"{template_name}.txt"
            
            if not template_path.exists():
                logger.warning(f"⚠️ RAG prompt template '{template_name}' not found, using default")
                template_path = self.template_dir / "rag_prompts" / "default.txt"
            
            if template_path.exists():
                try:
                    self._template_cache[cache_key] = template_path.read_text(encoding='utf-8').strip()
                    logger.info(f"📄 Loaded RAG prompt template: {template_name}")
                except Exception as e:
                    logger.error(f"❌ Failed to load RAG prompt template {template_name}: {e}")
                    raise TemplateError(f"Failed to load RAG prompt template {template_name}: {e}")
            else:
                # 最終フォールバック: ハードコードされたプロンプト
                logger.warning(f"⚠️ Using fallback RAG prompt for {template_name}")
                self._template_cache[cache_key] = (
                    "あなたは検索結果に基づいて質問に回答する専門的なアシスタントです。\\n\\n"
                    "## 回答方針\\n"
                    "- 提供された検索結果を基に、正確で包括的な回答を生成してください\\n"
                    "- 検索結果に含まれない内容でも、文章の内容構成に必要なことは、事実ベースで補完してください。\\n"
                    "- 証拠に基づいた論理的な説明を行ってください\\n"
                    "- 専門用語は適切に使用し、必要に応じて説明を加えてください\\n"
                    "- いつ頃のことなのかわかるように、可能な限り西暦を入れてください\\n"
                    "- 複数の検索結果から情報を統合して回答してください\\n"
                    "- わかりやすく構造化された回答を心がけてください\\n"
                    "- 詳しいことまで具体的に解説してください。\\n"
                    "- 検索結果が質問内容のトピックに関係が薄いと推測できる時は使わないでください。\\n\\n"
                    "## 出力形式\\n"
                    "- Markdown形式で回答してください\\n"
                    "- 適切な見出し、箇条書き、強調を使用してください\\n"
                    "- 回答は日本語で行ってください\\n\\n"
                    "## 参考情報の記載\\n"
                    "回答の最後に「## 参考情報」セクションを設け、以下の形式で使用した情報源を列挙してください：\\n"
                    "- [記事タイトル](URL)\\n\\n"
                    "## 制約\\n"
                    "- 補完する時は事実ベースでお願いします。\\n"
                    "- 不明な点は「検索結果からは明確ではありません」と明記してください\\n"
                    "- 回答は3000文字以内に収めてください"
                )
        
        return self._template_cache[cache_key]
    
    def list_available_system_templates(self) -> List[str]:
        """利用可能なシステムプロンプトテンプレート一覧を取得"""
        template_dir = self.template_dir / "system_prompts"
        if not template_dir.exists():
            return ["default"]
        
        templates = [f.stem for f in template_dir.glob("*.txt")]
        return sorted(templates) if templates else ["default"]
    
    def list_available_rag_templates(self) -> List[str]:
        """
        利用可能なRAGテンプレート一覧を取得
        tmp_refのlist_available_rag_templates関数を踏襲
        """
        template_dir = self.template_dir / "rag_prompts"
        if not template_dir.exists():
            return ["default"]
        
        templates = [f.stem for f in template_dir.glob("*.txt")]
        return sorted(templates) if templates else ["default"]
    
    def validate_template_name(self, template_name: str, template_type: str = "rag") -> str:
        """
        テンプレート名の妥当性をチェック
        tmp_refのvalidate_template_name関数を踏襲
        """
        if template_type == "rag":
            available_templates = self.list_available_rag_templates()
        elif template_type == "system":
            available_templates = self.list_available_system_templates()
        else:
            raise TemplateError(f"Invalid template type: {template_type}")
        
        if template_name not in available_templates:
            logger.warning(f"⚠️ Template '{template_name}' not found in {template_type} templates, using 'default'")
            return "default"
        
        return template_name
    
    def clear_cache(self):
        """テンプレートキャッシュをクリア"""
        self._template_cache.clear()
        logger.info("🗑️ Template cache cleared")
    
    def get_cache_info(self) -> Dict[str, int]:
        """キャッシュ情報を取得"""
        return {
            "cached_templates": len(self._template_cache),
            "system_templates": len([k for k in self._template_cache.keys() if k.startswith("system_prompts_")]),
            "rag_templates": len([k for k in self._template_cache.keys() if k.startswith("rag_prompts_")])
        }
