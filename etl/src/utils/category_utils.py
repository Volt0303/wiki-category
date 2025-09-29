"""Category filtering utilities for Wikipedia pages"""

import re
from typing import List, Optional


def extract_categories_from_page_text(page_text: str) -> List[str]:
    """
    Extract category names from Wikipedia page text
    
    Args:
        page_text: Full page content including all XML
        
    Returns:
        List of category names found in the page
        
    Examples:
        >>> extract_categories_from_page_text("[[Category:技術]][[Category:プログラミング]]")
        ['技術', 'プログラミング']
    """
    try:
        # [[Category:XXX]] または [[カテゴリ:XXX]] パターンを検索
        category_pattern = r'\[\[(?:Category|カテゴリ):([^\]]+)\]\]'
        categories = re.findall(category_pattern, page_text, re.IGNORECASE)
        
        # カテゴリ名をクリーンアップ（パイプ記号で分割されている場合は最初の部分のみ使用）
        cleaned_categories = []
        for cat in categories:
            cat_name = cat.split('|')[0].strip()
            if cat_name:
                cleaned_categories.append(cat_name)
        
        return cleaned_categories
    except Exception:
        return []


def matches_target_categories(page_categories: List[str], target_categories: List[str]) -> bool:
    """
    Check if any page category matches target categories (partial match)
    
    Args:
        page_categories: List of categories found in the page
        target_categories: List of target category keywords to match
        
    Returns:
        True if any page category contains any target category keyword (case-insensitive)
        
    Examples:
        >>> matches_target_categories(['プログラミング言語', 'コンピュータ'], ['プログラミング'])
        True
        >>> matches_target_categories(['スポーツ', '野球'], ['技術', 'プログラミング'])
        False
    """
    if not page_categories or not target_categories:
        return False
    
    for page_cat in page_categories:
        for target_cat in target_categories:
            # 部分一致チェック（大文字小文字を無視）
            if target_cat.lower() in page_cat.lower():
                return True
    
    return False


def page_contains_target_categories(page_text: str, target_categories: List[str]) -> bool:
    """
    Check if a Wikipedia page contains any of the target categories
    
    Args:
        page_text: Full page content including all XML
        target_categories: List of target category keywords to match
        
    Returns:
        True if the page contains any target categories
        
    Examples:
        >>> page_contains_target_categories("[[Category:技術]]", ['技術'])
        True
        >>> page_contains_target_categories("[[Category:スポーツ]]", ['技術', 'プログラミング'])
        False
    """
    page_categories = extract_categories_from_page_text(page_text)
    return matches_target_categories(page_categories, target_categories)


def is_page_start_line(line: str) -> bool:
    """
    Check if a line contains a page start tag
    
    Args:
        line: A line from the XML file
        
    Returns:
        True if the line contains <page> tag
    """
    return '<page>' in line


def is_page_end_line(line: str) -> bool:
    """
    Check if a line contains a page end tag
    
    Args:
        line: A line from the XML file
        
    Returns:
        True if the line contains </page> tag
    """
    return '</page>' in line
