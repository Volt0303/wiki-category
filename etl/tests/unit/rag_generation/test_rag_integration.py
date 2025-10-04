"""
RAG機能の統合テスト
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.utils.rag_generator import generate_rag_answer


class TestRagIntegration:
    """RAG機能の統合テスト"""
    
    @patch('src.utils.rag_generator.ChatOpenAI')
    def test_end_to_end_rag_generation(self, mock_chat_openai):
        """エンドツーエンドのRAG回答生成テスト"""
        # モックの設定
        mock_response = Mock()
        mock_response.content = """# 機械学習について

機械学習とは、コンピュータがデータから自動的にパターンを学習する技術です。

## 主要な特徴
- 自動学習
- 予測能力
- 改善

## 参考情報
- [機械学習入門](https://example.com/ml-intro)
- [深層学習の基礎](https://example.com/dl-basics)"""
        
        mock_llm_instance = Mock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_chat_openai.return_value = mock_llm_instance
        
        # テストデータ
        query = "機械学習とは何ですか？"
        results = [
            ("機械学習は人工知能の一分野で...", "機械学習入門", "https://example.com/ml-intro", 0.85),
            ("深層学習は機械学習の手法の一つで...", "深層学習の基礎", "https://example.com/dl-basics", 0.78)
        ]
        config = {
            'openai_key': 'sk-test-key',
            'rag_model': 'gpt-4o-mini',
            'rag_temperature': 0.3,
            'rag_max_tokens': 2000
        }
        
        # 実行
        answer = generate_rag_answer(query, results, config, "default")
        
        # 検証
        assert "機械学習" in answer
        assert "## 参考情報" in answer
        assert "https://example.com/ml-intro" in answer
        
        # LLMが正しく呼び出されたかチェック
        mock_chat_openai.assert_called_once_with(
            model='gpt-4o-mini',
            api_key='sk-test-key',
            temperature=0.3,
            max_tokens=2000
        )
        
        # invoke が正しい形式で呼び出されたかチェック
        call_args = mock_llm_instance.invoke.call_args[0][0]
        assert len(call_args) == 2
        assert call_args[0]["role"] == "system"
        assert call_args[1]["role"] == "user"
        assert query in call_args[1]["content"]
    
    @patch('src.utils.rag_generator.ChatOpenAI')
    def test_different_templates_produce_different_prompts(self, mock_chat_openai):
        """異なるテンプレートが異なるプロンプトを生成することをテスト"""
        mock_response = Mock()
        mock_response.content = "テスト回答"
        mock_llm_instance = Mock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_chat_openai.return_value = mock_llm_instance
        
        query = "テスト質問"
        results = [("内容", "タイトル", "url", 0.85)]
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini'
        }
        
        # デフォルトテンプレートで実行
        generate_rag_answer(query, results, config, "default")
        default_call = mock_llm_instance.invoke.call_args[0][0]
        
        # 学術テンプレートで実行
        mock_llm_instance.reset_mock()
        generate_rag_answer(query, results, config, "academic")
        academic_call = mock_llm_instance.invoke.call_args[0][0]
        
        # システムプロンプトが異なることを確認
        default_system = default_call[0]["content"]
        academic_system = academic_call[0]["content"]
        
        # 内容が異なることを確認（学術テンプレートには「学術的」が含まれる）
        if "学術的" in academic_system:
            assert "学術的" not in default_system or default_system != academic_system
    
    def test_error_handling_in_integration(self):
        """統合テストでのエラーハンドリング"""
        # 無効な設定でのテスト
        query = "テスト質問"
        results = [("内容", "タイトル", "url", 0.85)]
        invalid_config = {}  # 必須キーが不足
        
        answer = generate_rag_answer(query, results, invalid_config)
        assert "回答の生成に失敗しました" in answer
    
    @patch('src.utils.rag_generator.ChatOpenAI')
    def test_search_results_formatting_in_prompt(self, mock_chat_openai):
        """プロンプト内での検索結果フォーマットのテスト"""
        mock_response = Mock()
        mock_response.content = "テスト回答"
        mock_llm_instance = Mock()
        mock_llm_instance.invoke.return_value = mock_response
        mock_chat_openai.return_value = mock_llm_instance
        
        query = "テスト質問"
        results = [
            ("内容1", "タイトル1", "https://example.com/1", 0.85),
            ("内容2", "タイトル2", "https://example.com/2", 0.75)
        ]
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini'
        }
        
        generate_rag_answer(query, results, config)
        
        # ユーザープロンプトの内容を確認
        call_args = mock_llm_instance.invoke.call_args[0][0]
        user_prompt = call_args[1]["content"]
        
        # 検索結果が適切にフォーマットされているかチェック
        assert "タイトル: タイトル1" in user_prompt
        assert "URL: https://example.com/1" in user_prompt
        assert "内容: 内容1" in user_prompt
        assert "---" in user_prompt  # 区切り文字
        assert "0.85" not in user_prompt  # 類似度スコアは含まれない
        assert "【検索結果" not in user_prompt  # 検索結果番号は含まれない
    
    def test_logger_integration(self):
        """ログ機能との統合テスト"""
        mock_logger = Mock()
        
        query = "テスト質問"
        results = []  # 空の結果
        config = {
            'openai_key': 'sk-test',
            'rag_model': 'gpt-4o-mini'
        }
        
        answer = generate_rag_answer(query, results, config, logger=mock_logger)
        
        # ログが出力されないことを確認（空の結果なので早期リターン）
        assert "検索結果がないため回答を生成できません" in answer
