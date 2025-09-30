"""Unit tests for XML stream filtering"""

import pytest
from io import StringIO

from src.utils.xml_stream_filter import filter_xml_lines, FilterStats


class TestFilterXmlLines:
    """Test XML stream filtering functionality"""
    
    def test_filter_single_matching_page(self):
        """Test filtering with single matching page"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <siteinfo>
    <sitename>Wikipedia</sitename>
  </siteinfo>
  <page>
    <title>Python</title>
    <ns>0</ns>
    <text>Pythonは汎用プログラミング言語です。
[[Category:技術]]
[[Category:プログラミング言語]]
</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        stats = filter_xml_lines(input_stream, output_stream, ['技術'])
        
        assert stats.total_pages == 1
        assert stats.matched_pages == 1
        assert stats.excluded_pages == 0
        
        output = output_stream.getvalue()
        assert '<?xml version="1.0" encoding="UTF-8"?>' in output
        assert '<siteinfo>' in output
        assert '<title>Python</title>' in output
        assert '[[Category:技術]]' in output
    
    def test_filter_single_non_matching_page(self):
        """Test filtering with single non-matching page"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <siteinfo>
    <sitename>Wikipedia</sitename>
  </siteinfo>
  <page>
    <title>野球</title>
    <ns>0</ns>
    <text>野球はスポーツの一種です。
[[Category:スポーツ]]
[[Category:球技]]
</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        stats = filter_xml_lines(input_stream, output_stream, ['技術', 'プログラミング'])
        
        assert stats.total_pages == 1
        assert stats.matched_pages == 0
        assert stats.excluded_pages == 1
        
        output = output_stream.getvalue()
        # ヘッダーとsiteinfoは保持される
        assert '<?xml version="1.0" encoding="UTF-8"?>' in output
        assert '<siteinfo>' in output
        # ページ内容は除外される
        assert '<title>野球</title>' not in output
        assert '[[Category:スポーツ]]' not in output
    
    def test_filter_multiple_pages_mixed(self):
        """Test filtering with multiple pages, some matching, some not"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <siteinfo>
    <sitename>Wikipedia</sitename>
  </siteinfo>
  <page>
    <title>Python</title>
    <ns>0</ns>
    <text>[[Category:技術]][[Category:プログラミング言語]]</text>
  </page>
  <page>
    <title>野球</title>
    <ns>0</ns>
    <text>[[Category:スポーツ]][[Category:球技]]</text>
  </page>
  <page>
    <title>機械学習</title>
    <ns>0</ns>
    <text>[[Category:技術]][[Category:人工知能]]</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        stats = filter_xml_lines(input_stream, output_stream, ['技術', 'プログラミング'])
        
        assert stats.total_pages == 3
        assert stats.matched_pages == 2
        assert stats.excluded_pages == 1
        
        output = output_stream.getvalue()
        # マッチしたページが含まれる
        assert '<title>Python</title>' in output
        assert '<title>機械学習</title>' in output
        # マッチしなかったページは除外される
        assert '<title>野球</title>' not in output
    
    def test_filter_with_partial_category_match(self):
        """Test filtering with partial category matching"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <page>
    <title>プログラミング入門</title>
    <text>[[Category:プログラミング言語]][[Category:コンピュータサイエンス]]</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        # 部分一致でマッチするはず
        stats = filter_xml_lines(input_stream, output_stream, ['プログラミング'])
        
        assert stats.total_pages == 1
        assert stats.matched_pages == 1
        assert stats.excluded_pages == 0
        
        output = output_stream.getvalue()
        assert '<title>プログラミング入門</title>' in output
    
    def test_filter_case_insensitive_matching(self):
        """Test case-insensitive category matching"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <page>
    <title>テストページ</title>
    <text>[[Category:技術]]</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        # 大文字小文字を変えてもマッチするはず
        stats = filter_xml_lines(input_stream, output_stream, ['技術'])
        
        assert stats.total_pages == 1
        assert stats.matched_pages == 1
    
    def test_filter_empty_categories_list(self):
        """Test filtering with empty categories list"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <page>
    <title>テストページ</title>
    <text>[[Category:技術]]</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        stats = filter_xml_lines(input_stream, output_stream, [])
        
        assert stats.total_pages == 1
        assert stats.matched_pages == 0
        assert stats.excluded_pages == 1
    
    def test_filter_no_pages(self):
        """Test filtering with no pages in input"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <siteinfo>
    <sitename>Wikipedia</sitename>
  </siteinfo>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        stats = filter_xml_lines(input_stream, output_stream, ['技術'])
        
        assert stats.total_pages == 0
        assert stats.matched_pages == 0
        assert stats.excluded_pages == 0
        
        output = output_stream.getvalue()
        assert '<siteinfo>' in output
    
    def test_filter_page_without_categories(self):
        """Test filtering page that has no categories"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <page>
    <title>カテゴリなしページ</title>
    <text>このページにはカテゴリがありません。</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        stats = filter_xml_lines(input_stream, output_stream, ['技術'])
        
        assert stats.total_pages == 1
        assert stats.matched_pages == 0
        assert stats.excluded_pages == 1
        
        output = output_stream.getvalue()
        assert 'カテゴリなしページ' not in output
    
    def test_filter_preserves_xml_structure(self):
        """Test that XML structure is preserved"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.10/">
  <siteinfo>
    <sitename>Wikipedia</sitename>
    <dbname>jawiki</dbname>
    <namespaces>
      <namespace key="0" case="first-letter" />
    </namespaces>
  </siteinfo>
  <page>
    <title>テスト</title>
    <ns>0</ns>
    <id>123</id>
    <revision>
      <id>456</id>
      <timestamp>2023-01-01T00:00:00Z</timestamp>
      <text>[[Category:技術]]</text>
    </revision>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        stats = filter_xml_lines(input_stream, output_stream, ['技術'])
        
        assert stats.matched_pages == 1
        
        output = output_stream.getvalue()
        # XML構造が保持されている
        assert 'xmlns="http://www.mediawiki.org/xml/export-0.10/"' in output
        assert '<namespaces>' in output
        assert '<revision>' in output
        assert '<timestamp>2023-01-01T00:00:00Z</timestamp>' in output
    
    def test_filter_multiple_categories_in_page(self):
        """Test page with multiple categories"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki>
  <page>
    <title>複数カテゴリページ</title>
    <text>
