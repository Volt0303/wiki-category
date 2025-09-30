"""Wikipedia document chunking processor"""

from pathlib import Path
from typing import Optional, List, Tuple
from concurrent.futures import ProcessPoolExecutor, as_completed
from src.utils.config import config
from src.utils.chunk_utils import ChunkUtils
from src.utils.file_scanner import FileScanner
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class WikiChunker:
    """Wikipedia文書のチャンク化処理メインクラス"""
    
    def __init__(self):
        """設定とユーティリティの初期化"""
        self.config = config
        self.chunk_config = self.config.get_chunk_config()
        self.chunk_utils = ChunkUtils(self.chunk_config)
        self.file_scanner = FileScanner(self.config.get_json_data_dir())
        
        # 設定検証とディレクトリ作成
        self.config.validate()
        
    def chunk_all(self, 
                  target_directory: Optional[str] = None, 
                  force: bool = False,
                  parallel: bool = True) -> bool:
        """
        全体のチャンク化処理
        
        Args:
            target_directory (Optional[str]): 特定ディレクトリのみ処理
            force (bool): 既存ファイルを強制上書き
            parallel (bool): 並列処理を有効にする
            
        Returns:
            bool: 処理成功フラグ
        """
        logger.info("Starting Wikipedia chunking process")
        logger.info(f"Configuration: {self.chunk_config}")
        
        try:
            # ファイル一覧取得
            file_pairs = self.file_scanner.get_all_file_pairs(target_directory)
            if not file_pairs:
                logger.warning("No files found to process")
                return True
            
            # 既存ファイルチェック
            file_pairs = self.file_scanner.check_existing_outputs(file_pairs, force)
            if not file_pairs:
                logger.info("All files already processed")
                return True
            
            # 入力ファイル検証
            file_pairs = self.file_scanner.validate_input_files(file_pairs)
            if not file_pairs:
                logger.error("No valid input files found")
                return False
            
            logger.info(f"Processing {len(file_pairs)} files")
            
            # 処理実行
            if parallel and len(file_pairs) > 1:
                results = self._process_files_parallel(file_pairs)
            else:
                results = self._process_files_sequential(file_pairs)
            
            # 統計出力
            self._print_final_statistics(results)
            
            logger.info("Wikipedia chunking process completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Chunking process failed: {e}")
            return False
    
    def chunk_directory(self, directory: str, force: bool = False) -> bool:
        """
        特定ディレクトリのチャンク化処理
        
        Args:
            directory (str): ディレクトリ名
            force (bool): 既存ファイルを強制上書き
            
        Returns:
            bool: 処理成功フラグ
        """
        return self.chunk_all(target_directory=directory, force=force)
    
    def chunk_file(self, input_path: Path, output_path: Path) -> Tuple[int, int, int, int]:
        """
        単一ファイルのチャンク化処理
        
        Args:
            input_path (Path): 入力ファイルパス
            output_path (Path): 出力ファイルパス
            
        Returns:
            Tuple[int, int, int, int]: 処理統計
        """
        return self.chunk_utils.process_file(input_path, output_path)
    
    def _process_files_sequential(self, file_pairs: List[Tuple[Path, Path]]) -> List[Tuple[int, int, int, int]]:
        """
        ファイルの逐次処理
        
        Args:
            file_pairs (List[Tuple[Path, Path]]): 処理対象ファイルペア
            
        Returns:
            List[Tuple[int, int, int, int]]: 各ファイルの処理結果
        """
        results = []
        
        for i, (input_path, output_path) in enumerate(file_pairs, 1):
            logger.info(f"Processing file {i}/{len(file_pairs)}: {input_path.name}")
            
            try:
                result = self.chunk_utils.process_file(input_path, output_path)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {input_path}: {e}")
                # エラーがあっても続行
                results.append((0, 0, 0, 0))
        
        return results
    
    def _process_files_parallel(self, file_pairs: List[Tuple[Path, Path]]) -> List[Tuple[int, int, int, int]]:
        """
        ファイルの並列処理
        
        Args:
            file_pairs (List[Tuple[Path, Path]]): 処理対象ファイルペア
            
        Returns:
            List[Tuple[int, int, int, int]]: 各ファイルの処理結果
        """
        max_workers = min(self.chunk_config['parallel_workers'], len(file_pairs))
        logger.info(f"Using {max_workers} parallel workers")
        
        results = []
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            # タスク投入
            future_to_file = {
                executor.submit(process_single_file, input_path, output_path, self.chunk_config): 
                (input_path, output_path)
                for input_path, output_path in file_pairs
            }
            
            # 結果収集
            completed = 0
            for future in as_completed(future_to_file):
                input_path, output_path = future_to_file[future]
                completed += 1
                
                try:
                    result = future.result()
                    results.append(result)
                    logger.info(f"Completed {completed}/{len(file_pairs)}: {input_path.name}")
                except Exception as e:
                    logger.error(f"Failed to process {input_path}: {e}")
                    results.append((0, 0, 0, 0))
        
        return results
    
    def _print_final_statistics(self, results: List[Tuple[int, int, int, int]]) -> None:
        """
        最終統計の出力
        
        Args:
            results (List[Tuple[int, int, int, int]]): 各ファイルの処理結果
        """
        stats = self.chunk_utils.get_statistics_summary(results)
        
        logger.info("=== Final Statistics ===")
        logger.info(f"Files processed: {stats['files_processed']}")
        logger.info(f"Total articles: {stats['total_articles']}")
        logger.info(f"Processed articles: {stats['processed_articles']}")
        logger.info(f"Skipped articles: {stats['skipped_articles']}")
        logger.info(f"Total chunks generated: {stats['total_chunks']}")
        
        if stats['total_articles'] > 0:
            process_rate = (stats['processed_articles'] / stats['total_articles']) * 100
            logger.info(f"Processing rate: {process_rate:.1f}%")
        
        if stats['processed_articles'] > 0:
            avg_chunks = stats['total_chunks'] / stats['processed_articles']
            logger.info(f"Average chunks per article: {avg_chunks:.1f}")


def process_single_file(input_path: Path, output_path: Path, chunk_config: dict) -> Tuple[int, int, int, int]:
    """
    単一ファイル処理（並列処理用の独立関数）
    
    Args:
        input_path (Path): 入力ファイルパス
        output_path (Path): 出力ファイルパス
        chunk_config (dict): チャンク設定
        
    Returns:
        Tuple[int, int, int, int]: 処理統計
    """
    chunk_utils = ChunkUtils(chunk_config)
    return chunk_utils.process_file(input_path, output_path)
