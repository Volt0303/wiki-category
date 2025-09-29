"""Wikipedia XML category filtering functionality"""

import bz2
from pathlib import Path
from typing import List, Optional, Callable, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import io

from ..utils.config import config
from ..utils.logger import setup_logger
from ..utils.xml_stream_filter import filter_xml_lines

logger = setup_logger('wiki_filter')


@dataclass
class FilterResult:
    """Results of the filtering operation"""
    input_file: Path
    output_file: Path
    total_pages: int
    matched_pages: int
    excluded_pages: int
    processing_time: float
    file_size_before: int
    file_size_after: int


class FilterError(Exception):
    """Filter operation error"""
    pass


class WikipediaFilter:
    """Filter Wikipedia XML dump files by categories"""
    
    def __init__(self):
        self.buffer_size = 8192
        
    
    
    def filter_by_categories(
        self,
        input_file: Path,
        output_file: Path,
        categories: Optional[List[str]] = None
    ) -> FilterResult:
        """
        Filter Wikipedia XML dump by categories using simple pass-through approach
        
        Args:
            input_file: Input bz2 XML file path
            output_file: Output bz2 XML file path
            categories: List of category keywords to match (if None, uses config)
        
        Returns:
            FilterResult with statistics
        """
        start_time = datetime.now()
        
        # バリデーション
        if not input_file.exists():
            raise FilterError(f"Input file does not exist: {input_file}")
        
        if not input_file.suffix == '.bz2':
            raise FilterError(f"Input file must be a bz2 file: {input_file}")
        
        # カテゴリ設定
        if categories is None:
            categories = config.get_filter_categories()
        
        if not categories:
            raise FilterError("No filter categories specified")
        
        logger.info(f"Starting filtering with categories: {categories}")
        
        # 出力ディレクトリの作成
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # ファイルサイズ（処理前）
        file_size_before = input_file.stat().st_size
        
        try:
            # 一時的な出力ファイル
            temp_output = output_file.with_suffix('.tmp.bz2')
            
            with bz2.BZ2File(input_file, 'rb') as infile_bytes:
                with io.TextIOWrapper(infile_bytes, encoding='utf-8') as infile:
                    with bz2.BZ2File(temp_output, 'wb') as outfile_bytes:
                        with io.TextIOWrapper(outfile_bytes, encoding='utf-8') as outfile:
                            # 切り出した関数を呼び出し
                            stats = filter_xml_lines(infile, outfile, categories)
                            total_pages = stats.total_pages
                            matched_pages = stats.matched_pages
                            excluded_pages = stats.excluded_pages
            
            # 一時ファイルを正式な出力ファイルに移動
            temp_output.rename(output_file)
            
        except Exception as e:
            # エラー時は一時ファイルを削除
            if 'temp_output' in locals() and temp_output.exists():
                temp_output.unlink()
            raise FilterError(f"Error during filtering: {e}")
        
        # 結果の計算
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        file_size_after = output_file.stat().st_size if output_file.exists() else 0
        
        result = FilterResult(
            input_file=input_file,
            output_file=output_file,
            total_pages=total_pages,
            matched_pages=matched_pages,
            excluded_pages=excluded_pages,
            processing_time=processing_time,
            file_size_before=file_size_before,
            file_size_after=file_size_after
        )
        
        logger.info(f"Filtering completed: {matched_pages}/{total_pages} pages matched")
        return result
    
    def get_filter_info(self, input_file: Path, categories: Optional[List[str]] = None) -> Dict[str, Any]:
        """Get information about filtering without actually performing it"""
        if not input_file.exists():
            raise FilterError(f"Input file does not exist: {input_file}")
        
        if categories is None:
            categories = config.get_filter_categories()
        
        file_size = input_file.stat().st_size
        file_size_mb = file_size / (1024 * 1024)
        
        # 出力ファイル名を生成
        output_dir = config.get_filtered_data_dir()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{input_file.stem}_filtered_{timestamp}.xml.bz2"
        output_path = output_dir / output_filename
        
        return {
            'input_file': str(input_file),
            'output_file': str(output_path),
            'file_size': file_size,
            'file_size_formatted': f"{file_size_mb:.1f} MB",
            'filter_categories': categories,
            'estimated_time': "Unknown (depends on file size and content)"
        }
