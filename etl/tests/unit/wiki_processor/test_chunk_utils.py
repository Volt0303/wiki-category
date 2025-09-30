"""Unit tests for chunk_utils module"""

import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from src.utils.chunk_utils import ChunkUtils


class TestChunkUtils:
    """ChunkUtilsクラスのテスト"""
    
    @pytest.fixture
    def chunk_config(self):
        """テスト用チャンク設定"""
        return {
            'chunk_size': 500,
            'chunk_overlap': 100,
            'min_size': 50,
            'parallel_workers': 2
        }
    
    @pytest.fixture
    def chunk_utils(self, chunk_config):
        """ChunkUtilsインスタンス"""
        return ChunkUtils(chunk_config)
    
    @pytest.fixture
    def sample_wiki_data(self):
        """テスト用Wikipedia記事データ"""
        return {
            'id': '815',
            'revid': '2356171',
            'url': 'https://ja.wikipedia.org/wiki?curid=815',
            'title': 'テスト記事',
            'text': 'これはテスト記事です。' * 50  # 約500文字
        }
    
    @pytest.fixture
    def empty_wiki_data(self):
        """空テキストのWikipedia記事データ"""
        return {
            'id': '816',
            'revid': '2356172',
            'url': 'https://ja.wikipedia.org/wiki?curid=816',
            'title': '空の記事',
            'text': ''
        }
    
    @pytest.fixture
    def whitespace_wiki_data(self):
        """空白のみのWikipedia記事データ"""
        return {
            'id': '817',
            'revid': '2356173',
            'url': 'https://ja.wikipedia.org/wiki?curid=817',
            'title': '空白記事',
            'text': '   \n\t  '
        }
    
    def test_should_process_document_valid(self, chunk_utils, sample_wiki_data):
        """有効なテキストの処理判定テスト"""
        assert chunk_utils.should_process_document(sample_wiki_data) is True
    
    def test_should_process_document_empty(self, chunk_utils, empty_wiki_data):
        """空テキストの処理判定テスト"""
        assert chunk_utils.should_process_document(empty_wiki_data) is False
    
    def test_should_process_document_whitespace(self, chunk_utils, whitespace_wiki_data):
        """空白のみテキストの処理判定テスト"""
        assert chunk_utils.should_process_document(whitespace_wiki_data) is False
    
    def test_should_process_document_missing_text(self, chunk_utils):
        """textフィールドが存在しない場合のテスト"""
        data = {'id': '818', 'title': 'テスト'}
        assert chunk_utils.should_process_document(data) is False
    
    def test_create_document(self, chunk_utils, sample_wiki_data):
        """Documentオブジェクト作成テスト"""
        document = chunk_utils.create_document(sample_wiki_data)
        
        assert document.page_content == sample_wiki_data['text']
        assert document.metadata['id'] == '815'
        assert document.metadata['title'] == 'テスト記事'
        assert document.metadata['url'] == 'https://ja.wikipedia.org/wiki?curid=815'
        assert document.metadata['revid'] == '2356171'
    
    def test_create_document_missing_fields(self, chunk_utils):
        """フィールドが不足している場合のDocument作成テスト"""
        incomplete_data = {'text': 'テスト', 'id': '819'}
        document = chunk_utils.create_document(incomplete_data)
        
        assert document.page_content == 'テスト'
        assert document.metadata['id'] == '819'
        assert document.metadata['title'] == ''
        assert document.metadata['url'] == ''
        assert document.metadata['revid'] == ''
    
    def test_chunk_document_valid(self, chunk_utils, sample_wiki_data):
        """有効なテキストのチャンク化テスト"""
        chunks = chunk_utils.chunk_document(sample_wiki_data)
        
        assert len(chunks) > 0
        for chunk in chunks:
            assert 'id' in chunk
            assert 'title' in chunk
            assert 'chunked_text' in chunk
            assert chunk['id'] == '815'
            assert chunk['title'] == 'テスト記事'
            assert len(chunk['chunked_text']) >= chunk_utils.config['min_size']
    
    def test_chunk_document_empty(self, chunk_utils, empty_wiki_data):
        """空テキストのチャンク化テスト"""
        chunks = chunk_utils.chunk_document(empty_wiki_data)
        assert len(chunks) == 0
    
    def test_chunk_document_too_short(self, chunk_utils):
        """最小サイズ未満のテキストのチャンク化テスト"""
        short_data = {
            'id': '820',
            'title': '短い記事',
            'text': '短いテキスト',  # min_size (50) より短い
            'url': 'test',
            'revid': '123'
        }
        chunks = chunk_utils.chunk_document(short_data)
        assert len(chunks) == 0
    
    def test_chunk_document_large_text(self, chunk_utils):
        """大きなテキストのチャンク化テスト"""
        large_data = {
            'id': '821',
            'title': '大きな記事',
            'text': 'これは大きなテキストです。' * 200,  # 約2000文字
            'url': 'test',
            'revid': '123'
        }
        chunks = chunk_utils.chunk_document(large_data)
        
        assert len(chunks) > 1  # 複数チャンクに分割されるはず
        for chunk in chunks:
            assert len(chunk['chunked_text']) <= chunk_utils.config['chunk_size'] + chunk_utils.config['chunk_overlap']
    
    def test_process_file_success(self, chunk_utils, sample_wiki_data, empty_wiki_data):
        """ファイル処理成功テスト"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # テスト用入力ファイル作成
            input_path = Path(temp_dir) / 'input.jsonl'
            with open(input_path, 'w', encoding='utf-8') as f:
                f.write(json.dumps(sample_wiki_data, ensure_ascii=False) + '\n')
                f.write(json.dumps(empty_wiki_data, ensure_ascii=False) + '\n')
            
            # 出力ファイル
            output_path = Path(temp_dir) / 'output.jsonl'
            
            # 処理実行
            total, processed, skipped, chunks = chunk_utils.process_file(input_path, output_path)
            
            # 結果検証
            assert total == 2
            assert processed == 1
            assert skipped == 1
            assert chunks > 0
            assert output_path.exists()
            
            # 出力ファイル内容確認
            with open(output_path, 'r', encoding='utf-8') as f:
                output_data = [json.loads(line) for line in f]
            
            assert len(output_data) == chunks
            for item in output_data:
                assert 'chunked_text' in item
                assert item['id'] == '815'
    
    def test_process_file_all_empty(self, chunk_utils, empty_wiki_data):
        """全て空テキストの場合のファイル処理テスト"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # テスト用入力ファイル作成
            input_path = Path(temp_dir) / 'input.jsonl'
            with open(input_path, 'w', encoding='utf-8') as f:
                f.write(json.dumps(empty_wiki_data, ensure_ascii=False) + '\n')
            
            # 出力ファイル
            output_path = Path(temp_dir) / 'output.jsonl'
            
            # 処理実行
            total, processed, skipped, chunks = chunk_utils.process_file(input_path, output_path)
            
            # 結果検証
            assert total == 1
            assert processed == 0
            assert skipped == 1
            assert chunks == 0
            assert not output_path.exists()  # 空ファイルは削除される
    
    def test_process_file_invalid_json(self, chunk_utils):
        """不正なJSONを含むファイル処理テスト"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # テスト用入力ファイル作成
            input_path = Path(temp_dir) / 'input.jsonl'
            with open(input_path, 'w', encoding='utf-8') as f:
                f.write('{"valid": "json"}\n')
                f.write('invalid json line\n')
                f.write('{"another": "valid"}\n')
            
            # 出力ファイル
            output_path = Path(temp_dir) / 'output.jsonl'
            
            # 処理実行（エラーがあっても続行）
            total, processed, skipped, chunks = chunk_utils.process_file(input_path, output_path)
            
            # エラー行はカウントされない
            assert total == 2  # 有効な行のみカウント
    
    def test_get_statistics_summary(self, chunk_utils):
        """統計サマリー計算テスト"""
        results = [
            (10, 8, 2, 15),  # total, processed, skipped, chunks
            (5, 4, 1, 8),
            (20, 18, 2, 30)
        ]
        
        summary = chunk_utils.get_statistics_summary(results)
        
        assert summary['total_articles'] == 35
        assert summary['processed_articles'] == 30
        assert summary['skipped_articles'] == 5
        assert summary['total_chunks'] == 53
        assert summary['files_processed'] == 3
    
    def test_text_splitter_configuration(self, chunk_config):
        """TextSplitter設定テスト"""
        chunk_utils = ChunkUtils(chunk_config)
        splitter = chunk_utils.text_splitter
        
        # LangChain v0.3系では_chunk_sizeプロパティを使用
        assert splitter._chunk_size == 500
        assert splitter._chunk_overlap == 100
        assert splitter._length_function == len
        assert splitter._is_separator_regex is False
        assert "\n\n" in splitter._separators
        assert "。" in splitter._separators
