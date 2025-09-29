"""Unit tests for category utilities"""

import pytest
from src.utils.category_utils import (
    extract_categories_from_page_text,
    matches_target_categories,
    page_contains_target_categories,
    is_page_start_line,
    is_page_end_line
)


class TestExtractCategoriesFromPageText:
    """Test category extraction from page text"""
    
    def test_extract_basic_categories(self):
        """Test basic category extraction"""
        text = "Some content [[Category:技術]] more content [[Category:プログラミング]]"
        result = extract_categories_from_page_text(text)
        assert result == ['技術', 'プログラミング']
    
    def test_extract_katakana_categories(self):
        """Test extraction with katakana Category tag"""
        text = "[[カテゴリ:科学]] and [[カテゴリ:数学]]"
        result = extract_categories_from_page_text(text)
        assert result == ['科学', '数学']
    
    def test_extract_mixed_case_categories(self):
        """Test case-insensitive extraction"""
        text = "[[category:技術]] and [[CATEGORY:プログラミング]]"
        result = extract_categories_from_page_text(text)
        assert result == ['技術', 'プログラミング']
    
    def test_extract_categories_with_pipes(self):
        """Test categories with pipe notation"""
        text = "[[Category:技術|テクノロジー]] [[Category:プログラミング|コーディング]]"
        result = extract_categories_from_page_text(text)
        assert result == ['技術', 'プログラミング']
    
    def test_extract_no_categories(self):
        """Test when no categories are present"""
        text = "No categories in this text"
        result = extract_categories_from_page_text(text)
        assert result == []
    
    def test_extract_empty_text(self):
        """Test with empty text"""
        result = extract_categories_from_page_text("")
        assert result == []
    
    def test_extract_complex_page_content(self):
        """Test with realistic page content"""
        text = """
        <page>
            <title>Python</title>
            <text>
                Pythonは汎用プログラミング言語です。
                
                [[Category:プログラミング言語]]
                [[Category:コンピュータ言語]]
                [[Category:技術]]
                
                関連項目:
                * [[Java]]
                * [[C++]]
            </text>
        </page>
        """
        result = extract_categories_from_page_text(text)
        assert set(result) == {'プログラミング言語', 'コンピュータ言語', '技術'}


class TestMatchesTargetCategories:
    """Test category matching logic"""
    
    def test_exact_match(self):
        """Test exact category match"""
        page_cats = ['技術', 'プログラミング']
        target_cats = ['技術']
        assert matches_target_categories(page_cats, target_cats) is True
    
    def test_partial_match(self):
        """Test partial category match"""
        page_cats = ['プログラミング言語', 'コンピュータサイエンス']
        target_cats = ['プログラミング']
        assert matches_target_categories(page_cats, target_cats) is True
    
    def test_case_insensitive_match(self):
        """Test case-insensitive matching"""
        page_cats = ['プログラミング言語']
        target_cats = ['プログラミング']
        assert matches_target_categories(page_cats, target_cats) is True
    
    def test_no_match(self):
        """Test when no categories match"""
        page_cats = ['スポーツ', '野球']
        target_cats = ['技術', 'プログラミング']
        assert matches_target_categories(page_cats, target_cats) is False
    
    def test_empty_page_categories(self):
        """Test with empty page categories"""
        page_cats = []
        target_cats = ['技術']
        assert matches_target_categories(page_cats, target_cats) is False
    
    def test_empty_target_categories(self):
        """Test with empty target categories"""
        page_cats = ['技術']
        target_cats = []
        assert matches_target_categories(page_cats, target_cats) is False
    
    def test_multiple_matches(self):
        """Test with multiple matching categories"""
        page_cats = ['技術', 'プログラミング言語', 'コンピュータ']
        target_cats = ['技術', 'プログラミング']
        assert matches_target_categories(page_cats, target_cats) is True


