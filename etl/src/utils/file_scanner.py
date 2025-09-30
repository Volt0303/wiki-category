"""File scanner utility for Wikipedia chunking process"""

import os
from pathlib import Path
from typing import List, Dict, Tuple
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class FileScanner:
    """ディレクトリとファイルのスキャン機能"""
    
    def __init__(self, json_base_dir: Path):
        self.json_base_dir = Path(json_base_dir)
        
    def scan_json_directories(self) -> List[str]:
        """
        data/json/ 以下のディレクトリ一覧を取得
        
        Returns:
            List[str]: ディレクトリ名のリスト（例: ["AA", "AB", ...]）
        """
        if not self.json_base_dir.exists():
            logger.warning(f"JSON base directory does not exist: {self.json_base_dir}")
            return []
        
        directories = []
        for item in self.json_base_dir.iterdir():
            if item.is_dir() and not item.name.startswith('.'):
                directories.append(item.name)
        
        directories.sort()  # アルファベット順でソート
        logger.info(f"Found {len(directories)} directories: {directories}")
        return directories
    
    def get_wiki_files(self, directory_name: str) -> List[str]:
        """
        指定ディレクトリ内のwiki_xxファイル一覧を取得
        
        Args:
            directory_name (str): ディレクトリ名（例: "AA"）
            
        Returns:
            List[str]: ファイル名のリスト（例: ["wiki_00", "wiki_01", ...]）
        """
        directory_path = self.json_base_dir / directory_name
        if not directory_path.exists():
            logger.warning(f"Directory does not exist: {directory_path}")
            return []
        
        wiki_files = []
        for item in directory_path.iterdir():
            if item.is_file() and item.name.startswith('wiki_'):
                wiki_files.append(item.name)
        
        wiki_files.sort()  # ファイル名順でソート
        logger.debug(f"Found {len(wiki_files)} wiki files in {directory_name}: {wiki_files}")
        return wiki_files
    
    def get_all_file_pairs(self, target_directory: str = None) -> List[Tuple[Path, Path]]:
        """
        処理対象ファイルペア（入力、出力）の一覧を取得
        
        Args:
            target_directory (str, optional): 特定ディレクトリのみ処理する場合
            
        Returns:
            List[Tuple[Path, Path]]: (入力ファイル, 出力ファイル)のペアリスト
        """
        file_pairs = []
        
        if target_directory:
            directories = [target_directory] if target_directory in self.scan_json_directories() else []
        else:
            directories = self.scan_json_directories()
        
        for directory in directories:
            wiki_files = self.get_wiki_files(directory)
            for wiki_file in wiki_files:
                input_path = self.json_base_dir / directory / wiki_file
                output_filename = f"{directory}_{wiki_file}_chunks.jsonl"
                output_path = self.json_base_dir.parent / "chunked" / output_filename
                file_pairs.append((input_path, output_path))
        
        logger.info(f"Generated {len(file_pairs)} file pairs for processing")
        return file_pairs
    
    def check_existing_outputs(self, file_pairs: List[Tuple[Path, Path]], force: bool = False) -> List[Tuple[Path, Path]]:
        """
        既存の出力ファイルをチェックし、処理対象を絞り込み
        
        Args:
            file_pairs (List[Tuple[Path, Path]]): 全ファイルペア
            force (bool): 強制上書きフラグ
            
        Returns:
            List[Tuple[Path, Path]]: 実際に処理するファイルペア
        """
        if force:
            logger.info("Force mode: processing all files")
            return file_pairs
        
        to_process = []
        skipped = 0
        
        for input_path, output_path in file_pairs:
            if output_path.exists():
                logger.debug(f"Output exists, skipping: {output_path}")
                skipped += 1
            else:
                to_process.append((input_path, output_path))
        
        logger.info(f"Processing {len(to_process)} files, skipping {skipped} existing outputs")
        return to_process
    
    def validate_input_files(self, file_pairs: List[Tuple[Path, Path]]) -> List[Tuple[Path, Path]]:
        """
        入力ファイルの存在確認
        
        Args:
            file_pairs (List[Tuple[Path, Path]]): ファイルペア
            
        Returns:
            List[Tuple[Path, Path]]: 有効なファイルペア
        """
        valid_pairs = []
        invalid_count = 0
        
        for input_path, output_path in file_pairs:
            if input_path.exists() and input_path.is_file():
                valid_pairs.append((input_path, output_path))
            else:
                logger.error(f"Input file not found: {input_path}")
                invalid_count += 1
        
        if invalid_count > 0:
            logger.warning(f"Found {invalid_count} invalid input files")
        
        return valid_pairs
