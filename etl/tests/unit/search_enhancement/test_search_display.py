"""
Test cases for search_display module
"""
import pytest
from unittest.mock import patch
from io import StringIO

from src.utils.search_display import display_query_info


class TestDisplayQueryInfo:
    """display_query_info関数のテスト"""
    
    def test_display_without_enhancement(self):
        """クエリ拡張が無効な場合の表示テスト"""
        with patch('builtins.print') as mock_print:
            display_query_info(
                original_query="機械学習",
                enhanced_query="機械学習",
                enhancement_enabled=False,
                model_name=None
            )
            
            # print呼び出しの検証
            calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
            
            assert '🔍 Original Query: "機械学習"' in calls
            assert '🤖 Query Enhancement: DISABLED' in calls
            assert '' in calls  # 空行
            
            # 拡張関連の表示がないことを確認
            enhanced_calls = [call for call in calls if 'Enhanced by' in call]
            assert len(enhanced_calls) == 0
    
    def test_display_with_enhancement_no_change(self):
        """クエリ拡張が有効だが変更がない場合の表示テスト"""
        with patch('builtins.print') as mock_print:
            display_query_info(
                original_query="機械学習",
                enhanced_query="機械学習",
                enhancement_enabled=True,
                model_name="gpt-5-mini"
            )
            
            calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
            
            assert '🔍 Original Query: "機械学習"' in calls
            assert '🤖 Enhanced by gpt-5-mini: "機械学習"' in calls
            assert '' in calls  # 空行
            
            # 変更がないので拡張メッセージは表示されない
            enhanced_message_calls = [call for call in calls if '✨ Query was enhanced' in call]
            assert len(enhanced_message_calls) == 0
    
    def test_display_with_enhancement_and_change(self):
        """クエリ拡張が有効で変更がある場合の表示テスト"""
        with patch('builtins.print') as mock_print:
            display_query_info(
                original_query="機械学習",
                enhanced_query="機械学習 アルゴリズム 深層学習 neural network",
                enhancement_enabled=True,
                model_name="gpt-5-mini"
            )
            
            calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
            
            assert '🔍 Original Query: "機械学習"' in calls
            assert '🤖 Enhanced by gpt-5-mini: "機械学習 アルゴリズム 深層学習 neural network"' in calls
            assert '✨ Query was enhanced for better search' in calls
            assert '' in calls  # 空行
    
    def test_display_with_different_models(self):
        """異なるモデル名での表示テスト"""
        test_cases = [
            ("gpt-5-mini", "gpt-5-mini"),
            ("gpt-4o", "gpt-4o"),
            ("gpt-3.5-turbo", "gpt-3.5-turbo"),
            (None, "None")  # Noneの場合
        ]
        
        for model_name, expected_display in test_cases:
            with patch('builtins.print') as mock_print:
                display_query_info(
                    original_query="test",
                    enhanced_query="test enhanced",
                    enhancement_enabled=True,
                    model_name=model_name
                )
                
                calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
                enhanced_call = [call for call in calls if 'Enhanced by' in call][0]
                assert f'Enhanced by {expected_display}:' in enhanced_call
    
    def test_display_with_long_queries(self):
        """長いクエリでの表示テスト"""
        long_original = "機械学習" * 50  # 150文字
        long_enhanced = "機械学習 深層学習 ニューラルネットワーク" * 20  # 長い拡張クエリ
        
        with patch('builtins.print') as mock_print:
            display_query_info(
                original_query=long_original,
                enhanced_query=long_enhanced,
                enhancement_enabled=True,
                model_name="gpt-5-mini"
            )
            
            calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
            
            # 長いクエリも正しく表示されることを確認
            original_call = [call for call in calls if 'Original Query:' in call][0]
            assert long_original in original_call
            
            enhanced_call = [call for call in calls if 'Enhanced by' in call][0]
            assert long_enhanced in enhanced_call
    
    def test_display_with_special_characters(self):
        """特殊文字を含むクエリでの表示テスト"""
        special_query = 'テスト "引用符" & <タグ> 改行\n含む'
        enhanced_special = 'テスト "引用符" & <タグ> 改行\n含む 拡張版'
        
        with patch('builtins.print') as mock_print:
            display_query_info(
                original_query=special_query,
                enhanced_query=enhanced_special,
                enhancement_enabled=True,
                model_name="gpt-5-mini"
            )
            
            calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
            
            # 特殊文字が正しく表示されることを確認
            original_call = [call for call in calls if 'Original Query:' in call][0]
            assert special_query in original_call
            
            enhanced_call = [call for call in calls if 'Enhanced by' in call][0]
            assert enhanced_special in enhanced_call
    
    def test_display_call_count(self):
        """print関数の呼び出し回数テスト"""
        # 拡張無効の場合
        with patch('builtins.print') as mock_print:
            display_query_info("test", "test", False, None)
            assert mock_print.call_count == 3  # Original + Disabled + 空行
        
        # 拡張有効・変更なしの場合
        with patch('builtins.print') as mock_print:
            display_query_info("test", "test", True, "gpt-5-mini")
            assert mock_print.call_count == 3  # Original + Enhanced + 空行
        
        # 拡張有効・変更ありの場合
        with patch('builtins.print') as mock_print:
            display_query_info("test", "test enhanced", True, "gpt-5-mini")
            assert mock_print.call_count == 4  # Original + Enhanced + Enhancement message + 空行
    
    def test_display_output_format(self):
        """出力フォーマットの詳細テスト"""
        with patch('builtins.print') as mock_print:
            display_query_info(
                original_query="機械学習",
                enhanced_query="機械学習 AI",
                enhancement_enabled=True,
                model_name="gpt-5-mini"
            )
            
            calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
            
            # 各行のフォーマットを詳細チェック
            assert calls[0] == '🔍 Original Query: "機械学習"'
            assert calls[1] == '🤖 Enhanced by gpt-5-mini: "機械学習 AI"'
            assert calls[2] == '✨ Query was enhanced for better search'
            assert calls[3] == ''  # 空行
    
    def test_display_empty_queries(self):
        """空のクエリでの表示テスト"""
        with patch('builtins.print') as mock_print:
            display_query_info(
                original_query="",
                enhanced_query="",
                enhancement_enabled=False,
                model_name=None
            )
            
            calls = [str(call.args[0]) if call.args else '' for call in mock_print.call_args_list]
            
            assert '🔍 Original Query: ""' in calls
            assert '🤖 Query Enhancement: DISABLED' in calls


# パフォーマンステスト
class TestDisplayPerformance:
    """表示機能のパフォーマンステスト"""
    
    def test_display_performance_with_large_query(self):
        """大きなクエリでのパフォーマンステスト"""
        import time
        
        # 非常に長いクエリを生成
        large_query = "機械学習 " * 1000  # 約5000文字
        large_enhanced = "機械学習 深層学習 " * 1000  # 約10000文字
        
        with patch('builtins.print'):
            start_time = time.time()
            
            display_query_info(
                original_query=large_query,
                enhanced_query=large_enhanced,
                enhancement_enabled=True,
                model_name="gpt-5-mini"
            )
            
            elapsed_time = time.time() - start_time
            
            # 表示処理が1秒以内に完了することを確認
            assert elapsed_time < 1.0