class TestPageContainsTargetCategories:
    """Test high-level page category checking"""
    
    def test_page_with_matching_category(self):
        """Test page containing target categories"""
        page_text = """
        <page>
            <text>Content [[Category:技術]] more content</text>
        </page>
        """
        target_cats = ['技術']
        assert page_contains_target_categories(page_text, target_cats) is True
    
    def test_page_without_matching_category(self):
        """Test page not containing target categories"""
        page_text = """
        <page>
            <text>Content [[Category:スポーツ]] more content</text>
        </page>
        """
        target_cats = ['技術', 'プログラミング']
        assert page_contains_target_categories(page_text, target_cats) is False
    
    def test_page_with_partial_match(self):
        """Test page with partial category match"""
        page_text = """
        <page>
            <text>Content [[Category:プログラミング言語]] more content</text>
        </page>
        """
        target_cats = ['プログラミング']
        assert page_contains_target_categories(page_text, target_cats) is True


class TestPageLineParsing:
    """Test page start/end line detection"""
    
    def test_page_start_line_detection(self):
        """Test detection of page start lines"""
        assert is_page_start_line("  <page>") is True
        assert is_page_start_line("<page>") is True
        assert is_page_start_line("    <page>   ") is True
        assert is_page_start_line("<title>Test</title>") is False
        assert is_page_start_line("</page>") is False
    
    def test_page_end_line_detection(self):
        """Test detection of page end lines"""
        assert is_page_end_line("  </page>") is True
        assert is_page_end_line("</page>") is True
        assert is_page_end_line("    </page>   ") is True
        assert is_page_end_line("<page>") is False
        assert is_page_end_line("<title>Test</title>") is False


class TestIntegrationScenarios:
    """Integration test scenarios with realistic data"""
    
    def test_python_programming_page(self):
        """Test with Python programming page"""
        page_content = """
        <page>
            <title>Python</title>
            <ns>0</ns>
            <id>123</id>
            <text bytes="1000">
                Pythonは汎用プログラミング言語です。
                
                [[Category:プログラミング言語]]
                [[Category:コンピュータ言語]]
                [[Category:技術]]
            </text>
        </page>
        """
        
        # Should match programming-related categories
        assert page_contains_target_categories(page_content, ['プログラミング']) is True
        assert page_contains_target_categories(page_content, ['技術']) is True
        assert page_contains_target_categories(page_content, ['コンピュータ']) is True
        
        # Should not match unrelated categories
        assert page_contains_target_categories(page_content, ['スポーツ']) is False
        assert page_contains_target_categories(page_content, ['音楽']) is False
    
    def test_sports_page(self):
        """Test with sports page"""
        page_content = """
        <page>
            <title>野球</title>
            <ns>0</ns>
            <id>124</id>
            <text bytes="800">
                野球はスポーツの一種です。
                
                [[Category:スポーツ]]
                [[Category:球技]]
                [[Category:野球]]
            </text>
        </page>
        """
        
        # Should match sports-related categories
        assert page_contains_target_categories(page_content, ['スポーツ']) is True
        assert page_contains_target_categories(page_content, ['球技']) is True
        
        # Should not match tech categories
        assert page_contains_target_categories(page_content, ['技術', 'プログラミング']) is False
    
    def test_machine_learning_page(self):
        """Test with machine learning page"""
        page_content = """
        <page>
            <title>機械学習</title>
            <ns>0</ns>
            <id>125</id>
            <text bytes="1200">
                機械学習は人工知能の一分野です。
                
                [[Category:機械学習]]
                [[Category:人工知能]]
                [[Category:コンピュータサイエンス]]
                [[Category:技術]]
            </text>
        </page>
        """
        
        # Should match tech categories
        assert page_contains_target_categories(page_content, ['技術']) is True
        assert page_contains_target_categories(page_content, ['コンピュータ']) is True
        assert page_contains_target_categories(page_content, ['機械学習']) is True
        
        # Multiple category matching
        tech_categories = ['技術', 'プログラミング', 'コンピュータ', 'ソフトウェア']
        assert page_contains_target_categories(page_content, tech_categories) is True
