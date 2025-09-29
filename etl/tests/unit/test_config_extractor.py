"""Tests for WikiExtractor configuration"""

import pytest
import os
from unittest.mock import patch
from pathlib import Path

from src.utils.config import Config


class TestExtractorConfig:
    """Test WikiExtractor configuration management"""
    
    def test_default_extractor_config(self):
        """Test default WikiExtractor configuration values"""
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            
            assert config.get('EXTRACTOR_PROCESSES') == 4
            assert config.get('EXTRACTOR_JSON') is True
            assert config.get('EXTRACTOR_BLOCK_SIZE') == '500M'
            assert config.get('EXTRACTOR_OUTPUT_DIR') == './data/json'
            assert config.get('EXTRACTOR_DECODE_UNICODE') is True

    def test_custom_extractor_config_from_env(self):
        """Test WikiExtractor configuration from environment variables"""
        env_vars = {
            'EXTRACTOR_PROCESSES': '8',
            'EXTRACTOR_JSON': 'false',
            'EXTRACTOR_BLOCK_SIZE': '1G',
            'EXTRACTOR_OUTPUT_DIR': './custom/json',
            'EXTRACTOR_DECODE_UNICODE': 'false'
        }
        
        with patch.dict(os.environ, env_vars, clear=True):
            config = Config()
            
            assert config.get('EXTRACTOR_PROCESSES') == 8
            assert config.get('EXTRACTOR_JSON') is False
            assert config.get('EXTRACTOR_BLOCK_SIZE') == '1G'
            assert config.get('EXTRACTOR_OUTPUT_DIR') == './custom/json'
            assert config.get('EXTRACTOR_DECODE_UNICODE') is False

    def test_extractor_json_boolean_conversion(self):
        """Test EXTRACTOR_JSON boolean conversion from string"""
        # Test various true values
        true_values = ['true', 'True', 'TRUE', '1', 'yes', 'Yes']
        for true_val in true_values:
            with patch.dict(os.environ, {'EXTRACTOR_JSON': true_val}, clear=True):
                config = Config()
                assert config.get('EXTRACTOR_JSON') is True, f"Failed for value: {true_val}"
        
        # Test various false values
        false_values = ['false', 'False', 'FALSE', '0', 'no', 'No', '']
        for false_val in false_values:
            with patch.dict(os.environ, {'EXTRACTOR_JSON': false_val}, clear=True):
                config = Config()
                assert config.get('EXTRACTOR_JSON') is False, f"Failed for value: {false_val}"

    def test_extractor_processes_integer_conversion(self):
        """Test EXTRACTOR_PROCESSES integer conversion"""
        with patch.dict(os.environ, {'EXTRACTOR_PROCESSES': '16'}, clear=True):
            config = Config()
            assert config.get('EXTRACTOR_PROCESSES') == 16
            assert isinstance(config.get('EXTRACTOR_PROCESSES'), int)

    def test_extractor_processes_invalid_integer(self):
        """Test EXTRACTOR_PROCESSES with invalid integer value"""
        with patch.dict(os.environ, {'EXTRACTOR_PROCESSES': 'invalid'}, clear=True):
            with pytest.raises(ValueError):
                Config()

    def test_get_json_data_dir(self):
        """Test get_json_data_dir method"""
        with patch.dict(os.environ, {'EXTRACTOR_OUTPUT_DIR': './test/json'}, clear=True):
            config = Config()
            json_dir = config.get_json_data_dir()
            
            assert str(json_dir) in ['./test/json', 'test/json']  # Both formats are acceptable
            assert json_dir.name == 'json'
            assert isinstance(json_dir, Path)

    def test_get_json_data_dir_default(self):
        """Test get_json_data_dir method with default value"""
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            json_dir = config.get_json_data_dir()
            
            assert str(json_dir) in ['./data/json', 'data/json']  # Both formats are acceptable

    @patch('src.utils.config.Path.mkdir')
    def test_validate_creates_json_directory(self, mock_mkdir):
        """Test that validate() creates JSON directory"""
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            config.validate()
            
            # Check that mkdir was called (should be called at least once)
            assert mock_mkdir.called
            assert mock_mkdir.call_count >= 1

    def test_config_integration_with_all_extractors_settings(self):
        """Test configuration with all WikiExtractor settings"""
        env_vars = {
            'EXTRACTOR_PROCESSES': '12',
            'EXTRACTOR_JSON': 'true',
            'EXTRACTOR_BLOCK_SIZE': '2G',
            'EXTRACTOR_OUTPUT_DIR': '/tmp/extraction_output',
            # Also test that other settings are preserved
            'DATA_DIR': './test_data',
            'LOG_LEVEL': 'DEBUG'
        }
        
        with patch.dict(os.environ, env_vars, clear=True):
            config = Config()
            
            # Test WikiExtractor settings
            assert config.get('EXTRACTOR_PROCESSES') == 12
            assert config.get('EXTRACTOR_JSON') is True
            assert config.get('EXTRACTOR_BLOCK_SIZE') == '2G'
            assert config.get('EXTRACTOR_OUTPUT_DIR') == '/tmp/extraction_output'
            
            # Test that other settings are preserved
            assert config.get('DATA_DIR') == './test_data'
            assert config.get('LOG_LEVEL') == 'DEBUG'
            
            # Test the helper method
            assert str(config.get_json_data_dir()) == '/tmp/extraction_output'

    def test_config_partial_override(self):
        """Test configuration with partial environment variable override"""
        env_vars = {
            'EXTRACTOR_PROCESSES': '6',
            'EXTRACTOR_BLOCK_SIZE': '750M'
            # Leave EXTRACTOR_JSON and EXTRACTOR_OUTPUT_DIR as defaults
        }
        
        with patch.dict(os.environ, env_vars, clear=True):
            config = Config()
            
            assert config.get('EXTRACTOR_PROCESSES') == 6
            assert config.get('EXTRACTOR_BLOCK_SIZE') == '750M'
            assert config.get('EXTRACTOR_JSON') is True  # Default
            assert config.get('EXTRACTOR_OUTPUT_DIR') == './data/json'  # Default
            assert config.get('EXTRACTOR_DECODE_UNICODE') is True  # Default

    def test_extractor_decode_unicode_boolean_conversion(self):
        """Test EXTRACTOR_DECODE_UNICODE boolean conversion from string"""
        # Test various true values
        true_values = ['true', 'True', 'TRUE', '1', 'yes', 'Yes']
        for true_val in true_values:
            with patch.dict(os.environ, {'EXTRACTOR_DECODE_UNICODE': true_val}, clear=True):
                config = Config()
                assert config.get('EXTRACTOR_DECODE_UNICODE') is True, f"Failed for value: {true_val}"
        
        # Test various false values
        false_values = ['false', 'False', 'FALSE', '0', 'no', 'No', '']
        for false_val in false_values:
            with patch.dict(os.environ, {'EXTRACTOR_DECODE_UNICODE': false_val}, clear=True):
                config = Config()
                assert config.get('EXTRACTOR_DECODE_UNICODE') is False, f"Failed for value: {false_val}"
