#!/usr/bin/env python3
"""
Configuration management unit tests for generate_embeddings.py
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock
import pytest

# Import functions to test
import sys
sys.path.append('/app')
from generate_embeddings import (
    load_config,
    get_collection_id,
    get_target_files,
    EmbeddingGenerationError
)


class TestLoadConfig:
    """Test configuration loading"""
    
    @patch('generate_embeddings.logger', None)
    def test_load_config_from_env_db_file(self):
        """Test loading config from .env.db file"""
        # Create temporary .env.db file
        env_content = """
OPENAI_API_KEY=test-api-key-from-file
EMBEDDING_MODEL=text-embedding-3-large
COLLECTION_ID=test-collection-from-file
BATCH_SIZE=100
MAX_FILE_WORKERS=3
MAX_CHUNK_WORKERS=10
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env.db', delete=False) as env_file:
            env_file.write(env_content.strip())
            env_file.flush()
            
            with patch('generate_embeddings.Path') as mock_path:
                # Mock Path('.env.db').exists() to return True
                mock_path_instance = Mock()
                mock_path_instance.exists.return_value = True
                mock_path.return_value = mock_path_instance
                
                with patch('generate_embeddings.load_dotenv') as mock_load_dotenv:
                    with patch.dict(os.environ, {
                        'OPENAI_API_KEY': 'test-api-key-from-file',
                        'EMBEDDING_MODEL': 'text-embedding-3-large',
                        'COLLECTION_ID': 'test-collection-from-file',
                        'BATCH_SIZE': '100',
                        'MAX_FILE_WORKERS': '3',
                        'MAX_CHUNK_WORKERS': '10'
                    }):
                        config = load_config()
                        
                        assert config['openai_key'] == 'test-api-key-from-file'
                        assert config['embedding_model'] == 'text-embedding-3-large'
                        assert config['collection_id'] == 'test-collection-from-file'
                        assert config['batch_size'] == 100
                        assert config['max_file_workers'] == 3
                        assert config['max_chunk_workers'] == 10
                        
                        # Verify load_dotenv was called
                        mock_load_dotenv.assert_called_once()
            
            # Cleanup
            Path(env_file.name).unlink()
    
    @patch('generate_embeddings.logger', None)
    def test_load_config_from_environment_only(self):
        """Test loading config from environment variables only"""
        with patch('generate_embeddings.Path') as mock_path:
            # Mock Path('.env.db').exists() to return False
            mock_path_instance = Mock()
            mock_path_instance.exists.return_value = False
            mock_path.return_value = mock_path_instance
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-api-key-from-env',
                'EMBEDDING_MODEL': 'text-embedding-3-small',
                'COLLECTION_ID': 'test-collection-from-env',
                'BATCH_SIZE': '75',
                'MAX_FILE_WORKERS': '4',
                'MAX_CHUNK_WORKERS': '12'
            }):
                config = load_config()
                
                assert config['openai_key'] == 'test-api-key-from-env'
                assert config['embedding_model'] == 'text-embedding-3-small'
                assert config['collection_id'] == 'test-collection-from-env'
                assert config['batch_size'] == 75
                assert config['max_file_workers'] == 4
                assert config['max_chunk_workers'] == 12
    
    @patch('generate_embeddings.logger', None)
    def test_load_config_with_defaults(self):
        """Test loading config with default values"""
        with patch('generate_embeddings.Path') as mock_path:
            mock_path_instance = Mock()
            mock_path_instance.exists.return_value = False
            mock_path.return_value = mock_path_instance
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-api-key'
                # Other values should use defaults
            }, clear=True):
                config = load_config()
                
                assert config['openai_key'] == 'test-api-key'
                assert config['embedding_model'] == 'text-embedding-3-small'  # default
                assert config['collection_id'] is None  # default
                assert config['batch_size'] == 50  # default
                assert config['max_file_workers'] == 2  # default
                assert config['max_chunk_workers'] == 8  # default
    
    @patch('generate_embeddings.logger', None)
    def test_load_config_missing_openai_key(self):
        """Test error when OpenAI API key is missing"""
        with patch('generate_embeddings.Path') as mock_path:
            mock_path_instance = Mock()
            mock_path_instance.exists.return_value = False
            mock_path.return_value = mock_path_instance
            
            with patch.dict(os.environ, {}, clear=True):
                with pytest.raises(EmbeddingGenerationError) as exc_info:
                    load_config()
                
                assert "Missing required configuration: OPENAI_API_KEY" in str(exc_info.value)
    
    @patch('generate_embeddings.logger', None)
    def test_load_config_invalid_integer_values(self):
        """Test handling of invalid integer values"""
        with patch('generate_embeddings.Path') as mock_path:
            mock_path_instance = Mock()
            mock_path_instance.exists.return_value = False
            mock_path.return_value = mock_path_instance
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-api-key',
                'BATCH_SIZE': 'invalid_number',
                'MAX_FILE_WORKERS': 'not_a_number',
                'MAX_CHUNK_WORKERS': 'also_not_a_number'
            }):
                with pytest.raises(ValueError):
                    load_config()


