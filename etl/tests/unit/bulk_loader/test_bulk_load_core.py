"""
Tests for bulk loader core functionality
"""

import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, call

from bulk_load_embeddings import (
    get_target_files, 
    count_lines, 
    bulk_load_file_staging,
    process_files
)


class TestGetTargetFiles:
    """Target file selection tests"""
    
    def test_get_target_files_specific_file(self, tmp_path):
        """Test getting specific file"""
        # Create test file
        test_file = tmp_path / "test.jsonl"
        test_file.write_text("test content")
        
        result = get_target_files(str(tmp_path), "test.jsonl")
        
        assert len(result) == 1
        assert result[0] == str(test_file)
    
    def test_get_target_files_specific_file_not_found(self, tmp_path):
        """Test error when specific file not found"""
        with pytest.raises(FileNotFoundError) as exc_info:
            get_target_files(str(tmp_path), "nonexistent.jsonl")
        
        assert "Specified file not found" in str(exc_info.value)
    
    def test_get_target_files_all_jsonl(self, tmp_path):
        """Test getting all JSONL files"""
        # Create test files
        (tmp_path / "file1.jsonl").write_text("content1")
        (tmp_path / "file2.jsonl").write_text("content2")
        (tmp_path / "file3.txt").write_text("content3")  # Not JSONL
        
        result = get_target_files(str(tmp_path))
        
        assert len(result) == 2
        assert str(tmp_path / "file1.jsonl") in result
        assert str(tmp_path / "file2.jsonl") in result
        assert str(tmp_path / "file3.txt") not in result
    
    def test_get_target_files_no_jsonl_files(self, tmp_path):
        """Test error when no JSONL files found"""
        # Create non-JSONL file
        (tmp_path / "file.txt").write_text("content")
        
        with pytest.raises(FileNotFoundError) as exc_info:
            get_target_files(str(tmp_path))
        
        assert "No JSONL files found" in str(exc_info.value)


class TestCountLines:
    """Line counting tests"""
    
    def test_count_lines_empty_file(self, tmp_path):
        """Test counting lines in empty file"""
        test_file = tmp_path / "empty.jsonl"
        test_file.write_text("")
        
        result = count_lines(str(test_file))
        
        assert result == 0
    
    def test_count_lines_multiple_lines(self, tmp_path):
        """Test counting lines in file with content"""
        test_file = tmp_path / "test.jsonl"
        test_file.write_text("line1\nline2\nline3\n")
        
        result = count_lines(str(test_file))
        
        assert result == 3
    
    def test_count_lines_no_trailing_newline(self, tmp_path):
        """Test counting lines without trailing newline"""
        test_file = tmp_path / "test.jsonl"
        test_file.write_text("line1\nline2\nline3")
        
        result = count_lines(str(test_file))
        
        assert result == 3


class TestBulkLoadFileStaging:
    """Bulk load staging tests"""
    
    def test_bulk_load_file_staging_success(self, tmp_path):
        """Test successful bulk load"""
        # Create test JSONL file
        test_data = [
            {
                "record_id": "test-1",
                "collection_id": "collection-1",
                "embedding": [0.1, 0.2, 0.3],
                "document": "Test doc 1",
                "metadata": {"id": "1", "title": "Test 1"}
            },
            {
                "record_id": "test-2",
                "collection_id": "collection-2", 
                "embedding": [0.4, 0.5, 0.6],
                "document": "Test doc 2",
                "metadata": {"id": "2", "title": "Test 2"}
            }
        ]
        
        test_file = tmp_path / "test.jsonl"
        with open(test_file, 'w') as f:
            for record in test_data:
                f.write(json.dumps(record) + '\n')
        
        # Mock connection and cursor
        mock_connection = Mock()
        mock_cursor = Mock()
        mock_connection.cursor.return_value = mock_cursor
        mock_cursor.__enter__ = Mock(return_value=mock_cursor)
        mock_cursor.__exit__ = Mock(return_value=None)
        mock_cursor.fetchone.return_value = (2,)  # COUNT(*) result
        
        result = bulk_load_file_staging(mock_connection, str(test_file), "test_table")
        
        assert result == 2
        
        # Verify SQL commands were called
        expected_calls = [
            call("CREATE TEMP TABLE staging_raw (data jsonb)"),
            call(f"COPY staging_raw(data) FROM '{test_file.resolve()}'"),
            call("""
                INSERT INTO test_table (id, collection_id, embedding, document, cmetadata)
                SELECT
                    data->>'record_id',
                    (data->>'collection_id')::uuid,
                    (data->'embedding')::vector,
                    data->>'document',
                    data->'metadata'
                FROM staging_raw
            """),
            call("SELECT COUNT(*) FROM test_table"),
            call("DROP TABLE IF EXISTS staging_raw")
        ]
        
        mock_cursor.execute.assert_has_calls(expected_calls)


class TestProcessFiles:
    """Multiple file processing tests"""
    
    def test_process_files_success(self, tmp_path):
        """Test processing multiple files successfully"""
        # Create test files
        files = []
        for i in range(2):
            test_file = tmp_path / f"test{i}.jsonl"
            test_file.write_text('{"test": "data"}\n')
            files.append(str(test_file))
        
        # Mock connection
        mock_connection = Mock()
        
        with patch('bulk_load_embeddings.bulk_load_file_staging') as mock_bulk_load:
            mock_bulk_load.return_value = 1
            
            process_files(mock_connection, files, "test_table")
            
            assert mock_bulk_load.call_count == 2
    
    def test_process_files_error_stops_processing(self, tmp_path):
        """Test that error in one file stops processing"""
        # Create test files
        files = []
        for i in range(3):
            test_file = tmp_path / f"test{i}.jsonl"
            test_file.write_text('{"test": "data"}\n')
            files.append(str(test_file))
        
        # Mock connection
        mock_connection = Mock()
        
        with patch('bulk_load_embeddings.bulk_load_file_staging') as mock_bulk_load:
            # First call succeeds, second call fails
            mock_bulk_load.side_effect = [1, Exception("Test error"), 1]
            
            with pytest.raises(Exception) as exc_info:
                process_files(mock_connection, files, "test_table")
            
            assert "Test error" in str(exc_info.value)
            assert mock_bulk_load.call_count == 2  # Should stop after error
