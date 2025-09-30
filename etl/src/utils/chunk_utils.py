"""Chunking utilities for Wikipedia documents using langchain"""

import json
from pathlib import Path
from typing import List, Dict, Any, Tuple
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class ChunkUtils:
    """Wikipedia文書のチャンク化処理ユーティリティ"""
    
    def __init__(self, chunk_config: Dict[str, Any]):
        """
        Args:
            chunk_config (Dict[str, Any]): チャンク設定
                - chunk_size: チャンクサイズ
                - chunk_overlap: オーバーラップサイズ  
                - min_size: 最小チャンクサイズ
        """
        self.config = chunk_config
        self.text_splitter = self._create_text_splitter()
        
    def _create_text_splitter(self) -> RecursiveCharacterTextSplitter:
        """langchain v0.3系のTextSplitterを作成"""
        return RecursiveCharacterTextSplitter(
            chunk_size=self.config['chunk_size'],
            chunk_overlap=self.config['chunk_overlap'],
            length_function=len,
            is_separator_regex=False,
            separators=["\n\n", "\n", "。", ".", " ", ""]
        )
    
    def should_process_document(self, wiki_data: Dict[str, Any]) -> bool:
        """
        文書を処理すべきかチェック（空テキストは除外）
        
        Args:
            wiki_data (Dict[str, Any]): Wikipedia記事データ
            
        Returns:
            bool: 処理すべきかどうか
        """
        text = wiki_data.get('text', '').strip()
        return len(text) > 0
    
    def create_document(self, wiki_data: Dict[str, Any]) -> Document:
        """
        Wikipedia記事データからlangchain Documentを作成
        
        Args:
            wiki_data (Dict[str, Any]): Wikipedia記事データ
            
        Returns:
            Document: langchain Documentオブジェクト
        """
        metadata = {
            'id': wiki_data.get('id', ''),
            'revid': wiki_data.get('revid', ''),
            'url': wiki_data.get('url', ''),
            'title': wiki_data.get('title', '')
        }
        
        return Document(
            page_content=wiki_data.get('text', ''),
            metadata=metadata
        )
    
    def chunk_document(self, wiki_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        単一のWikipedia記事をチャンク化
        
        Args:
            wiki_data (Dict[str, Any]): Wikipedia記事データ
            
        Returns:
            List[Dict[str, Any]]: チャンク化されたデータのリスト
        """
        if not self.should_process_document(wiki_data):
            return []
        
        try:
            # langchain Documentを作成
            document = self.create_document(wiki_data)
            
            # チャンク化実行
            chunks = self.text_splitter.split_documents([document])
            
            # 結果を出力形式に変換
            chunk_data_list = []
            for chunk in chunks:
                # 最小サイズチェック
                if len(chunk.page_content.strip()) < self.config['min_size']:
                    continue
                    
                chunk_data = {
                    'id': chunk.metadata['id'],
                    'revid': chunk.metadata['revid'],
                    'url': chunk.metadata['url'], 
                    'title': chunk.metadata['title'],
                    'chunked_text': chunk.page_content
                }
                chunk_data_list.append(chunk_data)
            
            return chunk_data_list
            
        except Exception as e:
            logger.error(f"Failed to chunk document {wiki_data.get('id', 'unknown')}: {e}")
            return []
    
    def process_file(self, input_path: Path, output_path: Path) -> Tuple[int, int, int, int]:
        """
        1つのJSONLファイルを処理してチャンク化
        
        Args:
            input_path (Path): 入力ファイルパス
            output_path (Path): 出力ファイルパス
            
        Returns:
            Tuple[int, int, int, int]: (総記事数, 処理記事数, スキップ記事数, 総チャンク数)
        """
        logger.info(f"Processing file: {input_path}")
        
        # 出力ディレクトリ作成
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        total_articles = 0
        processed_articles = 0
        skipped_articles = 0
        total_chunks = 0
        error_articles = 0
        
        try:
            with open(input_path, 'r', encoding='utf-8') as input_file, \
                 open(output_path, 'w', encoding='utf-8') as output_file:
                
                for line_num, line in enumerate(input_file, 1):
                    try:
                        line = line.strip()
                        if not line:
                            continue
                            
                        # JSON解析
                        wiki_data = json.loads(line)
                        total_articles += 1
                        
                        # 空テキストチェック
                        if not self.should_process_document(wiki_data):
                            skipped_articles += 1
                            logger.debug(f"Skipped empty text: {wiki_data.get('id', 'unknown')}")
                            continue
                        
                        # チャンク化実行
                        chunks = self.chunk_document(wiki_data)
                        
                        if chunks:
                            processed_articles += 1
                            total_chunks += len(chunks)
                            
                            # 出力ファイルに書き込み
                            for chunk_data in chunks:
                                output_file.write(json.dumps(chunk_data, ensure_ascii=False) + '\n')
                        else:
                            # チャンク化に失敗またはサイズが小さすぎる
                            skipped_articles += 1
                            
                    except json.JSONDecodeError as e:
                        error_articles += 1
                        logger.error(f"JSON decode error at line {line_num}: {e}")
                        continue
                    except Exception as e:
                        error_articles += 1
                        logger.error(f"Error processing line {line_num}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Failed to process file {input_path}: {e}")
            raise
        
        # 統計ログ出力
        logger.info(f"Completed: {input_path.name}")
        logger.info(f"  Total: {total_articles}, Processed: {processed_articles}, "
                   f"Skipped: {skipped_articles}, Errors: {error_articles}, Chunks: {total_chunks}")
        
        if total_chunks > 0:
            logger.info(f"  Output: {output_path}")
        else:
            logger.warning(f"  No chunks generated for {input_path.name}")
            # 空ファイルの場合は削除
            if output_path.exists():
                output_path.unlink()
        
        return total_articles, processed_articles, skipped_articles, total_chunks
    
    def get_statistics_summary(self, results: List[Tuple[int, int, int, int]]) -> Dict[str, int]:
        """
        複数ファイル処理結果の統計サマリー
        
        Args:
            results (List[Tuple[int, int, int, int]]): 各ファイルの処理結果
            
        Returns:
            Dict[str, int]: 統計サマリー
        """
        total_articles = sum(r[0] for r in results)
        total_processed = sum(r[1] for r in results)
        total_skipped = sum(r[2] for r in results)
        total_chunks = sum(r[3] for r in results)
        
        return {
            'total_articles': total_articles,
            'processed_articles': total_processed,
            'skipped_articles': total_skipped,
            'total_chunks': total_chunks,
            'files_processed': len(results)
        }
