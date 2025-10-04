#!/usr/bin/env python3
"""
Simple Embedding Search CLI

埋め込みベクトル検索の簡易CLIツール
質問文から類似度の高い記事を検索して表示します。
"""

import os
import sys
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

try:
    import typer
    import psycopg
    from dotenv import load_dotenv
    from langchain_openai import OpenAIEmbeddings
    from src.utils.query_enhancer import enhance_query_with_llm
    from src.utils.search_display import display_query_info
except ImportError as e:
    print(f"Required package not found: {e}")
    print("Please install required packages:")
    print("pip install typer psycopg python-dotenv langchain-openai")
    sys.exit(1)

# Global logger
logger = None


class SearchError(Exception):
    """検索エラー"""
    pass


def setup_logger(level: str = "INFO") -> logging.Logger:
    """独立したログ設定"""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/search_embeddings.log') if Path('logs').exists() else logging.NullHandler()
        ]
    )
    
    # 外部ライブラリのログを抑制
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    
    return logging.getLogger(__name__)


def load_config() -> Dict[str, Any]:
    """設定を.env.dbから読み込み"""
    env_path = Path('.env.db')
    if env_path.exists():
        load_dotenv(env_path)
        if logger:
            logger.info(f"📄 Loaded configuration from {env_path}")
    else:
        if logger:
            logger.warning("⚠️  .env.db file not found, using environment variables only")
    
    config = {
        # OpenAI API設定
        'openai_key': os.getenv('OPENAI_API_KEY'),
        'embedding_model': os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small'),
        
        # Query Enhancement設定
        'enhancement_model': os.getenv('ENHANCEMENT_MODEL', 'gpt-5-mini'),
        'enhancement_temperature': float(os.getenv('ENHANCEMENT_TEMPERATURE', '0.1')),
        
        # RAG回答生成設定
        'rag_model': os.getenv('RAG_MODEL', 'gpt-4o-mini'),
        'rag_temperature': float(os.getenv('RAG_TEMPERATURE', '0.3')),
        'rag_max_tokens': int(os.getenv('RAG_MAX_TOKENS', '2000')),
        
        # PostgreSQL接続設定
        'host': os.getenv('VECTOR_DB_HOST'),
        'port': os.getenv('VECTOR_DB_PORT', '5432'),
        'dbname': os.getenv('VECTOR_DB_NAME'),
        'user': os.getenv('VECTOR_DB_USER'),
        'password': os.getenv('VECTOR_DB_PASSWORD'),
        'table_name': os.getenv('VECTOR_DB_TABLE'),
    }
    
    # 必須設定チェック
    required_keys = ['openai_key', 'host', 'dbname', 'user', 'password', 'table_name']
    for key in required_keys:
        if not config.get(key):
            env_var_name = {
                'openai_key': 'OPENAI_API_KEY',
                'host': 'VECTOR_DB_HOST',
                'dbname': 'VECTOR_DB_NAME',
                'user': 'VECTOR_DB_USER',
                'password': 'VECTOR_DB_PASSWORD',
                'table_name': 'VECTOR_DB_TABLE'
            }.get(key, key.upper())
            raise SearchError(f"Missing required configuration: {env_var_name}")
    
    return config


def validate_threshold(threshold: float) -> float:
    """閾値の妥当性チェック"""
    if not 0.0 <= threshold <= 1.0:
        raise typer.BadParameter("Threshold must be between 0.0 and 1.0")
    return threshold


def generate_query_embedding(query: str, config: Dict[str, Any]) -> List[float]:
    """質問文の埋め込みベクトルを生成"""
    logger.info(f"🤖 Generating embedding for query: \"{query[:50]}...\"")
    
    embeddings = OpenAIEmbeddings(
        model=config['embedding_model'],
        api_key=config['openai_key']
    )
    
    start_time = time.time()
    query_vector = embeddings.embed_query(query)
    elapsed = time.time() - start_time
    
    logger.info(f"✅ Embedding generated in {elapsed:.2f}s (dimension: {len(query_vector)})")
    return query_vector


def search_similar_documents(
    connection, 
    query_vector: List[float], 
    table_name: str, 
    limit: int, 
    threshold: float
) -> List[Tuple[str, str, str, float]]:
    """類似度検索を実行"""
    
    # ベクトルを文字列形式に変換
    vector_str = '[' + ','.join(map(str, query_vector)) + ']'
    
    logger.info(f"🔍 Searching with threshold >= {threshold:.2f}, limit = {limit}")
    
    with connection.cursor() as cursor:
        start_time = time.time()
        
        cursor.execute(f"""
            SELECT 
                document,
                cmetadata->>'title' as title,
                cmetadata->>'url' as url,
                1 - (embedding <=> %s::vector) as similarity_score
            FROM {table_name}
            WHERE 1 - (embedding <=> %s::vector) >= %s
            ORDER BY embedding <=> %s::vector
            LIMIT %s
        """, (vector_str, vector_str, threshold, vector_str, limit))
        
        results = cursor.fetchall()
        elapsed = time.time() - start_time
        
        logger.info(f"📊 Found {len(results)} results in {elapsed:.2f}s")
        return results


