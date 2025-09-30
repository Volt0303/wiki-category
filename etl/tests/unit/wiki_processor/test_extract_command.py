"""Tests for extract CLI command"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from typer.testing import CliRunner
from pathlib import Path

from src.cli.commands import app
from src.core.wiki_extractor import ExtractResult, ExtractError


class TestExtractCommand:
    """Test extract CLI command"""
    
    @pytest.fixture
    def runner(self):
        """Create CLI runner"""
        return CliRunner()
    
    @pytest.fixture
    def sample_result(self, tmp_path):
        """Create sample ExtractResult"""
        # ファイルを実際に作成してファイル存在エラーを防ぐ
        output_dir = tmp_path / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        aa_dir = output_dir / "AA"
        ab_dir = output_dir / "AB"
        aa_dir.mkdir(parents=True, exist_ok=True)
        ab_dir.mkdir(parents=True, exist_ok=True)
        
        output_files = [
            aa_dir / "wiki_00",
            ab_dir / "wiki_00"
        ]
        
        # ファイルを実際に作成
        for file_path in output_files:
            file_path.write_text("dummy content")
        
        return ExtractResult(
            input_file=tmp_path / "input.xml.bz2",
            output_dir=output_dir,
            processing_time=60.5,
            output_files=output_files,
            total_size=1024000
        )

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_basic(self, mock_config, mock_extractor_class, runner, sample_result):
        """Test basic extract command"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_extractor.extract_to_json.return_value = sample_result
        
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        mock_config.get.return_value = 4  # EXTRACTOR_PROCESSES
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2"])
        
        assert result.exit_code == 0
        assert "✅ Extraction completed" in result.stdout
        mock_extractor.extract_to_json.assert_called_once()

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_with_options(self, mock_config, mock_extractor_class, runner, sample_result):
        """Test extract command with options"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_extractor.extract_to_json.return_value = sample_result
        
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, [
                "extract", "test_input.xml.bz2",
                "--processes", "8",
                "--block-size", "1G",
                "--output", "custom_output"
            ])
        
        assert result.exit_code == 0
        call_args = mock_extractor.extract_to_json.call_args
        assert call_args.kwargs['processes'] == 8
        assert call_args.kwargs['block_size'] == "1G"

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_no_json_option(self, mock_config, mock_extractor_class, runner, sample_result):
        """Test extract command with --no-json option"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_extractor.extract_to_json.return_value = sample_result
        
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2", "--no-json"])
        
        assert result.exit_code == 0
        call_args = mock_extractor.extract_to_json.call_args
        assert call_args.kwargs['use_json'] is False

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_info_only(self, mock_config, mock_extractor_class, runner):
        """Test extract command with --info flag"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_extractor.get_extract_info.return_value = {
            'input_file': 'test.xml.bz2',
            'output_dir': 'output/',
            'file_size_formatted': '100 MB',
            'processes': 4,
            'block_size': '500M',
            'json_output': True,
            'estimated_time': 'Unknown'
        }
        
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2", "--info"])
        
        assert result.exit_code == 0
        assert "🔍 Extract Information" in result.stdout
        assert "File size: 100 MB" in result.stdout
        assert "Processes: 4" in result.stdout
        assert "Block size: 500M" in result.stdout
        assert "JSON output: Yes" in result.stdout
        mock_extractor.get_extract_info.assert_called_once()
        mock_extractor.extract_to_json.assert_not_called()

    @patch('src.cli.commands.config')
    def test_extract_command_file_not_found(self, mock_config, runner):
        """Test extract command with non-existent file"""
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        
        with patch('pathlib.Path.exists', return_value=False):
            result = runner.invoke(app, ["extract", "non_existent.xml.bz2"])
        
        assert result.exit_code == 1
        # typerによる例外処理でstderrに出力される場合があるため、両方をチェック
        output = result.stdout + result.stderr
        assert "❌ Input file not found" in output or "non_existent.xml.bz2" in output

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_extract_error(self, mock_config, mock_extractor_class, runner):
        """Test extract command when ExtractError occurs"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_extractor.extract_to_json.side_effect = ExtractError("Test error")
        
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2"])
        
        assert result.exit_code == 1
        # エラーメッセージが標準出力または標準エラーに出力される
        output = result.stdout + result.stderr
        assert "❌ Extract failed: Test error" in output or "Test error" in output

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_keyboard_interrupt(self, mock_config, mock_extractor_class, runner):
        """Test extract command with keyboard interrupt"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_extractor.extract_to_json.side_effect = KeyboardInterrupt()
        
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2"])
        
        assert result.exit_code == 1
        # キーボード割り込みメッセージが標準出力または標準エラーに出力される
        output = result.stdout + result.stderr
        assert "⚠️  Extraction interrupted by user" in output or "interrupted" in output

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_file_resolution_from_filtered_dir(self, mock_config, mock_extractor_class, runner, sample_result):
        """Test extract command resolves file from filtered directory"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_extractor.extract_to_json.return_value = sample_result
        
        mock_filtered_dir = Path("/tmp/filtered")
        mock_config.get_filtered_data_dir.return_value = mock_filtered_dir
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        def mock_exists(self):
            # Return True only for the filtered directory path
            return str(self) == str(mock_filtered_dir / "test_input.xml.bz2")
        
        with patch.object(Path, 'exists', mock_exists):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2"])
        
        assert result.exit_code == 0
        # Verify the correct path was passed to extract_to_json
        call_args = mock_extractor.extract_to_json.call_args
        assert call_args.kwargs['input_file'] == mock_filtered_dir / "test_input.xml.bz2"

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_output_files_display(self, mock_config, mock_extractor_class, runner, tmp_path):
        """Test extract command displays output files correctly"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        
        # Create sample output files with content
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / "AA").mkdir()
        (output_dir / "AB").mkdir()
        
        file1 = output_dir / "AA" / "wiki_00"
        file2 = output_dir / "AB" / "wiki_00"
        file1.write_text("content1" * 1000)  # Make files have some size
        file2.write_text("content2" * 1000)
        
        sample_result = ExtractResult(
            input_file=tmp_path / "input.xml.bz2",
            output_dir=output_dir,
            processing_time=60.5,
            output_files=[file1, file2],
            total_size=file1.stat().st_size + file2.stat().st_size
        )
        
        mock_extractor.extract_to_json.return_value = sample_result
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2"])
        
        assert result.exit_code == 0
        assert "Sample output files:" in result.stdout
        assert "AA/wiki_00" in result.stdout
        assert "AB/wiki_00" in result.stdout

    @patch('src.cli.commands.WikipediaExtractor')
    @patch('src.cli.commands.config')
    def test_extract_command_many_output_files(self, mock_config, mock_extractor_class, runner, tmp_path):
        """Test extract command with many output files shows truncated list"""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        
        # Create 10 output files
        output_dir = tmp_path / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_files = []
        for i in range(10):
            file_path = output_dir / f"file_{i}"
            file_path.write_text(f"dummy content {i}")
            output_files.append(file_path)
        
        sample_result = ExtractResult(
            input_file=tmp_path / "input.xml.bz2",
            output_dir=output_dir,
            processing_time=60.5,
            output_files=output_files,
            total_size=1024000
        )
        
        mock_extractor.extract_to_json.return_value = sample_result
        mock_config.get_filtered_data_dir.return_value = Path("/tmp/filtered")
        mock_config.get_json_data_dir.return_value = Path("/tmp/json")
        
        with patch('pathlib.Path.exists', return_value=True):
            result = runner.invoke(app, ["extract", "test_input.xml.bz2"])
        
        assert result.exit_code == 0
        assert "... and 5 more files" in result.stdout



