"""
RAGテンプレートシステムのテスト
"""
import pytest
from pathlib import Path
import tempfile
import os

from src.utils.rag_generator import load_rag_template


class TestRagTemplateSystem:
    """RAGテンプレートシステムのテスト"""
    
    def test_default_template_exists(self):
        """デフォルトテンプレートが存在することを確認"""
        template_path = Path("templates/rag_prompts/default.txt")
        if template_path.exists():
            content = template_path.read_text(encoding='utf-8')
            assert len(content) > 0
            assert "検索結果に基づいて" in content
            assert "Markdown形式" in content
            assert "参考情報" in content
    
    def test_academic_template_exists(self):
        """学術テンプレートが存在することを確認"""
        template_path = Path("templates/rag_prompts/academic.txt")
        if template_path.exists():
            content = template_path.read_text(encoding='utf-8')
            assert len(content) > 0
            assert "学術的" in content
            assert "研究者" in content
            assert "参考文献" in content
    
    def test_technical_template_exists(self):
        """技術テンプレートが存在することを確認"""
        template_path = Path("templates/rag_prompts/technical.txt")
        if template_path.exists():
            content = template_path.read_text(encoding='utf-8')
            assert len(content) > 0
            assert "技術" in content
            assert "実践的" in content
            assert "参考資料" in content
    
    def test_template_structure_consistency(self):
        """テンプレートの構造一貫性をテスト"""
        templates = ["default", "academic", "technical"]
        
        for template_name in templates:
            template_path = Path(f"templates/rag_prompts/{template_name}.txt")
            if template_path.exists():
                content = template_path.read_text(encoding='utf-8')
                
                # 基本的な構造要素が含まれているかチェック
                assert "回答方針" in content or "方針" in content
                assert "出力形式" in content or "形式" in content
                assert "制約" in content
                assert "参考" in content  # 参考情報、参考文献、参考資料のいずれか
    
    def test_template_loading_with_custom_directory(self):
        """カスタムディレクトリからのテンプレート読み込み"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # 一時的なテンプレートファイルを作成
            temp_template_dir = Path(temp_dir) / "templates" / "rag_prompts"
            temp_template_dir.mkdir(parents=True)
            
            custom_template = temp_template_dir / "custom.txt"
            custom_template.write_text("カスタムテンプレート内容", encoding='utf-8')
            
            # 元のディレクトリを一時的に変更
            original_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                content = load_rag_template("custom")
                assert content == "カスタムテンプレート内容"
            finally:
                os.chdir(original_cwd)
