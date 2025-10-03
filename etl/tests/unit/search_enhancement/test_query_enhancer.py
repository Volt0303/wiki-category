"""
Test cases for query_enhancer module
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import os

from src.utils.query_enhancer import (
    load_system_prompt_template,
    enhance_query_with_llm,
    list_available_templates
)


class TestLoadSystemPromptTemplate:
    """load_system_prompt_template関数のテスト"""
    
    def test_load_existing_template(self):
        """既存のテンプレートファイルを正常に読み込む"""
        # テンプレートファイルが存在する場合のテスト
        with tempfile.TemporaryDirectory() as temp_dir:
            template_dir = Path(temp_dir) / "templates" / "system_prompts"
            template_dir.mkdir(parents=True)
            
            # テストテンプレートファイルを作成
            template_file = template_dir / "test.txt"
            template_content = "テストプロンプト内容"
            template_file.write_text(template_content, encoding='utf-8')
            
            # パッチを適用してテンプレートディレクトリを変更
            with patch('src.utils.query_enhancer.Path') as mock_path:
                mock_path.return_value = template_file
                result = load_system_prompt_template("test")
                assert result == template_content
    
    def test_load_default_template_fallback(self):
        """指定テンプレートが存在しない場合、デフォルトにフォールバック"""
        with tempfile.TemporaryDirectory() as temp_dir:
            template_dir = Path(temp_dir) / "templates" / "system_prompts"
            template_dir.mkdir(parents=True)
            
            # デフォルトテンプレートのみ作成
            default_file = template_dir / "default.txt"
            default_content = "デフォルトプロンプト"
            default_file.write_text(default_content, encoding='utf-8')
            
            with patch('src.utils.query_enhancer.Path') as mock_path:
                def path_side_effect(path_str):
                    if "nonexistent.txt" in path_str:
                        return Path(temp_dir) / "nonexistent.txt"  # 存在しないファイル
                    elif "default.txt" in path_str:
                        return default_file
                    return Path(path_str)
                
                mock_path.side_effect = path_side_effect
                result = load_system_prompt_template("nonexistent")
                assert result == default_content
    
    def test_load_hardcoded_fallback(self):
        """テンプレートファイルが全く存在しない場合、ハードコードされたプロンプトを返す"""
        with patch('src.utils.query_enhancer.Path') as mock_path_class:
            # 存在しないパスを返すMockを設定
            mock_path_obj = Mock()
            mock_path_obj.exists.return_value = False
            
            # Path() の呼び出しと / 演算子をモック
            mock_path_class.return_value = mock_path_obj
            mock_path_obj.__truediv__ = Mock(return_value=mock_path_obj)
            
            result = load_system_prompt_template("any")
            expected = "検索クエリ拡張の専門家として、関連キーワードを追加してクエリを拡張してください。拡張されたクエリのみを返し、説明は不要です。"
            assert result == expected


class TestEnhanceQueryWithLLM:
    """enhance_query_with_llm関数のテスト"""
    
    def test_successful_enhancement(self):
        """正常なクエリ拡張のテスト"""
        # モックの設定
        mock_response = Mock()
        mock_response.content = "機械学習 アルゴリズム 深層学習 neural network"
        
        mock_chat_llm = Mock()
        mock_chat_llm.invoke.return_value = mock_response
        
        mock_logger = Mock()
        
        config = {
            'enhancement_model': 'gpt-5-mini',
            'openai_key': 'test-key',
            'enhancement_temperature': 0.1
        }
        
        with patch('src.utils.query_enhancer.ChatOpenAI', return_value=mock_chat_llm), \
             patch('src.utils.query_enhancer.load_system_prompt_template', return_value="test prompt"):
            
            result = enhance_query_with_llm("機械学習", config, "default", mock_logger)
            
            # 結果の検証
            assert result == "機械学習 アルゴリズム 深層学習 neural network"
            
            # ChatOpenAIが正しい引数で呼ばれたかチェック
            mock_chat_llm.invoke.assert_called_once()
            call_args = mock_chat_llm.invoke.call_args[0][0]
            assert len(call_args) == 2
            assert call_args[0]["role"] == "system"
            assert call_args[1]["role"] == "user"
            assert call_args[1]["content"] == "機械学習"
            
            # ログが正しく呼ばれたかチェック
            mock_logger.info.assert_called()
    
    def test_enhancement_with_custom_config(self):
        """カスタム設定でのクエリ拡張テスト"""
        mock_response = Mock()
        mock_response.content = "enhanced query"
        
        mock_chat_llm = Mock()
        mock_chat_llm.invoke.return_value = mock_response
        
        config = {
            'enhancement_model': 'gpt-4o',
            'openai_key': 'custom-key',
            'enhancement_temperature': 0.5
        }
        
        with patch('src.utils.query_enhancer.ChatOpenAI') as mock_chat_openai, \
             patch('src.utils.query_enhancer.load_system_prompt_template', return_value="prompt"):
            
            mock_chat_openai.return_value = mock_chat_llm
            
            result = enhance_query_with_llm("test query", config, "academic")
            
            # ChatOpenAIが正しい設定で初期化されたかチェック
            mock_chat_openai.assert_called_once_with(
                model='gpt-4o',
                api_key='custom-key',
                temperature=0.5
            )
            
            assert result == "enhanced query"
    
    def test_enhancement_failure_fallback(self):
        """LLM呼び出し失敗時のフォールバック処理テスト"""
        mock_chat_llm = Mock()
        mock_chat_llm.invoke.side_effect = Exception("API Error")
        
        mock_logger = Mock()
        
        config = {
            'enhancement_model': 'gpt-5-mini',
            'openai_key': 'test-key',
            'enhancement_temperature': 0.1
        }
        
        with patch('src.utils.query_enhancer.ChatOpenAI', return_value=mock_chat_llm), \
             patch('src.utils.query_enhancer.load_system_prompt_template', return_value="prompt"):
            
            original_query = "test query"
            result = enhance_query_with_llm(original_query, config, "default", mock_logger)
            
            # 元のクエリがそのまま返されることを確認
            assert result == original_query
            
            # 警告ログが出力されることを確認
            mock_logger.warning.assert_called_once()
            warning_call = mock_logger.warning.call_args[0][0]
            assert "Query enhancement failed" in warning_call
    
    def test_enhancement_with_default_values(self):
        """デフォルト値でのクエリ拡張テスト"""
        mock_response = Mock()
        mock_response.content = "  enhanced query  "  # 前後に空白
        
        mock_chat_llm = Mock()
        mock_chat_llm.invoke.return_value = mock_response
        
        config = {
            'openai_key': 'test-key'
            # enhancement_model と enhancement_temperature は未設定
        }
        
        with patch('src.utils.query_enhancer.ChatOpenAI') as mock_chat_openai, \
             patch('src.utils.query_enhancer.load_system_prompt_template', return_value="prompt"):
            
            mock_chat_openai.return_value = mock_chat_llm
            
            result = enhance_query_with_llm("query", config)
            
            # デフォルト値が使用されることを確認
            mock_chat_openai.assert_called_once_with(
                model='gpt-5-mini',  # デフォルト値
                api_key='test-key',
                temperature=0.1  # デフォルト値
            )
            
            # 空白が除去されることを確認
            assert result == "enhanced query"


class TestListAvailableTemplates:
    """list_available_templates関数のテスト"""
    
    def test_list_existing_templates(self):
        """既存のテンプレートファイル一覧を取得"""
        with tempfile.TemporaryDirectory() as temp_dir:
            template_dir = Path(temp_dir) / "templates" / "system_prompts"
            template_dir.mkdir(parents=True)
            
            # テストテンプレートファイルを作成
            (template_dir / "default.txt").write_text("default")
            (template_dir / "academic.txt").write_text("academic")
            (template_dir / "technical.txt").write_text("technical")
            (template_dir / "not_template.md").write_text("not template")  # .txtでないファイル
            
            with patch('src.utils.query_enhancer.Path') as mock_path:
                mock_path.return_value = template_dir
                
                result = list_available_templates()
                
                # .txtファイルのみが含まれることを確認
                expected = ["default", "academic", "technical"]
                assert sorted(result) == sorted(expected)
    
    def test_list_templates_directory_not_exists(self):
        """テンプレートディレクトリが存在しない場合"""
        with patch('src.utils.query_enhancer.Path') as mock_path:
            mock_path_obj = Mock()
            mock_path_obj.exists.return_value = False
            mock_path.return_value = mock_path_obj
            
            result = list_available_templates()
            
            # デフォルトのリストが返されることを確認
            assert result == ["default"]
    
    def test_list_templates_empty_directory(self):
        """空のテンプレートディレクトリの場合"""
        with tempfile.TemporaryDirectory() as temp_dir:
            template_dir = Path(temp_dir) / "templates" / "system_prompts"
            template_dir.mkdir(parents=True)
            
            with patch('src.utils.query_enhancer.Path') as mock_path:
                mock_path.return_value = template_dir
                
                result = list_available_templates()
                
                # 空のリストが返されることを確認
                assert result == []


# 統合テスト
class TestQueryEnhancerIntegration:
    """クエリ拡張機能の統合テスト"""
    
    def test_end_to_end_enhancement_flow(self):
        """エンドツーエンドのクエリ拡張フローテスト"""
        # 実際のテンプレートファイルを使用した統合テスト
        with tempfile.TemporaryDirectory() as temp_dir:
            template_dir = Path(temp_dir) / "templates" / "system_prompts"
            template_dir.mkdir(parents=True)
            
            # 実際のテンプレートファイルの内容を使用
            template_content = """検索クエリ拡張の専門家として、関連キーワード・同義語・類義語を追加してクエリを拡張してください。