class TestGetCollectionId:
    """Test collection ID retrieval"""
    
    def test_get_collection_id_from_cli_argument(self):
        """Test getting collection ID from CLI argument (highest priority)"""
        cli_collection_id = "cli-collection-id"
        
        with patch.dict(os.environ, {
            'COLLECTION_ID': 'env-collection-id'
        }):
            result = get_collection_id(cli_collection_id)
            assert result == "cli-collection-id"
    
    def test_get_collection_id_from_environment(self):
        """Test getting collection ID from environment variable"""
        with patch.dict(os.environ, {
            'COLLECTION_ID': 'env-collection-id'
        }):
            result = get_collection_id(None)
            assert result == "env-collection-id"
    
    def test_get_collection_id_missing_both(self):
        """Test error when collection ID is not provided"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(EmbeddingGenerationError) as exc_info:
                get_collection_id(None)
            
            assert "collection_id must be specified" in str(exc_info.value)
    
    def test_get_collection_id_empty_cli_argument(self):
        """Test handling of empty CLI argument"""
        with patch.dict(os.environ, {
            'COLLECTION_ID': 'env-collection-id'
        }):
            result = get_collection_id("")
            # Empty string is falsy in Python, so it falls back to environment variable
            assert result == "env-collection-id"
    
    def test_get_collection_id_empty_environment(self):
        """Test handling of empty environment variable"""
        with patch.dict(os.environ, {
            'COLLECTION_ID': ''
        }):
            with pytest.raises(EmbeddingGenerationError):
                get_collection_id(None)


class TestGetTargetFiles:
    """Test target file retrieval"""
    
    def test_get_target_files_specific_file(self):
        """Test getting specific file"""
        data_dir = "/app/data/chunked"
        target_file = "AA_wiki_00_chunks.jsonl"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create actual file for testing
            test_file = Path(temp_dir) / target_file
            test_file.write_text('{"test": "data"}')
            
            result = get_target_files(temp_dir, target_file)
            expected = [str(test_file)]
            
            assert result == expected
    
    def test_get_target_files_specific_file_not_found(self):
        """Test error when specific file doesn't exist"""
        with tempfile.TemporaryDirectory() as temp_dir:
            target_file = "non_existent_file.jsonl"
            
            with pytest.raises(FileNotFoundError) as exc_info:
                get_target_files(temp_dir, target_file)
            
            assert "Specified file not found" in str(exc_info.value)
    
    def test_get_target_files_all_files(self):
        """Test getting all JSONL files"""
        data_dir = "/app/data/chunked"
        
        mock_files = [
            "/app/data/chunked/AA_wiki_00_chunks.jsonl",
            "/app/data/chunked/AA_wiki_01_chunks.jsonl",
            "/app/data/chunked/AA_wiki_02_chunks.jsonl"
        ]
        
        with patch('generate_embeddings.glob.glob') as mock_glob:
            mock_glob.return_value = mock_files
            
            result = get_target_files(data_dir, None)
            
            assert result == mock_files
            mock_glob.assert_called_once_with("/app/data/chunked/*.jsonl")
    
    def test_get_target_files_no_files_found(self):
        """Test error when no JSONL files found"""
        data_dir = "/app/data/empty"
        
        with patch('generate_embeddings.glob.glob') as mock_glob:
            mock_glob.return_value = []
            
            with pytest.raises(FileNotFoundError) as exc_info:
                get_target_files(data_dir, None)
            
            assert "No JSONL files found" in str(exc_info.value)
    
    def test_get_target_files_sorted_order(self):
        """Test that files are returned in sorted order"""
        data_dir = "/app/data/chunked"
        
        # Unsorted mock files
        mock_files_unsorted = [
            "/app/data/chunked/AA_wiki_02_chunks.jsonl",
            "/app/data/chunked/AA_wiki_00_chunks.jsonl",
            "/app/data/chunked/AA_wiki_01_chunks.jsonl"
        ]
        
        expected_sorted = [
            "/app/data/chunked/AA_wiki_00_chunks.jsonl",
            "/app/data/chunked/AA_wiki_01_chunks.jsonl",
            "/app/data/chunked/AA_wiki_02_chunks.jsonl"
        ]
        
        with patch('generate_embeddings.glob.glob') as mock_glob:
            mock_glob.return_value = mock_files_unsorted
            
            result = get_target_files(data_dir, None)
            
            assert result == expected_sorted


class TestConfigIntegration:
    """Test configuration integration scenarios"""
    
    @patch('generate_embeddings.logger', None)
    def test_full_config_workflow(self):
        """Test complete configuration workflow"""
        # Test the complete flow: load_config -> get_collection_id -> get_target_files
        
        with patch('generate_embeddings.Path') as mock_path:
            mock_path_instance = Mock()
            mock_path_instance.exists.return_value = False
            mock_path.return_value = mock_path_instance
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-api-key',
                'EMBEDDING_MODEL': 'text-embedding-3-small',
                'COLLECTION_ID': 'test-collection-id',
                'BATCH_SIZE': '50',
                'MAX_FILE_WORKERS': '2',
                'MAX_CHUNK_WORKERS': '8'
            }):
                # 1. Load config
                config = load_config()
                assert config['openai_key'] == 'test-api-key'
                
                # 2. Get collection ID
                collection_id = get_collection_id(None)
                assert collection_id == 'test-collection-id'
                
                # 3. Get target files
                with patch('generate_embeddings.glob.glob') as mock_glob:
                    mock_glob.return_value = ["/app/data/chunked/test.jsonl"]
                    
                    target_files = get_target_files("/app/data/chunked", None)
                    assert target_files == ["/app/data/chunked/test.jsonl"]
    
    @patch('generate_embeddings.logger', None)
    def test_config_override_priority(self):
        """Test configuration override priority"""
        # CLI args should override environment variables
        
        with patch('generate_embeddings.Path') as mock_path:
            mock_path_instance = Mock()
            mock_path_instance.exists.return_value = False
            mock_path.return_value = mock_path_instance
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-api-key',
                'COLLECTION_ID': 'env-collection-id'
            }):
                # Environment has one value, CLI provides another
                cli_collection_id = "cli-collection-id"
                
                result = get_collection_id(cli_collection_id)
                
                # CLI should win
                assert result == "cli-collection-id"


if __name__ == '__main__':
    pytest.main([__file__])
