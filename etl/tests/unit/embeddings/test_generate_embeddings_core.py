#!/usr/bin/env python3
"""
Core functions unit tests for generate_embeddings.py
"""

import json
import tempfile
import uuid
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
import pytest

# Import functions to test
import sys
sys.path.append('/app')
from generate_embeddings import (
    generate_output_filename,
    count_lines,
    read_and_batch_chunks,
    process_chunk_batch,
    prepare_file_processing,
    cleanup_failed_output
)


class TestGenerateOutputFilename:
    """Test output filename generation"""
    
    def test_chunks_to_embedded_replacement(self):
        """Test replacing _chunks with _embedded"""
        input_path = "/app/data/chunked/AA_wiki_00_chunks.jsonl"
        output_dir = "/app/data/embedded"
        
        result = generate_output_filename(input_path, output_dir)
        expected = "/app/data/embedded/AA_wiki_00_embedded.jsonl"
        
        assert result == expected
    
    def test_no_chunks_suffix(self):
        """Test filename without _chunks suffix"""
        input_path = "/app/data/chunked/test_file.jsonl"
        output_dir = "/app/data/embedded"
        
        result = generate_output_filename(input_path, output_dir)
        expected = "/app/data/embedded/test_file_embedded.jsonl"
        
        assert result == expected
    
    def test_different_output_dir(self):
        """Test with different output directory"""
        input_path = "/app/data/chunked/AA_wiki_01_chunks.jsonl"
        output_dir = "/tmp/output"
        
        result = generate_output_filename(input_path, output_dir)
        expected = "/tmp/output/AA_wiki_01_embedded.jsonl"
        
        assert result == expected


class TestCountLines:
    """Test line counting function"""
    
    def test_count_lines_normal_file(self):
        """Test counting lines in a normal file"""
        test_content = "line1\nline2\nline3\n"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write(test_content)
            f.flush()
            
            result = count_lines(f.name)
            assert result == 3
            
            # Cleanup
            Path(f.name).unlink()
    
    def test_count_lines_empty_file(self):
        """Test counting lines in an empty file"""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.flush()
            
            result = count_lines(f.name)
            assert result == 0
            
            # Cleanup
            Path(f.name).unlink()
    
    def test_count_lines_single_line_no_newline(self):
        """Test counting lines in file with single line and no trailing newline"""
        test_content = "single line without newline"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write(test_content)
            f.flush()
            
            result = count_lines(f.name)
            assert result == 1
            
            # Cleanup
            Path(f.name).unlink()


class TestReadAndBatchChunks:
    """Test chunk reading and batching"""
    
    def test_read_and_batch_normal_case(self):
        """Test normal batching with valid JSON"""
        test_data = [
            {"id": "1", "title": "Test1", "chunked_text": "Content1"},
            {"id": "2", "title": "Test2", "chunked_text": "Content2"},
            {"id": "3", "title": "Test3", "chunked_text": "Content3"},
            {"id": "4", "title": "Test4", "chunked_text": "Content4"},
            {"id": "5", "title": "Test5", "chunked_text": "Content5"}
        ]
        
        test_content = "\n".join(json.dumps(item) for item in test_data)
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write(test_content)
            f.flush()
            
            result = read_and_batch_chunks(f.name, batch_size=2)
            
            # Should have 3 batches: [2, 2, 1]
            assert len(result) == 3
            assert len(result[0]) == 2
            assert len(result[1]) == 2
            assert len(result[2]) == 1
            
            # Check first batch content
            line_num, chunk_data = result[0][0]
            assert line_num == 1
            assert chunk_data["id"] == "1"
            assert chunk_data["title"] == "Test1"
            
            # Cleanup
            Path(f.name).unlink()
    
    def test_read_and_batch_exact_batch_size(self):
        """Test batching when total items is exact multiple of batch size"""
        test_data = [
            {"id": str(i), "title": f"Test{i}", "chunked_text": f"Content{i}"}
            for i in range(1, 5)  # 4 items
        ]
        
        test_content = "\n".join(json.dumps(item) for item in test_data)
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write(test_content)
            f.flush()
            
            result = read_and_batch_chunks(f.name, batch_size=2)
            
            # Should have 2 batches of 2 items each
            assert len(result) == 2
            assert len(result[0]) == 2
            assert len(result[1]) == 2
            
            # Cleanup
            Path(f.name).unlink()
    
    @patch('generate_embeddings.logger')
    def test_read_and_batch_invalid_json(self, mock_logger):
        """Test handling of invalid JSON"""
        test_content = '{"valid": "json"}\n{invalid json}\n{"another": "valid"}'
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write(test_content)
            f.flush()
            
            with pytest.raises(json.JSONDecodeError):
                read_and_batch_chunks(f.name, batch_size=2)
            
            # Cleanup
            Path(f.name).unlink()