[[Category:技術]]
[[Category:プログラミング]]
[[Category:コンピュータ]]
[[Category:ソフトウェア]]
</text>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        # いずれかのカテゴリにマッチすればOK
        stats = filter_xml_lines(input_stream, output_stream, ['プログラミング'])
        
        assert stats.total_pages == 1
        assert stats.matched_pages == 1
        assert stats.excluded_pages == 0


class TestFilterStats:
    """Test FilterStats data class"""
    
    def test_filter_stats_initialization(self):
        """Test FilterStats default initialization"""
        stats = FilterStats()
        
        assert stats.total_pages == 0
        assert stats.matched_pages == 0
        assert stats.excluded_pages == 0
    
    def test_filter_stats_with_values(self):
        """Test FilterStats with custom values"""
        stats = FilterStats(total_pages=10, matched_pages=6, excluded_pages=4)
        
        assert stats.total_pages == 10
        assert stats.matched_pages == 6
        assert stats.excluded_pages == 4


class TestIntegrationScenarios:
    """Integration test scenarios with realistic Wikipedia content"""
    
    def test_realistic_wikipedia_dump_structure(self):
        """Test with realistic Wikipedia dump structure"""
        input_data = """<?xml version="1.0" encoding="UTF-8"?>
<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.10/" xml:lang="ja">
  <siteinfo>
    <sitename>Wikipedia</sitename>
    <dbname>jawiki</dbname>
    <base>https://ja.wikipedia.org/wiki/メインページ</base>
    <generator>MediaWiki 1.40.0</generator>
    <case>first-letter</case>
    <namespaces>
      <namespace key="-2" case="first-letter">メディア</namespace>
      <namespace key="0" case="first-letter" />
    </namespaces>
  </siteinfo>
  <page>
    <title>Python</title>
    <ns>0</ns>
    <id>123</id>
    <revision>
      <id>456</id>
      <timestamp>2023-01-01T00:00:00Z</timestamp>
      <contributor>
        <username>TestUser</username>
        <id>789</id>
      </contributor>
      <text bytes="1000" xml:space="preserve">Pythonは汎用プログラミング言語です。

[[Category:プログラミング言語]]
[[Category:コンピュータ言語]]
[[Category:技術]]

関連項目:
* [[Java]]
* [[C++]]
</text>
    </revision>
  </page>
  <page>
    <title>野球</title>
    <ns>0</ns>
    <id>124</id>
    <revision>
      <id>457</id>
      <timestamp>2023-01-01T00:00:00Z</timestamp>
      <contributor>
        <username>TestUser</username>
        <id>789</id>
      </contributor>
      <text bytes="800" xml:space="preserve">野球はスポーツの一種です。

[[Category:スポーツ]]
[[Category:球技]]
[[Category:野球]]
</text>
    </revision>
  </page>
</mediawiki>"""
        
        input_stream = StringIO(input_data)
        output_stream = StringIO()
        
        # 技術関連カテゴリでフィルタリング
        stats = filter_xml_lines(input_stream, output_stream, ['技術', 'プログラミング', 'コンピュータ'])
        
        assert stats.total_pages == 2
        assert stats.matched_pages == 1  # Pythonページのみ
        assert stats.excluded_pages == 1  # 野球ページは除外
        
        output = output_stream.getvalue()
        
        # XML構造が完全に保持されている
        assert 'xmlns="http://www.mediawiki.org/xml/export-0.10/"' in output
        assert '<siteinfo>' in output
        assert '<sitename>Wikipedia</sitename>' in output
        assert '<namespaces>' in output
        
        # Pythonページが含まれている
        assert '<title>Python</title>' in output
        assert '<id>123</id>' in output
        assert 'Pythonは汎用プログラミング言語です。' in output
        assert '[[Category:技術]]' in output
        
        # 野球ページは除外されている
        assert '<title>野球</title>' not in output
        assert '野球はスポーツの一種です。' not in output
        assert '[[Category:スポーツ]]' not in output
