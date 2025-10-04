"""
RAG生成機能の単体テスト
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import os

from src.utils.rag_generator import (
    load_rag_template,
    format_search_results,
    validate_rag_config,
    generate_rag_answer,
    list_available_rag_templates,
    validate_template_name,
    RAGError
)


class TestLoadRagTemplate:
    """RAGテンプレート読み込みのテスト"""
    
    def test_load_existing_template(self):
        """既存テンプレートの読み込み"""
        # デフォルトテンプレートが存在する場合
        template_content = load_rag_template("default")
        assert isinstance(template_content, str)
        assert len(template_content) > 0
        assert "検索結果に基づいて" in template_content
    
    def test_load_nonexistent_template_fallback_to_default(self):
        """存在しないテンプレート名の場合、デフォルトにフォールバック"""
        template_content = load_rag_template("nonexistent")
        assert isinstance(template_content, str)
        assert len(template_content) > 0
    
    def test_load_template_with_hardcoded_fallback(self):
        """テンプレートファイルが存在しない場合のハードコードフォールバック"""
        with patch('pathlib.Path.exists', return_value=False):
            template_content = load_rag_template("default")
            assert isinstance(template_content, str)
            assert "検索結果に基づいて質問に回答する" in template_content


class TestFormatSearchResults:
    """検索結果フォーマットのテスト"""
    
    def test_format_empty_results(self):
        """空の検索結果"""
        results = []
        formatted = format_search_results(results)
        assert formatted == "検索結果がありません。"
    
    def test_format_single_result(self):
        """単一の検索結果"""
        results = [("機械学習の内容", "機械学習とは", "https://example.com/ml", 0.85)]
        formatted = format_search_results(results)
        
        assert "タイトル: 機械学習とは" in formatted
        assert "URL: https://example.com/ml" in formatted
        assert "内容: 機械学習の内容" in formatted
        assert "0.85" not in formatted  # 類似度は含まれない
    
    def test_format_multiple_results(self):
        """複数の検索結果"""
        results = [
            ("内容1", "タイトル1", "https://example.com/1", 0.85),
            ("内容2", "タイトル2", "https://example.com/2", 0.75)
        ]
        formatted = format_search_results(results)
        
        assert "タイトル: タイトル1" in formatted
        assert "タイトル: タイトル2" in formatted
        assert "---" in formatted  # 区切り文字
        assert formatted.count("---") == 1  # 2つの結果なので区切りは1つ
    
    def test_format_results_with_empty_fields(self):
        """空のフィールドを含む検索結果"""
        results = [("", "", "", 0.85)]
        formatted = format_search_results(results)
        
        assert "タイトル: タイトルなし" in formatted
        assert "URL: URLなし" in formatted
        assert "内容: 内容なし" in formatted


class TestValidateRagConfig:
    """RAG設定検証のテスト"""
    
    def test_valid_config(self):
        """有効な設定"""
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini',
            'rag_temperature': 0.3,
            'rag_max_tokens': 2000
        }
        # エラーが発生しないことを確認
        validate_rag_config(config)
    
    def test_missing_required_key(self):
        """必須キーが不足している場合"""
        config = {
            'rag_model': 'gpt-4o-mini'
            # openai_key が不足
        }
        with pytest.raises(RAGError, match="Missing required RAG configuration: openai_key"):
            validate_rag_config(config)
    
    def test_invalid_temperature(self):
        """無効な温度パラメータ"""
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini',
            'rag_temperature': 3.0  # 範囲外
        }
        with pytest.raises(RAGError, match="RAG temperature must be between 0.0 and 2.0"):
            validate_rag_config(config)
    
    def test_invalid_max_tokens(self):
        """無効な最大トークン数"""
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini',
            'rag_max_tokens': -100  # 負の値
        }
        with pytest.raises(RAGError, match="RAG max_tokens must be a positive integer"):
            validate_rag_config(config)


class TestGenerateRagAnswer:
    """RAG回答生成のテスト"""
    
    @patch('src.utils.rag_generator.ChatOpenAI')
    @patch('src.utils.rag_generator.load_rag_template')
    def test_successful_generation(self, mock_load_template, mock_chat_openai):
        """正常なRAG回答生成"""
        # モックの設定
        mock_load_template.return_value = "テンプレート内容"
        mock_response = Mock()
        mock_response.content = "生成された回答"
        mock_llm_instance = Mock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_chat_openai.return_value = mock_llm_instance
        
        # テストデータ
        query = "機械学習とは？"
        results = [("内容", "タイトル", "https://example.com", 0.85)]
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini',
            'rag_temperature': 0.3,
            'rag_max_tokens': 2000
        }
        
        # 実行
        answer = generate_rag_answer(query, results, config)
        
        # 検証
        assert answer == "生成された回答"
        mock_chat_openai.assert_called_once()
        mock_llm_instance.invoke.assert_called_once()
    
    def test_empty_search_results(self):
        """検索結果が空の場合"""
        query = "テスト質問"
        results = []
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini'
        }
        
        answer = generate_rag_answer(query, results, config)
        assert "検索結果がないため回答を生成できません" in answer
    
    def test_invalid_config(self):
        """無効な設定の場合"""
        query = "テスト質問"
        results = [("内容", "タイトル", "url", 0.85)]
        config = {}  # 必須キーが不足
        
        answer = generate_rag_answer(query, results, config)
        assert "回答の生成に失敗しました" in answer
    
    @patch('src.utils.rag_generator.ChatOpenAI')
    def test_llm_api_error(self, mock_chat_openai):
        """LLM API呼び出しエラー"""
        mock_llm_instance = Mock()
        mock_llm_instance.invoke.side_effect = Exception("API Error")
        mock_chat_openai.return_value = mock_llm_instance
        
        query = "テスト質問"
        results = [("内容", "タイトル", "url", 0.85)]
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini'
        }
        
        answer = generate_rag_answer(query, results, config)
        assert "回答の生成に失敗しました" in answer


class TestListAvailableRagTemplates:
    """利用可能テンプレート一覧のテスト"""
    
    def test_list_existing_templates(self):
        """既存テンプレートの一覧取得"""
        templates = list_available_rag_templates()
        assert isinstance(templates, list)
        assert len(templates) >= 1
        assert "default" in templates
    
    @patch('pathlib.Path.exists', return_value=False)
    def test_list_templates_directory_not_exists(self, mock_exists):
        """テンプレートディレクトリが存在しない場合"""
        templates = list_available_rag_templates()
        assert templates == ["default"]


class TestValidateTemplateName:
    """テンプレート名検証のテスト"""
    
    @patch('src.utils.rag_generator.list_available_rag_templates')
    def test_valid_template_name(self, mock_list_templates):
        """有効なテンプレート名"""
        mock_list_templates.return_value = ["default", "academic", "technical"]
        
        result = validate_template_name("academic")
        assert result == "academic"
    
    @patch('src.utils.rag_generator.list_available_rag_templates')
    def test_invalid_template_name_fallback(self, mock_list_templates):
        """無効なテンプレート名の場合のフォールバック"""
        mock_list_templates.return_value = ["default", "academic"]
        
        result = validate_template_name("nonexistent")
        assert result == "default"
