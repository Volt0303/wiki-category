"""XML stream filtering utilities for Wikipedia pages"""

from typing import TextIO, List
from dataclasses import dataclass

from .category_utils import page_contains_target_categories, is_page_start_line, is_page_end_line


@dataclass
class FilterStats:
    """Statistics from XML stream filtering operation"""
    total_pages: int = 0
    matched_pages: int = 0
    excluded_pages: int = 0


def filter_xml_lines(
    input_stream: TextIO,
    output_stream: TextIO,
    categories: List[str]
) -> FilterStats:
    """
    Filter XML stream line by line, keeping only pages with target categories
    
    This function processes XML content line by line and applies category filtering
    to Wikipedia pages. Non-page content (XML headers, siteinfo, etc.) is passed
    through unchanged.
    
    Args:
        input_stream: Input text stream (e.g., from BZ2 decompressed file)
        output_stream: Output text stream (e.g., to BZ2 compressed file)
        categories: List of category keywords to match (partial match, case-insensitive)
        
    Returns:
        FilterStats with processing statistics
        
    Examples:
        >>> from io import StringIO
        >>> input_data = '''<?xml version="1.0"?>
        ... <mediawiki>
        ...   <page>
        ...     <title>Python</title>
        ...     <text>[[Category:技術]]</text>
        ...   </page>
        ...   <page>
        ...     <title>野球</title>
        ...     <text>[[Category:スポーツ]]</text>
        ...   </page>
        ... </mediawiki>'''
        >>> input_stream = StringIO(input_data)
        >>> output_stream = StringIO()
        >>> stats = filter_xml_lines(input_stream, output_stream, ['技術'])
        >>> stats.total_pages
        2
        >>> stats.matched_pages
        1
        >>> 'Python' in output_stream.getvalue()
        True
        >>> '野球' in output_stream.getvalue()
        False
    """
    stats = FilterStats()
    in_page = False
    current_page = []
    
    for line in input_stream:
        # <page>タグの開始を検出
        if is_page_start_line(line):
            in_page = True
            current_page = [line]
        
        # <page>内にいる場合
        elif in_page:
            current_page.append(line)
            
            # </page>タグの終了を検出
            if is_page_end_line(line):
                stats.total_pages += 1
                
                # カテゴリ判定
                page_text = ''.join(current_page)
                if page_contains_target_categories(page_text, categories):
                    # カテゴリが含まれていれば出力
                    stats.matched_pages += 1
                    for page_line in current_page:
                        output_stream.write(page_line)
                else:
                    stats.excluded_pages += 1
                
                # ページ処理終了
                in_page = False
                current_page = []
        
        # <page>外の行（XMLヘッダー、siteinfo、その他）はそのまま素通し
        else:
            output_stream.write(line)
    
    return stats
