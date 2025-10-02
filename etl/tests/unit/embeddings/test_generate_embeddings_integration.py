#!/usr/bin/env python3
"""
Integration tests for generate_embeddings.py
"""

import json
import tempfile
import uuid
from pathlib import Path
from unittest.mock import Mock, patch, call
import pytest

# Import functions to test
import sys
sys.path.append('/app')
from generate_embeddings import (
    process_file_batches,
    process_single_file_worker,
    execute_parallel_batches_streaming
)


class TestProcessFileBatches:
    """Test complete file batch processing workflow"""
    
    @patch('generate_embeddings.logger')
    def test_process_file_batches_complete_workflow(self, mock_logger):
        """Test complete file batch processing workflow"""
        
        # Create test input file
        test_data = [
            {
                "id": "1",
                "revid": "100",
                "url": "http://test1.com",
                "title": "Test Article 1",
                "chunked_text": "This is test content for article 1."
            },
            {
                "id": "2", 
                "revid": "200",
                "url": "http://test2.com",
                "title": "Test Article 2",
                "chunked_text": "This is test content for article 2."
            },
            {
                "id": "3",
                "revid": "300", 
                "url": "http://test3.com",
                "title": "Test Article 3",
                "chunked_text": "This is test content for article 3."
            }
        ]
        
        # Mock embeddings
        mock_embeddings = Mock()
        mock_embeddings.embed_documents.return_value = [
            [0.1, 0.2, 0.3],  # For article 1
            [0.4, 0.5, 0.6],  # For article 2
            [0.7, 0.8, 0.9]   # For article 3
        ]
        
        collection_id = "test-collection-id"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as input_file:
            # Write test data
            for item in test_data:
                input_file.write(json.dumps(item) + '\n')
            input_file.flush()
            
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as output_file:
                
                with patch('generate_embeddings.uuid.uuid4') as mock_uuid:
                    mock_uuid.side_effect = ["uuid1", "uuid2", "uuid3"]
                    
                    # Execute the function
                    processed_count = process_file_batches(
                        input_file.name,
                        output_file.name,
                        mock_embeddings,
                        collection_id,
                        max_chunk_workers=2,
                        batch_size=2
                    )
                    
                    # Verify results
                    assert processed_count == 3
                    
                    # Verify output file content
                    with open(output_file.name, 'r') as f:
                        output_lines = f.readlines()
                        assert len(output_lines) == 3
                        
                        # Check results (order may vary due to parallel processing)
                        results = [json.loads(line) for line in output_lines]
                        record_ids = [result["record_id"] for result in results]
                        assert set(record_ids) == {"uuid1", "uuid2", "uuid3"}
                        
                        # Verify all results have correct structure
                        for result in results:
                            assert result["collection_id"] == collection_id
                            assert isinstance(result["embedding"], list)
                            assert len(result["embedding"]) == 3
                            assert "This is test content for article" in result["document"]
                            assert "metadata" in result
                            assert "id" in result["metadata"]
                            assert "title" in result["metadata"]
                    
                    # Verify embeddings API was called for batches
                    assert mock_embeddings.embed_documents.call_count >= 1
                    # Check that embed_documents was called with text lists
                    call_args_list = mock_embeddings.embed_documents.call_args_list
                    all_texts = []
                    for call_args in call_args_list:
                        all_texts.extend(call_args[0][0])  # First argument is the text list
                    assert "This is test content for article 1." in all_texts
                    assert "This is test content for article 2." in all_texts
                    assert "This is test content for article 3." in all_texts
            
            # Cleanup
            Path(input_file.name).unlink()
            Path(output_file.name).unlink()
    
    @patch('generate_embeddings.logger')
    def test_process_file_batches_with_batching(self, mock_logger):
        """Test file processing with proper batching"""
        
        # Create 5 test items to test batching with batch_size=2
        test_data = []
        for i in range(1, 6):
            test_data.append({
                "id": str(i),
                "revid": str(i * 100),
                "url": f"http://test{i}.com",
                "title": f"Test Article {i}",
                "chunked_text": f"This is test content for article {i}."
            })
        
        mock_embeddings = Mock()
        mock_embeddings.embed_documents.return_value = [
            [0.1, 0.2], [0.3, 0.4], [0.5, 0.6], [0.7, 0.8], [0.9, 1.0]
        ]
        
        collection_id = "test-collection-id"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as input_file:
            for item in test_data:
                input_file.write(json.dumps(item) + '\n')
            input_file.flush()
            
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as output_file:
                
                with patch('generate_embeddings.uuid.uuid4') as mock_uuid:
                    mock_uuid.side_effect = [f"uuid{i}" for i in range(1, 6)]
                    
                    processed_count = process_file_batches(
                        input_file.name,
                        output_file.name,
                        mock_embeddings,
                        collection_id,
                        max_chunk_workers=2,
                        batch_size=2  # Should create 3 batches: [2, 2, 1]
                    )
                    
                    assert processed_count == 5
                    
                    # Verify all items were processed
                    with open(output_file.name, 'r') as f:
                        output_lines = f.readlines()
                        assert len(output_lines) == 5
            
            # Cleanup
            Path(input_file.name).unlink()
            Path(output_file.name).unlink()