拡張方針:
- 関連するキーワードを追加
- 同義語や類義語を含める
- 専門用語がある場合は関連概念も追加
- 日本語と英語の両方を考慮

制約:
- 元の意図を変えない
- 200文字以内に収める
- キーワードをスペース区切りで出力
- 拡張されたクエリのみを返し、説明は不要"""
            (template_dir / "default.txt").write_text(template_content, encoding='utf-8')
            
            # モックレスポンス
            mock_response = Mock()
            mock_response.content = "機械学習 machine learning AI 人工知能"
            
            mock_chat_llm = Mock()
            mock_chat_llm.invoke.return_value = mock_response
            
            config = {
                'enhancement_model': 'gpt-5-mini',
                'openai_key': 'test-key',
                'enhancement_temperature': 0.1
            }
            
            with patch('src.utils.query_enhancer.ChatOpenAI', return_value=mock_chat_llm), \
                 patch('src.utils.query_enhancer.Path') as mock_path:
                
                # パスモックの設定
                def path_side_effect(path_str):
                    if "default.txt" in str(path_str):
                        return template_dir / "default.txt"
                    return Path(path_str)
                
                mock_path.side_effect = path_side_effect
                
                result = enhance_query_with_llm("機械学習", config, "default")
                
                # 結果の検証
                assert result == "機械学習 machine learning AI 人工知能"
                
                # LLMに正しいプロンプトが渡されたかチェック
                call_args = mock_chat_llm.invoke.call_args[0][0]
                assert call_args[0]["content"] == template_content
                assert call_args[1]["content"] == "機械学習"
