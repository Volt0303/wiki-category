"""Unit tests for wiki_chunker module"""

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.core.wiki_chunker import WikiChunker


@patch('src.core.wiki_chunker.config')
class TestWikiChunker:
    """WikiChunkerクラスのテスト"""
    
    @pytest.fixture
    def mock_config(self):
        """モック設定"""
        config = Mock()
        config.get_chunk_config.return_value = {
            'chunk_size': 500,
            'chunk_overlap': 100,
            'min_size': 50,
            'parallel_workers': 2
        }
        config.get_json_data_dir.return_value = Path('/test/json')
        config.get_chunked_data_dir.return_value = Path('/test/chunked')
        config.validate.return_value = True
        return config
    
    @pytest.fixture
    def temp_data_structure(self):
        """テスト用データ構造作成"""
        with tempfile.TemporaryDirectory() as temp_dir:
            base_dir = Path(temp_dir)
            
            # JSON ディレクトリ構造作成
            json_dir = base_dir / 'json'
            json_dir.mkdir()
            
            aa_dir = json_dir / 'AA'
            aa_dir.mkdir()
            
            # テスト用JSONLファイル作成
            test_data = [
                {
                    'id': '815',
                    'revid': '2356171',
                    'url': 'https://ja.wikipedia.org/wiki?curid=815',
                    'title': 'テスト記事1',
                    'text': 'これはテスト記事です。' * 50
                },
                {
                    'id': '816',
                    'revid': '2356172',
                    'url': 'https://ja.wikipedia.org/wiki?curid=816',
                    'title': 'テスト記事2',
                    'text': ''  # 空テキスト
                },
                {
                    'id': '817',
                    'revid': '2356173',
                    'url': 'https://ja.wikipedia.org/wiki?curid=817',
                    'title': 'テスト記事3',
                    'text': 'これも長いテスト記事です。' * 100
                }
            ]
            
            wiki_file = aa_dir / 'wiki_00'
            with open(wiki_file, 'w', encoding='utf-8') as f:
                for data in test_data:
                    f.write(json.dumps(data, ensure_ascii=False) + '\n')
            
            # チャンク出力ディレクトリ
            chunked_dir = base_dir / 'chunked'
            chunked_dir.mkdir()
            
            yield {
                'base_dir': base_dir,
                'json_dir': json_dir,
                'chunked_dir': chunked_dir,
                'wiki_file': wiki_file
            }
    
    def test_init(self, mock_config_global, mock_config):
        """初期化テスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        
        chunker = WikiChunker()
        
        assert chunker.config == mock_config_global
        assert chunker.chunk_config == mock_config.get_chunk_config()
        mock_config.validate.assert_called_once()
    
    @patch('src.core.wiki_chunker.FileScanner')
    @patch('src.core.wiki_chunker.ChunkUtils')
    def test_chunk_file_success(self, mock_chunk_utils_class, mock_scanner_class, 
                               mock_config_global, mock_config, temp_data_structure):
        """単一ファイルチャンク化成功テスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        # ChunkUtilsのモック設定
        mock_chunk_utils = Mock()
        mock_chunk_utils.process_file.return_value = (3, 2, 1, 5)  # total, processed, skipped, chunks
        mock_chunk_utils_class.return_value = mock_chunk_utils
        
        chunker = WikiChunker()
        
        input_path = temp_data_structure['wiki_file']
        output_path = temp_data_structure['chunked_dir'] / 'output.jsonl'
        
        result = chunker.chunk_file(input_path, output_path)
        
        assert result == (3, 2, 1, 5)
        mock_chunk_utils.process_file.assert_called_once_with(input_path, output_path)
    
    @patch('src.core.wiki_chunker.FileScanner')
    def test_chunk_all_no_files(self, mock_scanner_class, mock_config_global, mock_config):
        """ファイルが見つからない場合のテスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        # FileScannerのモック設定
        mock_scanner = Mock()
        mock_scanner.get_all_file_pairs.return_value = []
        mock_scanner_class.return_value = mock_scanner
        
        chunker = WikiChunker()
        result = chunker.chunk_all()
        
        assert result is True
        mock_scanner.get_all_file_pairs.assert_called_once_with(None)
    
    @patch('src.core.wiki_chunker.FileScanner')
    def test_chunk_all_existing_files(self, mock_scanner_class, mock_config_global, mock_config):
        """既存ファイルありの場合のテスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        # FileScannerのモック設定
        mock_scanner = Mock()
        mock_scanner.get_all_file_pairs.return_value = [(Path('input1'), Path('output1'))]
        mock_scanner.check_existing_outputs.return_value = []  # 全て既存
        mock_scanner_class.return_value = mock_scanner
        
        chunker = WikiChunker()
        result = chunker.chunk_all()
        
        assert result is True
        mock_scanner.check_existing_outputs.assert_called_once()
    
    @patch('src.core.wiki_chunker.FileScanner')
    def test_chunk_all_invalid_inputs(self, mock_scanner_class, mock_config_global, mock_config):
        """無効な入力ファイルの場合のテスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        # FileScannerのモック設定
        mock_scanner = Mock()
        mock_scanner.get_all_file_pairs.return_value = [(Path('input1'), Path('output1'))]
        mock_scanner.check_existing_outputs.return_value = [(Path('input1'), Path('output1'))]
        mock_scanner.validate_input_files.return_value = []  # 全て無効
        mock_scanner_class.return_value = mock_scanner
        
        chunker = WikiChunker()
        result = chunker.chunk_all()
        
        assert result is False
    
    @patch('src.core.wiki_chunker.FileScanner')
    @patch('src.core.wiki_chunker.ChunkUtils')
    def test_chunk_all_sequential_processing(self, mock_chunk_utils_class, mock_scanner_class, 
                                           mock_config_global, mock_config):
        """逐次処理テスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        # モック設定
        file_pairs = [(Path('input1'), Path('output1')), (Path('input2'), Path('output2'))]
        
        mock_scanner = Mock()
        mock_scanner.get_all_file_pairs.return_value = file_pairs
        mock_scanner.check_existing_outputs.return_value = file_pairs
        mock_scanner.validate_input_files.return_value = file_pairs
        mock_scanner_class.return_value = mock_scanner
        
        mock_chunk_utils = Mock()
        mock_chunk_utils.process_file.return_value = (10, 8, 2, 15)
        mock_chunk_utils.get_statistics_summary.return_value = {
            'total_articles': 20, 'processed_articles': 16, 
            'skipped_articles': 4, 'total_chunks': 30, 'files_processed': 2
        }
        mock_chunk_utils_class.return_value = mock_chunk_utils
        
        chunker = WikiChunker()
        result = chunker.chunk_all(parallel=False)
        
        assert result is True
        assert mock_chunk_utils.process_file.call_count == 2
    
    @patch('src.core.wiki_chunker.FileScanner')
    @patch('src.core.wiki_chunker.process_single_file')
    @patch('src.core.wiki_chunker.ProcessPoolExecutor')
    def test_chunk_all_parallel_processing(self, mock_executor_class, mock_process_func,
                                         mock_scanner_class, mock_config_global, mock_config):
        """並列処理テスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        # モック設定
        file_pairs = [(Path('input1'), Path('output1')), (Path('input2'), Path('output2'))]
        
        mock_scanner = Mock()
        mock_scanner.get_all_file_pairs.return_value = file_pairs
        mock_scanner.check_existing_outputs.return_value = file_pairs
        mock_scanner.validate_input_files.return_value = file_pairs
        mock_scanner_class.return_value = mock_scanner
        
        # ProcessPoolExecutorのモック
        mock_future1 = Mock()
        mock_future1.result.return_value = (10, 8, 2, 15)
        mock_future2 = Mock()
        mock_future2.result.return_value = (5, 4, 1, 8)
        
        mock_executor = Mock()
        mock_executor.__enter__ = Mock(return_value=mock_executor)
        mock_executor.__exit__ = Mock(return_value=None)
        mock_executor.submit.side_effect = [mock_future1, mock_future2]
        mock_executor_class.return_value = mock_executor
        
        # as_completedのモック
        with patch('src.core.wiki_chunker.as_completed', return_value=[mock_future1, mock_future2]):
            chunker = WikiChunker()
            # ChunkUtilsのget_statistics_summaryをモック
            chunker.chunk_utils.get_statistics_summary = Mock(return_value={
                'total_articles': 15, 'processed_articles': 12,
                'skipped_articles': 3, 'total_chunks': 23, 'files_processed': 2
            })
            
            result = chunker.chunk_all(parallel=True)
        
        assert result is True
        assert mock_executor.submit.call_count == 2
    
    def test_chunk_directory(self, mock_config_global, mock_config):
        """特定ディレクトリ処理テスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        chunker = WikiChunker()
        
        # chunk_allをモック
        with patch.object(chunker, 'chunk_all', return_value=True) as mock_chunk_all:
            result = chunker.chunk_directory('AA', force=True)
            
            assert result is True
            mock_chunk_all.assert_called_once_with(target_directory='AA', force=True)
    
    @patch('src.core.wiki_chunker.FileScanner')
    def test_chunk_all_exception_handling(self, mock_scanner_class, mock_config_global, mock_config):
        """例外処理テスト"""
        # WikiChunkerで直接configにアクセスするのでパッチ
        mock_config_global.get_chunk_config = mock_config.get_chunk_config
        mock_config_global.validate = mock_config.validate
        mock_config_global.get_json_data_dir = mock_config.get_json_data_dir
        mock_config_global.get_chunked_data_dir = mock_config.get_chunked_data_dir
        
        # FileScannerで例外発生
        mock_scanner = Mock()
        mock_scanner.get_all_file_pairs.side_effect = Exception("Test error")
        mock_scanner_class.return_value = mock_scanner
        
        chunker = WikiChunker()
        result = chunker.chunk_all()
        
        assert result is False
    
    @patch('src.core.wiki_chunker.ChunkUtils')
    def test_process_single_file_function(self, mock_chunk_utils_class, mock_config_global):
        """独立関数process_single_fileのテスト"""
        from src.core.wiki_chunker import process_single_file
        
        mock_chunk_utils = Mock()
        mock_chunk_utils.process_file.return_value = (5, 4, 1, 8)
        mock_chunk_utils_class.return_value = mock_chunk_utils
        
        input_path = Path('test_input')
        output_path = Path('test_output')
        chunk_config = {'chunk_size': 500}
        
        result = process_single_file(input_path, output_path, chunk_config)
        
        assert result == (5, 4, 1, 8)
        mock_chunk_utils_class.assert_called_once_with(chunk_config)
        mock_chunk_utils.process_file.assert_called_once_with(input_path, output_path)