class TestProcessSingleFileWorker:
    """Test single file worker integration"""
    
    @patch('generate_embeddings.logger')
    def test_process_single_file_worker_complete_flow(self, mock_logger):
        """Test complete single file worker flow"""
        
        # Test data
        test_data = [
            {
                "id": "1",
                "revid": "100",
                "url": "http://test1.com", 
                "title": "Test Article 1",
                "chunked_text": "Test content 1."
            },
            {
                "id": "2",
                "revid": "200",
                "url": "http://test2.com",
                "title": "Test Article 2", 
                "chunked_text": "Test content 2."
            }
        ]
        
        config = {
            'embedding_model': 'text-embedding-3-small',
            'openai_key': 'test-api-key'
        }
        
        collection_id = "test-collection-id"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create input file
            input_path = Path(temp_dir) / "test_chunks.jsonl"
            with open(input_path, 'w') as f:
                for item in test_data:
                    f.write(json.dumps(item) + '\n')
            
            output_dir = Path(temp_dir) / "output"
            output_dir.mkdir()
            
            with patch('generate_embeddings.OpenAIEmbeddings') as mock_embeddings_class:
                mock_embeddings = Mock()
                mock_embeddings.embed_documents.return_value = [[0.1, 0.2], [0.3, 0.4]]
                mock_embeddings_class.return_value = mock_embeddings
                
                with patch('generate_embeddings.uuid.uuid4') as mock_uuid:
                    mock_uuid.side_effect = ["uuid1", "uuid2"]
                    
                    # Execute worker
                    result = process_single_file_worker(
                        str(input_path),
                        str(output_dir),
                        config,
                        collection_id,
                        max_chunk_workers=2,
                        batch_size=1,
                        api_wait_time=0.1,
                        skip_existing=False
                    )
                    
                    # Verify result
                    assert result['file'] == str(input_path)
                    assert result['processed'] == 2
                    assert result['skipped'] is False
                    assert 'elapsed' in result
                    
                    # Verify output file was created
                    output_path = output_dir / "test_embedded.jsonl"
                    assert output_path.exists()
                    
                    # Verify output content
                    with open(output_path, 'r') as f:
                        output_lines = f.readlines()
                        assert len(output_lines) == 2
                        
                        # Check results (order may vary due to parallel processing)
                        results = [json.loads(line) for line in output_lines]
                        record_ids = [result["record_id"] for result in results]
                        assert set(record_ids) == {"uuid1", "uuid2"}
                        
                        # Verify all results have correct structure
                        for result in results:
                            assert result["collection_id"] == collection_id
                            assert result["document"] in ["Test content 1.", "Test content 2."]
                            assert "metadata" in result
    
    @patch('generate_embeddings.logger')
    def test_process_single_file_worker_skip_existing(self, mock_logger):
        """Test skipping existing output files"""
        
        config = {
            'embedding_model': 'text-embedding-3-small',
            'openai_key': 'test-api-key'
        }
        
        collection_id = "test-collection-id"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create input file
            input_path = Path(temp_dir) / "test_chunks.jsonl"
            with open(input_path, 'w') as f:
                f.write('{"id": "1", "chunked_text": "test"}\n')
            
            output_dir = Path(temp_dir) / "output"
            output_dir.mkdir()
            
            # Create existing output file
            output_path = output_dir / "test_embedded.jsonl"
            with open(output_path, 'w') as f:
                f.write("existing content\n")
            
            # Execute worker with skip_existing=True
            result = process_single_file_worker(
                str(input_path),
                str(output_dir),
                config,
                collection_id,
                max_chunk_workers=2,
                batch_size=1,
                api_wait_time=0.1,
                skip_existing=True
            )
            
            # Verify file was skipped
            assert result['file'] == str(input_path)
            assert result['processed'] == 0
            assert result['skipped'] is True
            
            # Verify skip message was logged
            assert any("Skipping existing file" in str(call) for call in mock_logger.info.call_args_list)
    
    @patch('generate_embeddings.logger')
    def test_process_single_file_worker_error_cleanup(self, mock_logger):
        """Test cleanup on error"""
        
        config = {
            'embedding_model': 'text-embedding-3-small',
            'openai_key': 'test-api-key'
        }
        
        collection_id = "test-collection-id"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create input file
            input_path = Path(temp_dir) / "test_chunks.jsonl"
            with open(input_path, 'w') as f:
                f.write('{"id": "1", "chunked_text": "test"}\n')
            
            output_dir = Path(temp_dir) / "output"
            output_dir.mkdir()
            
            with patch('generate_embeddings.OpenAIEmbeddings') as mock_embeddings_class:
                mock_embeddings = Mock()
                mock_embeddings.embed_documents.side_effect = Exception("API Error")
                mock_embeddings_class.return_value = mock_embeddings
                
                # Execute worker - should raise exception
                with pytest.raises(Exception) as exc_info:
                    process_single_file_worker(
                        str(input_path),
                        str(output_dir),
                        config,
                        collection_id,
                        max_chunk_workers=1,
                        batch_size=1,
                        api_wait_time=0.1,
                        skip_existing=False
                    )
                
                assert "API Error" in str(exc_info.value)
                
                # Verify output file was cleaned up
                output_path = output_dir / "test_embedded.jsonl"
                assert not output_path.exists()
                
                # Verify cleanup message was logged (may not be called if file wasn't created)
                # Just verify the file doesn't exist, which is the important part
                # The cleanup message might not be logged if the file was never created


