"""Wikipedia XML extraction functionality using WikiExtractor"""

import subprocess
import time
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime

from ..utils.config import config
from ..utils.logger import setup_logger

logger = setup_logger('wiki_extractor')


@dataclass
class ExtractResult:
    """Results of the extraction operation"""
    input_file: Path
    output_dir: Path
    processing_time: float
    output_files: List[Path]
    total_size: int


class ExtractError(Exception):
    """Extract operation error"""
    pass


class WikipediaExtractor:
    """Extract Wikipedia XML dump files to JSON using WikiExtractor"""
    
    def __init__(self):
        pass
    
    def extract_to_json(
        self,
        input_file: Path,
        output_dir: Path,
        processes: Optional[int] = None,
        block_size: Optional[str] = None,
        use_json: Optional[bool] = None,
        decode_unicode: Optional[bool] = None
    ) -> ExtractResult:
        """
        Extract Wikipedia XML dump to JSON using WikiExtractor
        
        Args:
            input_file: Input bz2 XML file path
            output_dir: Output directory path
            processes: Number of processes (if None, uses config)
            block_size: Block size (if None, uses config)
            use_json: Enable JSON output (if None, uses config)
            decode_unicode: Enable Unicode escape decoding (if None, uses config)
        
        Returns:
            ExtractResult with statistics
        """
        start_time = datetime.now()
        
        # バリデーション
        if not input_file.exists():
            raise ExtractError(f"Input file does not exist: {input_file}")
        
        if not input_file.suffix == '.bz2':
            raise ExtractError(f"Input file must be a bz2 file: {input_file}")
        
        # 設定の決定（引数 > 環境変数 > デフォルト）
        final_processes = processes if processes is not None else config.get('EXTRACTOR_PROCESSES')
        final_block_size = block_size if block_size is not None else config.get('EXTRACTOR_BLOCK_SIZE')
        final_use_json = use_json if use_json is not None else config.get('EXTRACTOR_JSON')
        final_decode_unicode = decode_unicode if decode_unicode is not None else config.get('EXTRACTOR_DECODE_UNICODE')
        
        logger.info(f"Starting extraction with processes={final_processes}, block_size={final_block_size}, json={final_use_json}, decode_unicode={final_decode_unicode}")
        
        # 出力ディレクトリの作成
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # ファイルサイズ（処理前）
        file_size_before = input_file.stat().st_size
        
        try:
            # WikiExtractorコマンドの構築
            command = [
                'python', '-m', 'wikiextractor.WikiExtractor',
                str(input_file),
                '--processes', str(final_processes),
                '-b', final_block_size,
                '-o', str(output_dir)
            ]
            
            # JSONオプションの追加
            if final_use_json:
                command.append('--json')
            
            logger.info(f"Executing WikiExtractor: {' '.join(command)}")
            
            # WikiExtractorの実行
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True
            )
            
            if result.returncode != 0:
                raise ExtractError(f"WikiExtractor execution failed with return code {result.returncode}")
            
            logger.info("WikiExtractor execution completed successfully")
            
        except subprocess.CalledProcessError as e:
            error_msg = f"WikiExtractor execution failed: {e}"
            if e.stderr:
                error_msg += f"\nStderr: {e.stderr}"
            logger.error(error_msg)
            raise ExtractError(error_msg)
        except Exception as e:
            logger.error(f"Unexpected error during extraction: {e}")
            raise ExtractError(f"Unexpected error during extraction: {e}")
        
        # 出力ファイルの収集
        output_files = []
        total_size = 0
        
        if output_dir.exists():
            for file_path in output_dir.rglob('*'):
                if file_path.is_file():
                    output_files.append(file_path)
                    total_size += file_path.stat().st_size
        
        # 結果の計算
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        result = ExtractResult(
            input_file=input_file,
            output_dir=output_dir,
            processing_time=processing_time,
            output_files=output_files,
            total_size=total_size
        )
        
        logger.info(f"Extraction completed: {len(output_files)} files, {total_size} bytes, {processing_time:.1f}s")
        
        # Unicodeデコード処理
        if final_decode_unicode:
            logger.info("Starting Unicode decode post-processing...")
            decoded_files = self._decode_unicode_in_json_files(output_dir)
            logger.info(f"Unicode decoding completed: {decoded_files} files processed")
        
        return result
    
    def get_extract_info(self, input_file: Path, output_dir: Optional[Path] = None) -> Dict[str, Any]:
        """Get information about extraction without actually performing it"""
        if not input_file.exists():
            raise ExtractError(f"Input file does not exist: {input_file}")
        
        file_size = input_file.stat().st_size
        file_size_mb = file_size / (1024 * 1024)
        
        # 出力ディレクトリの決定
        if output_dir is None:
            output_dir = config.get_json_data_dir()
        
        return {
            'input_file': str(input_file),
            'output_dir': str(output_dir),
            'file_size': file_size,
            'file_size_formatted': f"{file_size_mb:.1f} MB",
            'processes': config.get('EXTRACTOR_PROCESSES'),
            'block_size': config.get('EXTRACTOR_BLOCK_SIZE'),
            'json_output': config.get('EXTRACTOR_JSON'),
            'estimated_time': "Depends on file size and system performance"
        }
    
    def _decode_unicode_in_json_files(self, output_dir: Path) -> int:
        """
        WikiExtractor出力のUnicodeエスケープを解除
        
        Args:
            output_dir: 出力ディレクトリ
        
        Returns:
            処理したファイル数
        """
        processed_files = 0
        
        # 出力ディレクトリ内の全ファイルを処理
        for json_file in output_dir.rglob('*'):
            if json_file.is_file() and not json_file.name.startswith('.'):
                try:
                    decoded_lines = []
                    encoding_changed = False
                    
                    # ファイルを1行ずつ処理（WikiExtractorは改行区切りJSON）
                    with open(json_file, 'r', encoding='utf-8') as f:
                        for line_num, line in enumerate(f, 1):
                            line = line.strip()
                            if not line:
                                continue
                            
                            try:
                                # JSONとしてパース
                                data = json.loads(line)
                                
                                # ensure_ascii=Falseで再エンコード（Unicodeエスケープ解除）
                                decoded_line = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
                                decoded_lines.append(decoded_line)
                                
                                # エスケープされた文字が含まれていたかチェック
                                if '\\u' in line and '\\u' not in decoded_line:
                                    encoding_changed = True
                                
                            except json.JSONDecodeError as e:
                                logger.warning(f"Invalid JSON at {json_file}:{line_num}: {e}")
                                # 無効なJSONの場合はそのまま保持
                                decoded_lines.append(line)
                    
                    # エンコーディングが変更された場合のみファイルを更新
                    if encoding_changed and decoded_lines:
                        with open(json_file, 'w', encoding='utf-8') as f:
                            for line in decoded_lines:
                                f.write(line + '\n')
                        
                        processed_files += 1
                        logger.debug(f"Unicode decoded: {json_file}")
                
                except (IOError, UnicodeDecodeError) as e:
                    logger.warning(f"Could not process file {json_file}: {e}")
        
        return processed_files
