"""
Tests for search_embeddings core functions
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from typing import List, Tuple

from search_embeddings import (
    generate_query_embedding,
    search_similar_documents,
    display_results,
    SearchError
)


class TestGenerateQueryEmbedding:
    """質問文埋め込みベクトル生成のテスト"""
    
    def test_generate_query_embedding_success(self):
        """正常な埋め込みベクトル生成"""
        query = "機械学習とは何ですか？"
        config = {
            'openai_key': 'test_key',
            'embedding_model': 'test-model'
        }
        expected_vector = [0.1, 0.2, 0.3, 0.4, 0.5]
        
        with patch('search_embeddings.OpenAIEmbeddings') as mock_embeddings_class:
            mock_embeddings = Mock()
            mock_embeddings.embed_query.return_value = expected_vector
            mock_embeddings_class.return_value = mock_embeddings
            
            with patch('search_embeddings.logger') as mock_logger:
                result = generate_query_embedding(query, config)
                
                # OpenAIEmbeddingsが正しい引数で初期化されたか
                mock_embeddings_class.assert_called_once_with(
                    model='test-model',
                    api_key='test_key'
                )
                
                # embed_queryが正しい引数で呼ばれたか
                mock_embeddings.embed_query.assert_called_once_with(query)
                
                # 結果が正しいか
                assert result == expected_vector
                
                # ログが出力されたか
                assert mock_logger.info.call_count >= 2
    
    def test_generate_query_embedding_api_error(self):
        """OpenAI API エラーの場合"""
        query = "test query"
        config = {
            'openai_key': 'test_key',
            'embedding_model': 'test-model'
        }
        
        with patch('search_embeddings.OpenAIEmbeddings') as mock_embeddings_class:
            mock_embeddings = Mock()
            mock_embeddings.embed_query.side_effect = Exception("API Error")
            mock_embeddings_class.return_value = mock_embeddings
            
            with pytest.raises(Exception) as exc_info:
                generate_query_embedding(query, config)
            
            assert "API Error" in str(exc_info.value)


class TestSearchSimilarDocuments:
    """類似度検索のテスト"""
    
    def test_search_similar_documents_success(self):
        """正常な類似度検索"""
        query_vector = [0.1, 0.2, 0.3]
        table_name = "test_table"
        limit = 5
        threshold = 0.6
        
        # モックの検索結果
        mock_results = [
            ("Document 1", "Title 1", "http://example.com/1", 0.85),
            ("Document 2", "Title 2", "http://example.com/2", 0.72),
            ("Document 3", "Title 3", "http://example.com/3", 0.68)
        ]
        
        # モック接続とカーソル
        mock_cursor = Mock()
        mock_cursor.fetchall.return_value = mock_results
        mock_cursor.__enter__ = Mock(return_value=mock_cursor)
        mock_cursor.__exit__ = Mock(return_value=None)
        
        mock_connection = Mock()
        mock_connection.cursor.return_value = mock_cursor
        
        with patch('search_embeddings.logger') as mock_logger:
            result = search_similar_documents(
                mock_connection, query_vector, table_name, limit, threshold
            )
            
            # SQLが正しく実行されたか
            mock_cursor.execute.assert_called_once()
            sql_call = mock_cursor.execute.call_args[0][0]
            sql_params = mock_cursor.execute.call_args[0][1]
            
            # SQLにテーブル名が含まれているか
            assert table_name in sql_call
            # WHERE句に閾値フィルタが含まれているか
            assert "WHERE" in sql_call
            assert ">=" in sql_call
            # ORDER BY句が含まれているか
            assert "ORDER BY" in sql_call
            # LIMIT句が含まれているか
            assert "LIMIT" in sql_call
            
            # パラメータが正しく渡されたか
            vector_str = '[0.1,0.2,0.3]'
            expected_params = (vector_str, vector_str, threshold, vector_str, limit)
            assert sql_params == expected_params
            
            # 結果が正しく返されたか
            assert result == mock_results
            
            # ログが出力されたか
            assert mock_logger.info.call_count >= 2
    
    def test_search_similar_documents_empty_results(self):
        """検索結果が0件の場合"""
        query_vector = [0.1, 0.2, 0.3]
        table_name = "test_table"
        limit = 5
        threshold = 0.9  # 高い閾値
        
        # 空の検索結果
        mock_results = []
        
        mock_cursor = Mock()
        mock_cursor.fetchall.return_value = mock_results
        mock_cursor.__enter__ = Mock(return_value=mock_cursor)
        mock_cursor.__exit__ = Mock(return_value=None)
        
        mock_connection = Mock()
        mock_connection.cursor.return_value = mock_cursor
        
        with patch('search_embeddings.logger'):
            result = search_similar_documents(
                mock_connection, query_vector, table_name, limit, threshold
            )
            
            assert result == []
    
    def test_search_similar_documents_db_error(self):
        """データベースエラーの場合"""
        query_vector = [0.1, 0.2, 0.3]
        table_name = "test_table"
        limit = 5
        threshold = 0.6
        
        mock_cursor = Mock()
        mock_cursor.execute.side_effect = Exception("Database Error")
        mock_cursor.__enter__ = Mock(return_value=mock_cursor)
        mock_cursor.__exit__ = Mock(return_value=None)
        
        mock_connection = Mock()
        mock_connection.cursor.return_value = mock_cursor
        
        with pytest.raises(Exception) as exc_info:
            search_similar_documents(
                mock_connection, query_vector, table_name, limit, threshold
            )
        
        assert "Database Error" in str(exc_info.value)


class TestDisplayResults:
    """結果表示のテスト"""
    
    def test_display_results_with_results(self, capsys):
        """検索結果がある場合の表示"""
        query = "機械学習"
        threshold = 0.6
        preview_length = 50
        results = [
            ("これは機械学習に関する詳細な説明です。機械学習は人工知能の一分野で...", 
             "機械学習入門", "http://example.com/ml", 0.85),
            ("深層学習について説明します。深層学習は機械学習の手法の一つで...", 
             "深層学習基礎", "http://example.com/dl", 0.72)
        ]
        
        display_results(query, results, threshold, preview_length)
        
        captured = capsys.readouterr()
        output = captured.out
        
        # 基本情報が表示されているか
        assert "機械学習" in output
        assert "0.60" in output  # 閾値
        assert "2 items" in output   # 結果件数
        
        # 各結果が表示されているか
        assert "機械学習入門" in output
        assert "深層学習基礎" in output
        assert "http://example.com/ml" in output
        assert "http://example.com/dl" in output
        assert "0.850" in output  # 類似度
        assert "0.720" in output  # 類似度
        
        # プレビューが適切な長さで表示されているか
        assert "これは機械学習に関する詳細な説明です。機械学習は人工知能の一分野で" in output
        
        # 類似度に応じた絵文字が表示されているか
        assert "🔥" in output  # 0.85 >= 0.8
        assert "📝" in output  # 0.72 < 0.8
    
    def test_display_results_empty_results(self, capsys):
        """検索結果が0件の場合の表示"""
        query = "存在しないトピック"
        threshold = 0.9
        preview_length = 100
        results = []
        
        display_results(query, results, threshold, preview_length)
        
        captured = capsys.readouterr()
        output = captured.out
        
        # 基本情報が表示されているか
        assert "存在しないトピック" in output
        assert "0.90" in output  # 閾値
        assert "0 items" in output   # 結果件数
        
        # 適切なメッセージが表示されているか
        assert "No articles found" in output
        assert "--threshold" in output  # ヒント
    
    def test_display_results_long_content_truncation(self, capsys):
        """長いコンテンツの切り詰めテスト"""
        query = "テスト"
        threshold = 0.5
        preview_length = 20  # 短いプレビュー長
        long_content = "これは非常に長いテキストです。" * 10  # 長いテキスト
        results = [
            (long_content, "テストタイトル", "http://example.com", 0.75)
        ]
        
        display_results(query, results, threshold, preview_length)
        
        captured = capsys.readouterr()
        output = captured.out
        
        # プレビューが切り詰められているか
        assert "これは非常に長いテキストです。これは非常" in output
        assert "..." in output  # 切り詰めマーク
        
        # 元の長いテキスト全体は表示されていないか
        full_repeated_text = "これは非常に長いテキストです。" * 5
        assert full_repeated_text not in output
    
    @pytest.mark.parametrize("similarity,expected_icon", [
        (0.95, "🔥"),  # >= 0.8
        (0.85, "🔥"),  # >= 0.8
        (0.79, "⭐"),  # >= 0.7, < 0.8
        (0.70, "⭐"),  # >= 0.7
        (0.69, "📝"),  # < 0.7
        (0.50, "📝"),  # < 0.7
    ])
    def test_display_results_similarity_icons(self, similarity, expected_icon, capsys):
        """類似度に応じた絵文字表示のテスト"""
        query = "テスト"
        threshold = 0.0
        preview_length = 50
        results = [
            ("テスト内容", "テストタイトル", "http://example.com", similarity)
        ]
        
        display_results(query, results, threshold, preview_length)
        
        captured = capsys.readouterr()
        output = captured.out
        
        assert expected_icon in output