def display_results(
    query: str, 
    results: List[Tuple[str, str, str, float]], 
    threshold: float, 
    preview_length: int
):
    """検索結果を整形表示"""
    
    print(f"\n🔍 Search Query: \"{query}\"")
    print(f"📊 Similarity Threshold: >= {threshold:.2f}")
    print(f"📋 Search Results: {len(results)} items\n")
    
    if not results:
        print("⚠️  No articles found with similarity above the specified threshold.")
        print("💡 Try lowering the threshold with --threshold option.")
        return
    
    for i, (document, title, url, similarity) in enumerate(results, 1):
        # 類似度に応じた絵文字表示
        if similarity >= 0.8:
            score_icon = "🔥"  # 非常に関連性が高い
        elif similarity >= 0.7:
            score_icon = "⭐"  # 関連性が高い
        else:
            score_icon = "📝"  # 関連性がある
        
        print(f"[{i}] {score_icon} Similarity: {similarity:.3f}")
        print(f"📄 Title: {title}")
        print(f"🔗 URL: {url}")
        
        # 記事内容のプレビュー
        preview = document[:preview_length] if document else ""
        if len(document) > preview_length:
            preview += "..."
        print(f"📝 Content: {preview}")
        print("-" * 80)


def search_command(
    query: str = typer.Argument(..., help="Search query (Japanese and English supported). Use quotes for multi-word queries."),
    limit: int = typer.Option(5, "--limit", "-l", help="Number of results to display"),
    threshold: float = typer.Option(
        0.6, 
        "--threshold", "-t", 
        help="Similarity threshold (0.0-1.0)",
        callback=lambda _, value: validate_threshold(value) if value is not None else value
    ),
    preview_length: int = typer.Option(150, "--preview", "-p", help="Preview length of article content"),
    log_level: str = typer.Option("INFO", "--log-level", help="Set logging level"),
    query_enhanced: bool = typer.Option(False, "--query-enhanced", help="Enable LLM-based query enhancement"),
    enhancement_template: str = typer.Option("default", "--template", help="Enhancement template (default, academic, technical)"),
    rag_answer: bool = typer.Option(False, "--rag-answer", help="Enable RAG answer generation"),
    rag_template: str = typer.Option("default", "--rag-template", help="RAG template (default, academic, technical)")
):
    """Embedding Vector Search CLI"""
    
    # ログ設定
    global logger
    logger = setup_logger(log_level)
    
    try:
        # 設定読み込み
        config = load_config()
        
        # クエリ拡張処理
        if query_enhanced:
            enhanced_query = enhance_query_with_llm(query, config, enhancement_template, logger)
            display_query_info(query, enhanced_query, True, config.get('enhancement_model', 'gpt-5-mini'))
            final_query = enhanced_query
        else:
            display_query_info(query, query, False, None)
            final_query = query
        
        # 質問文の埋め込みベクトル生成
        query_vector = generate_query_embedding(final_query, config)
        
        # PostgreSQL接続
        logger.info(f"🗄️  Connecting to database: {config['dbname']} on {config['host']}")
        connection = psycopg.connect(
            host=config['host'],
            port=config['port'],
            dbname=config['dbname'],
            user=config['user'],
            password=config['password']
        )
        
        try:
            # 類似度検索実行
            results = search_similar_documents(
                connection, 
                query_vector, 
                config['table_name'], 
                limit, 
                threshold
            )
            
            # 結果表示
            display_results(final_query, results, threshold, preview_length)
            
            # RAG回答生成（オプション）
            if rag_answer:
                if not results:
                    print("\n⚠️  検索結果がないため、RAG回答を生成できません。")
                else:
                    print(f"\n🤖 RAG回答生成中... (モデル: {config.get('rag_model', 'gpt-4o-mini')})")
                    
                    try:
                        from src.utils.rag_generator import generate_rag_answer
                        rag_response = generate_rag_answer(query, results, config, rag_template, logger)
                        
                        print(f"\n{'='*80}")
                        print("🎯 RAG生成回答")
                        print(f"{'='*80}")
                        print(rag_response)
                        print(f"{'='*80}\n")
                        
                    except Exception as e:
                        logger.error(f"❌ RAG answer generation failed: {e}")
                        print(f"\n❌ RAG回答生成に失敗しました: {e}")
            
        finally:
            connection.close()
            logger.info("🔌 Database connection closed")
        
    except SearchError as e:
        logger.error(f"❌ Configuration error: {e}")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Search interrupted by user")
        raise typer.Exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        raise typer.Exit(1)


def main():
    """CLI entry point"""
    typer.run(search_command)


if __name__ == "__main__":
    main()