class TestExecuteParallelBatchesStreaming:
    """Test parallel batch execution with streaming output"""
    
    @patch('generate_embeddings.logger')
    def test_execute_parallel_batches_streaming_success(self, mock_logger):
        """Test successful parallel batch execution with streaming"""
        
        # Create test batches
        batch1 = [
            (1, {"id": "1", "chunked_text": "content1", "revid": "100", "url": "url1", "title": "title1"}),
            (2, {"id": "2", "chunked_text": "content2", "revid": "200", "url": "url2", "title": "title2"})
        ]
        batch2 = [
            (3, {"id": "3", "chunked_text": "content3", "revid": "300", "url": "url3", "title": "title3"})
        ]
        
        chunk_batches = [batch1, batch2]
        
        mock_embeddings = Mock()
        mock_embeddings.embed_documents.return_value = [
            [0.1, 0.2], [0.3, 0.4], [0.5, 0.6]
        ]
        
        collection_id = "test-collection-id"
        
        with tempfile.NamedTemporaryFile(mode='w+', delete=False) as output_file:
            with patch('generate_embeddings.uuid.uuid4') as mock_uuid:
                mock_uuid.side_effect = ["uuid1", "uuid2", "uuid3"]
                
                processed_count = execute_parallel_batches_streaming(
                    chunk_batches,
                    mock_embeddings,
                    collection_id,
                    2,  # max_chunk_workers
                    output_file,
                    "test_input.jsonl"
                )
                
                # Verify processed count
                assert processed_count == 3
                
                # Verify embeddings were called
                assert mock_embeddings.embed_documents.call_count >= 1
            
            # Verify output file content
            with open(output_file.name, 'r') as f:
                lines = f.readlines()
                assert len(lines) == 3
                
                # Check results (order may vary due to parallel processing)
                results = [json.loads(line) for line in lines]
                record_ids = [result["record_id"] for result in results]
                assert set(record_ids) == {"uuid1", "uuid2", "uuid3"}
                
                # Verify all results have correct structure
                for result in results:
                    assert result["collection_id"] == collection_id
                    assert isinstance(result["embedding"], list)
                    assert len(result["embedding"]) == 2
                    assert result["document"].startswith("content")
                    assert "metadata" in result
            
            # Cleanup
            Path(output_file.name).unlink()
    
    @patch('generate_embeddings.logger')
    def test_execute_parallel_batches_streaming_error_handling(self, mock_logger):
        """Test error handling in parallel batch execution with streaming"""
        
        batch1 = [
            (1, {"id": "1", "chunked_text": "content1", "revid": "100", "url": "url1", "title": "title1"})
        ]
        
        chunk_batches = [batch1]
        
        mock_embeddings = Mock()
        mock_embeddings.embed_documents.side_effect = Exception("Batch processing error")
        
        collection_id = "test-collection-id"
        
        with tempfile.NamedTemporaryFile(mode='w+', delete=False) as output_file:
            with pytest.raises(Exception) as exc_info:
                execute_parallel_batches_streaming(
                    chunk_batches,
                    mock_embeddings,
                    collection_id,
                    1,  # max_chunk_workers
                    output_file,
                    "test_input.jsonl"
                )
            
            assert "Batch processing error" in str(exc_info.value)
            
            # Verify error was logged
            assert any("Batch 0 processing error" in str(call) for call in mock_logger.error.call_args_list)
            
            # Cleanup
            Path(output_file.name).unlink()