class TestProcessChunkBatch:
    """Test chunk batch processing"""
    
    @patch('generate_embeddings.logger')
    @patch('generate_embeddings.time.sleep')  # Mock sleep to speed up tests
    def test_process_chunk_batch_normal_case(self, mock_sleep, mock_logger):
        """Test processing a batch of chunks"""
        # Mock embeddings
        mock_embeddings = Mock()
        mock_embeddings.embed_documents.return_value = [
            [0.1, 0.2, 0.3, 0.4, 0.5],  # First chunk embedding
            [0.6, 0.7, 0.8, 0.9, 1.0]   # Second chunk embedding
        ]
        
        # Test batch
        test_batch = [
            (1, {
                "id": "1",
                "revid": "100",
                "url": "http://test1.com",
                "title": "Test1",
                "chunked_text": "Test content 1"
            }),
            (2, {
                "id": "2",
                "revid": "200",
                "url": "http://test2.com",
                "title": "Test2",
                "chunked_text": "Test content 2"
            })
        ]
        
        collection_id = "test-collection-id"
        batch_idx = 0
        
        with patch('generate_embeddings.uuid.uuid4') as mock_uuid:
            mock_uuid.side_effect = ["uuid1", "uuid2"]
            
            results = process_chunk_batch(test_batch, mock_embeddings, collection_id, batch_idx)
            
            assert len(results) == 2
            
            # Check first result
            first_result = results[0]
            assert first_result["record_id"] == "uuid1"
            assert first_result["collection_id"] == collection_id
            assert first_result["embedding"] == [0.1, 0.2, 0.3, 0.4, 0.5]
            assert first_result["document"] == "Test content 1"
            assert first_result["metadata"]["id"] == "1"
            assert first_result["metadata"]["title"] == "Test1"
            
            # Check second result
            second_result = results[1]
            assert second_result["record_id"] == "uuid2"
            assert second_result["collection_id"] == collection_id
            assert second_result["embedding"] == [0.6, 0.7, 0.8, 0.9, 1.0]
            assert second_result["document"] == "Test content 2"
            assert second_result["metadata"]["id"] == "2"
            assert second_result["metadata"]["title"] == "Test2"
            
            # Verify embeddings was called correctly (batch processing)
            mock_embeddings.embed_documents.assert_called_once_with(
                ["Test content 1", "Test content 2"]
            )
            
            # Verify sleep was called
            mock_sleep.assert_called_once()
    
    @patch('generate_embeddings.logger')
    @patch('generate_embeddings.time.sleep')  # Mock sleep to speed up tests
    def test_process_chunk_batch_embedding_error(self, mock_sleep, mock_logger):
        """Test handling of embedding API error"""
        # Mock embeddings that raises an error
        mock_embeddings = Mock()
        mock_embeddings.embed_documents.side_effect = Exception("API Error")
        
        test_batch = [
            (1, {
                "id": "1",
                "revid": "100",
                "url": "http://test1.com",
                "title": "Test1",
                "chunked_text": "Test content 1"
            })
        ]
        
        collection_id = "test-collection-id"
        batch_idx = 0
        
        with pytest.raises(Exception) as exc_info:
            process_chunk_batch(test_batch, mock_embeddings, collection_id, batch_idx)
        
        assert "API Error" in str(exc_info.value)


class TestPrepareFileProcessing:
    """Test file processing preparation"""
    
    @patch('generate_embeddings.logger')
    def test_prepare_file_processing_normal_case(self, mock_logger):
        """Test normal file processing preparation"""
        input_path = "/app/data/chunked/test_chunks.jsonl"
        output_dir = "/app/data/embedded"
        config = {
            'embedding_model': 'text-embedding-3-small',
            'openai_key': 'test-api-key'
        }
        skip_existing = False
        
        with patch('generate_embeddings.OpenAIEmbeddings') as mock_embeddings_class:
            mock_embeddings_instance = Mock()
            mock_embeddings_class.return_value = mock_embeddings_instance
            
            output_path, embeddings = prepare_file_processing(input_path, output_dir, config, skip_existing)
            
            assert output_path == "/app/data/embedded/test_embedded.jsonl"
            assert embeddings == mock_embeddings_instance
            
            # Verify OpenAIEmbeddings was initialized correctly
            mock_embeddings_class.assert_called_once_with(
                model='text-embedding-3-small',
                api_key='test-api-key'
            )
    
    @patch('generate_embeddings.logger')
    def test_prepare_file_processing_skip_existing(self, mock_logger):
        """Test skipping existing files"""
        input_path = "/app/data/chunked/test_chunks.jsonl"
        output_dir = "/app/data/embedded"
        config = {
            'embedding_model': 'text-embedding-3-small',
            'openai_key': 'test-api-key'
        }
        skip_existing = True
        
        # Create a temporary output file to simulate existing file
        with tempfile.NamedTemporaryFile(delete=False) as existing_file:
            existing_file.write(b"existing content")
            existing_file.flush()
            
            with patch('generate_embeddings.generate_output_filename') as mock_filename:
                mock_filename.return_value = existing_file.name
                
                output_path, embeddings = prepare_file_processing(input_path, output_dir, config, skip_existing)
                
                assert output_path is None
                assert embeddings is None
                
                # Verify skip message was logged
                mock_logger.info.assert_called_once()
                assert "Skipping existing file" in mock_logger.info.call_args[0][0]
            
            # Cleanup
            Path(existing_file.name).unlink()


class TestCleanupFailedOutput:
    """Test cleanup function"""
    
    @patch('generate_embeddings.logger')
    def test_cleanup_failed_output_file_exists(self, mock_logger):
        """Test cleanup when output file exists"""
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(b"failed output content")
            temp_file.flush()
            
            cleanup_failed_output(temp_file.name)
            
            # File should be deleted
            assert not Path(temp_file.name).exists()
            
            # Cleanup message should be logged
            mock_logger.info.assert_called_once()
            assert "Cleaned up failed output" in mock_logger.info.call_args[0][0]
    
    @patch('generate_embeddings.logger')
    def test_cleanup_failed_output_file_not_exists(self, mock_logger):
        """Test cleanup when output file doesn't exist"""
        non_existent_path = "/tmp/non_existent_file.jsonl"
        
        # Should not raise an error
        cleanup_failed_output(non_existent_path)
        
        # No log message should be called since file doesn't exist
        mock_logger.info.assert_not_called()


if __name__ == '__main__':
    pytest.main([__file__])
