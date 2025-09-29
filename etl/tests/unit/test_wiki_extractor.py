"""Tests for WikiExtractor functionality"""

import pytest
import tempfile
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from dataclasses import dataclass

from src.core.wiki_extractor import WikipediaExtractor, ExtractResult, ExtractError
from src.utils.config import config


class TestWikipediaExtractor:
    """Test WikipediaExtractor class"""
    
    @pytest.fixture
    def extractor(self):
        """Create WikipediaExtractor instance"""
        return WikipediaExtractor()
    
    @pytest.fixture
    def sample_bz2_file(self, tmp_path):
        """Create sample bz2 file for testing"""
        sample_file = tmp_path / "test_sample.xml.bz2"
        sample_file.write_bytes(b"dummy bz2 content")
        return sample_file
    
    @pytest.fixture
    def output_dir(self, tmp_path):
        """Create output directory"""
        output_dir = tmp_path / "json_output"
        output_dir.mkdir()
        return output_dir

    def test_extract_to_json_basic(self, extractor, sample_bz2_file, output_dir):
        """Test basic extract_to_json functionality"""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            # Create some mock output files
            mock_file1 = output_dir / "AA" / "wiki_00"
            mock_file1.parent.mkdir(parents=True)
            mock_file1.write_text("mock content")
            
            result = extractor.extract_to_json(
                input_file=sample_bz2_file,
                output_dir=output_dir
            )
            
            assert isinstance(result, ExtractResult)
            assert result.input_file == sample_bz2_file
            assert result.output_dir == output_dir
            assert mock_run.called

    def test_extract_to_json_with_custom_options(self, extractor, sample_bz2_file, output_dir):
        """Test extract_to_json with custom options"""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            result = extractor.extract_to_json(
                input_file=sample_bz2_file,
                output_dir=output_dir,
                processes=8,
                block_size="1G",
                use_json=False
            )
            
            # コマンドライン引数の検証
            call_args = mock_run.call_args[0][0]
            assert '--processes' in call_args
            assert '8' in call_args
            assert '-b' in call_args
            assert '1G' in call_args
            assert '--json' not in call_args  # use_json=False

    def test_extract_to_json_with_json_enabled(self, extractor, sample_bz2_file, output_dir):
        """Test extract_to_json with JSON enabled"""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            result = extractor.extract_to_json(
                input_file=sample_bz2_file,
                output_dir=output_dir,
                use_json=True
            )
            
            # コマンドライン引数の検証
            call_args = mock_run.call_args[0][0]
            assert '--json' in call_args

    def test_extract_to_json_input_file_not_exists(self, extractor, output_dir):
        """Test extract_to_json with non-existent input file"""
        non_existent_file = Path("non_existent.xml.bz2")
        
        with pytest.raises(ExtractError, match="Input file does not exist"):
            extractor.extract_to_json(non_existent_file, output_dir)

    def test_extract_to_json_invalid_file_extension(self, extractor, output_dir, tmp_path):
        """Test extract_to_json with invalid file extension"""
        invalid_file = tmp_path / "test.txt"
        invalid_file.write_text("dummy content")
        
        with pytest.raises(ExtractError, match="Input file must be a bz2 file"):
            extractor.extract_to_json(invalid_file, output_dir)

    def test_extract_to_json_subprocess_error(self, extractor, sample_bz2_file, output_dir):
        """Test extract_to_json when subprocess fails"""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(1, "wikiextractor")
            
            with pytest.raises(ExtractError, match="WikiExtractor execution failed"):
                extractor.extract_to_json(sample_bz2_file, output_dir)

    def test_extract_to_json_non_zero_return_code(self, extractor, sample_bz2_file, output_dir):
        """Test extract_to_json when subprocess returns non-zero code"""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 1
            
            with pytest.raises(ExtractError, match="WikiExtractor execution failed with return code 1"):
                extractor.extract_to_json(sample_bz2_file, output_dir)

    def test_get_extract_info(self, extractor, sample_bz2_file):
        """Test get_extract_info method"""
        info = extractor.get_extract_info(sample_bz2_file)
        
        assert info['input_file'] == str(sample_bz2_file)
        assert 'output_dir' in info
        assert 'file_size' in info
        assert 'file_size_formatted' in info
        assert 'processes' in info
        assert 'block_size' in info
        assert 'json_output' in info
        assert 'estimated_time' in info

    def test_get_extract_info_with_custom_output_dir(self, extractor, sample_bz2_file, tmp_path):
        """Test get_extract_info with custom output directory"""
        custom_output = tmp_path / "custom_output"
        info = extractor.get_extract_info(sample_bz2_file, custom_output)
        
        assert info['output_dir'] == str(custom_output)

    def test_get_extract_info_file_not_exists(self, extractor):
        """Test get_extract_info with non-existent file"""
        non_existent_file = Path("non_existent.xml.bz2")
        
        with pytest.raises(ExtractError, match="Input file does not exist"):
            extractor.get_extract_info(non_existent_file)

    @patch('src.core.wiki_extractor.config')
    def test_default_config_values(self, mock_config, extractor, sample_bz2_file, output_dir):
        """Test default configuration values are used"""
        mock_config.get.side_effect = lambda key, default=None: {
            'EXTRACTOR_PROCESSES': 4,
            'EXTRACTOR_BLOCK_SIZE': '500M',
            'EXTRACTOR_JSON': True
        }.get(key, default)
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            extractor.extract_to_json(sample_bz2_file, output_dir)
            
            call_args = mock_run.call_args[0][0]
            assert '--processes' in call_args
            assert '4' in call_args
            assert '-b' in call_args
            assert '500M' in call_args
            assert '--json' in call_args

    def test_extract_result_output_files_collection(self, extractor, sample_bz2_file, output_dir):
        """Test that output files are correctly collected"""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            # Create mock output files
            (output_dir / "AA").mkdir()
            (output_dir / "AB").mkdir()
            file1 = output_dir / "AA" / "wiki_00"
            file2 = output_dir / "AB" / "wiki_00"
            file1.write_text("content1")
            file2.write_text("content2")
            
            result = extractor.extract_to_json(sample_bz2_file, output_dir)
            
            assert len(result.output_files) == 2
            assert file1 in result.output_files
            assert file2 in result.output_files
            assert result.total_size > 0

    def test_extract_with_unicode_decode_enabled(self, extractor, sample_bz2_file, output_dir):
        """Test extract_to_json with Unicode decode enabled"""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            # Create mock JSON file with Unicode escapes
            (output_dir / "AA").mkdir()
            json_file = output_dir / "AA" / "wiki_00"
            json_file.write_text('{"title": "\\u30d1\\u30ea", "text": "\\u65e5\\u672c"}\n')
            
            # Mock the decode function to be called
            with patch.object(extractor, '_decode_unicode_in_json_files') as mock_decode:
                mock_decode.return_value = 1
                
                result = extractor.extract_to_json(
                    sample_bz2_file, 
                    output_dir, 
                    decode_unicode=True
                )
                
                mock_decode.assert_called_once_with(output_dir)

    def test_extract_with_unicode_decode_disabled(self, extractor, sample_bz2_file, output_dir):
        """Test extract_to_json with Unicode decode disabled"""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            # Mock the decode function to ensure it's not called
            with patch.object(extractor, '_decode_unicode_in_json_files') as mock_decode:
                result = extractor.extract_to_json(
                    sample_bz2_file, 
                    output_dir, 
                    decode_unicode=False
                )
                
                mock_decode.assert_not_called()

    def test_decode_unicode_in_json_files(self, extractor, tmp_path):
        """Test Unicode decoding in JSON files"""
        # Create test directory and file
        output_dir = tmp_path / "test_output"
        output_dir.mkdir()
        
        json_file = output_dir / "test.json"
        # JSON with Unicode escapes
        json_file.write_text('{"title": "\\u30d1\\u30ea", "text": "\\u65e5\\u672c\\u306e\\u6b74\\u53f2"}\n')
        
        # Run decode function
        processed = extractor._decode_unicode_in_json_files(output_dir)
        
        # Verify file was processed
        assert processed == 1
        
        # Verify content was decoded
        content = json_file.read_text()
        assert "パリ" in content
        assert "日本の歴史" in content
        assert "\\u30d1\\u30ea" not in content

    def test_decode_unicode_in_json_files_no_changes(self, extractor, tmp_path):
        """Test Unicode decoding when no Unicode escapes are present"""
        # Create test directory and file
        output_dir = tmp_path / "test_output"
        output_dir.mkdir()
        
        json_file = output_dir / "test.json"
        # JSON without Unicode escapes
        json_file.write_text('{"title": "Paris", "text": "History of Japan"}\n')
        
        # Run decode function
        processed = extractor._decode_unicode_in_json_files(output_dir)
        
        # Verify no files were processed (no changes needed)
        assert processed == 0

    def test_decode_unicode_in_json_files_invalid_json(self, extractor, tmp_path):
        """Test Unicode decoding with invalid JSON"""
        # Create test directory and file
        output_dir = tmp_path / "test_output"
        output_dir.mkdir()
        
        json_file = output_dir / "test.json"
        # Invalid JSON
        json_file.write_text('{"title": "\\u30d1\\u30ea", invalid json}\n')
        
        # Run decode function (should not crash)
        processed = extractor._decode_unicode_in_json_files(output_dir)
        
        # Should handle gracefully
        assert processed == 0

    def test_decode_unicode_multiple_files(self, extractor, tmp_path):
        """Test Unicode decoding with multiple files"""
        # Create test directory structure
        output_dir = tmp_path / "test_output"
        (output_dir / "AA").mkdir(parents=True)
        (output_dir / "AB").mkdir(parents=True)
        
        # Create files with Unicode escapes
        file1 = output_dir / "AA" / "wiki_00"
        file2 = output_dir / "AB" / "wiki_00"
        file1.write_text('{"title": "\\u30d1\\u30ea"}\n')
        file2.write_text('{"title": "\\u65e5\\u672c"}\n')
        
        # Run decode function
        processed = extractor._decode_unicode_in_json_files(output_dir)
        
        # Verify both files were processed
        assert processed == 2
        
        # Verify both files were decoded
        assert "パリ" in file1.read_text()
        assert "日本" in file2.read_text()


class TestExtractResult:
    """Test ExtractResult dataclass"""
    
    def test_extract_result_creation(self, tmp_path):
        """Test ExtractResult creation and attributes"""
        input_file = tmp_path / "input.xml.bz2"
        output_dir = tmp_path / "output"
        output_files = [tmp_path / "file1.json", tmp_path / "file2.json"]
        
        result = ExtractResult(
            input_file=input_file,
            output_dir=output_dir,
            processing_time=123.45,
            output_files=output_files,
            total_size=1024000
        )
        
        assert result.input_file == input_file
        assert result.output_dir == output_dir
        assert result.processing_time == 123.45
        assert result.output_files == output_files
        assert result.total_size == 1024000


class TestExtractError:
    """Test ExtractError exception"""
    
    def test_extract_error_creation(self):
        """Test ExtractError creation"""
        error = ExtractError("Test error message")
        assert str(error) == "Test error message"
        assert isinstance(error, Exception)

    def test_extract_error_inheritance(self):
        """Test ExtractError inheritance"""
        error = ExtractError("Test error")
        assert isinstance(error, Exception)
        assert isinstance(error, ExtractError)