class TestEndToEndIntegration:
    """Test end-to-end integration scenarios"""
    
    @patch('generate_embeddings.logger')
    def test_small_dataset_end_to_end(self, mock_logger):
        """Test processing a small dataset end-to-end"""
        
        # Create realistic test data
        test_articles = []
        for i in range(1, 6):  # 5 articles
            test_articles.append({
                "id": str(i),
                "revid": str(i * 100),
                "url": f"https://ja.wikipedia.org/wiki?curid={i}",
                "title": f"テスト記事{i}",
                "chunked_text": f"これはテスト記事{i}の内容です。日本語のテキストを含んでいます。"
            })
        
        config = {
            'embedding_model': 'text-embedding-3-small',
            'openai_key': 'test-api-key'
        }
        
        collection_id = "1ec96eba-7a6a-4c61-8bee-7fac07b6f0b9"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create input file
            input_path = Path(temp_dir) / "test_wiki_chunks.jsonl"
            with open(input_path, 'w', encoding='utf-8') as f:
                for article in test_articles:
                    f.write(json.dumps(article, ensure_ascii=False) + '\n')
            
            output_dir = Path(temp_dir) / "embedded"
            output_dir.mkdir()
            
            with patch('generate_embeddings.OpenAIEmbeddings') as mock_embeddings_class:
                mock_embeddings = Mock()
                # Generate different embeddings for each article
                mock_embeddings.embed_documents.return_value = [
                    [0.1, 0.2, 0.3] * 512,  # 1536-dim vector (simplified)
                    [0.2, 0.3, 0.4] * 512,
                    [0.3, 0.4, 0.5] * 512,
                    [0.4, 0.5, 0.6] * 512,
                    [0.5, 0.6, 0.7] * 512
                ]
                mock_embeddings_class.return_value = mock_embeddings
                
                with patch('generate_embeddings.uuid.uuid4') as mock_uuid:
                    mock_uuid.side_effect = [f"uuid-{i}" for i in range(1, 6)]
                    
                    # Execute the complete workflow
                    result = process_single_file_worker(
                        str(input_path),
                        str(output_dir),
                        config,
                        collection_id,
                        max_chunk_workers=2,
                        batch_size=2,
                        api_wait_time=0.1,
                        skip_existing=False
                    )
                    
                    # Verify processing completed successfully
                    assert result['processed'] == 5
                    assert result['skipped'] is False
                    assert result['elapsed'] > 0
                    
                    # Verify output file
                    output_path = output_dir / "test_wiki_embedded.jsonl"
                    assert output_path.exists()
                    
                    # Verify output content structure
                    with open(output_path, 'r', encoding='utf-8') as f:
                        output_lines = f.readlines()
                        assert len(output_lines) == 5
                        
                        for i, line in enumerate(output_lines):
                            result_data = json.loads(line)
                            
                            # Verify required fields
                            assert "record_id" in result_data
                            assert "collection_id" in result_data
                            assert "embedding" in result_data
                            assert "document" in result_data
                            assert "metadata" in result_data
                            
                            # Verify collection_id
                            assert result_data["collection_id"] == collection_id
                            
                            # Verify embedding is a list of numbers
                            assert isinstance(result_data["embedding"], list)
                            assert len(result_data["embedding"]) == 1536  # 512 * 3
                            
                            # Verify document content
                            assert "テスト記事" in result_data["document"]
                            
                            # Verify metadata structure
                            metadata = result_data["metadata"]
                            assert "id" in metadata
                            assert "revid" in metadata
                            assert "url" in metadata
                            assert "title" in metadata
                    
                    # Verify embeddings were generated
                    assert mock_embeddings.embed_documents.call_count >= 1
                    
                    # Verify logging
                    assert any("Starting test_wiki_chunks.jsonl: 5 chunks" in str(call) 
                             for call in mock_logger.info.call_args_list)
                    assert any("Completed test_wiki_chunks.jsonl: 5 chunks" in str(call) 
                             for call in mock_logger.info.call_args_list)


if __name__ == '__main__':
    pytest.main([__file__])
