#!/usr/bin/env python3
"""
Bulk Load Embeddings

埋め込みベクトルデータをPostgreSQLにバルクロードします。
JSONLファイルから読み込み、ステージングテーブル経由で高速挿入します。
"""

import os
import sys
import json
import glob
import logging
import time
import html
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

try:
    import typer
    import psycopg
    from dotenv import load_dotenv
except ImportError as e:
    print(f"Required package not found: {e}")
    print("Please install required packages:")
    print("pip install typer psycopg python-dotenv")
    sys.exit(1)

# Global logger
logger = None


class BulkLoadError(Exception):
    """Bulk load error"""
    pass


def setup_logger(level: str = "INFO") -> logging.Logger:
    """独立したログ設定"""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/bulk_load_embeddings.log') if Path('logs').exists() else logging.NullHandler()
        ]
    )
    
    return logging.getLogger(__name__)


def load_config() -> Dict[str, Any]:
    """DB接続とテーブル設定を.env.dbから読み込み"""
    env_path = Path('.env.db')
    if env_path.exists():
        load_dotenv(env_path)
        if logger:
            logger.info(f"📄 Loaded configuration from {env_path}")
    else:
        if logger:
            logger.warning("⚠️  .env.db file not found, using environment variables only")
    
    config = {
        # DB接続設定
        'host': os.getenv('VECTOR_DB_HOST'),
        'port': os.getenv('VECTOR_DB_PORT', '5432'),
        'database': os.getenv('VECTOR_DB_NAME'),
        'user': os.getenv('VECTOR_DB_USER'),
        'password': os.getenv('VECTOR_DB_PASSWORD'),
        
        # テーブル設定（必須、デフォルトなし）
        'table_name': os.getenv('VECTOR_DB_TABLE'),
    }
    
    # 必須設定チェック
    required_keys = ['host', 'database', 'user', 'password', 'table_name']
    for key in required_keys:
        if not config.get(key):
            env_var_name = key.upper() if key != 'table_name' else 'VECTOR_DB_TABLE'
            if key == 'database':
                env_var_name = 'VECTOR_DB_NAME'
            raise BulkLoadError(f"Missing required configuration: {env_var_name}")
    
    # URL形式の接続文字列を構築
    config['connection'] = (
        f"postgresql://{config['user']}:{config['password']}"
        f"@{config['host']}:{config['port']}/{config['database']}"
    )
    
    return config


def get_target_files(data_dir: str, target_file: Optional[str] = None) -> List[str]:
    """処理対象ファイル一覧を取得"""
    
    if target_file:
        # 特定ファイルのみ
        file_path = Path(data_dir) / target_file
        if not file_path.exists():
            raise FileNotFoundError(f"Specified file not found: {file_path}")
        return [str(file_path)]
    else:
        # 全JSONLファイル
        files = sorted(glob.glob(f"{data_dir}/*.jsonl"))
        if not files:
            raise FileNotFoundError(f"No JSONL files found in {data_dir}")
        return files


def count_lines(file_path: str) -> int:
    """ファイルの行数をカウント"""
    with open(file_path, 'r') as f:
        return sum(1 for _ in f)

def sanitize_text(text: str) -> str:
    """
    document, metadataのtitleのサニタイズ。
    wikiの性質上どのような特湯文字が入ってくるわからないので、
    バチ処理を様子見しつつ、エラーが出たら新しい処理を追加する。
    """

    # 1. HTMLエンティティを展開
    text = html.unescape(text)

    # 2. 改行・空白正規化
    text = text.replace("\n", " ").replace("\r", " ")
    text = ' '.join(text.split())
    
    # 3. <br> → スペース
    text = text.replace("<br>", " ")

    # 4. 裸の "" だけはスペースに変換
    text = text.replace('""', ' ')
    
    # 5. 裸の " を \" に
    text = re.sub(r'(?<!\\)"', r'\\"', text)

    # 7. LaTeXの矢印類
    text = text.replace("\\uparrow", "↑")
    text = text.replace("\\downarrow", "↓")
    text = text.replace("\\rightleftarrows", "⇌")

    # 8. \math...{...} 系 → 中身だけ残す
    text = re.sub(r'\\math[a-zA-Z]+\{([^}]*)\}', r'\1', text)
    
    # 9. (\ の次が n, r, t, u, ", \, / 以外なら削除する）
    text = re.sub(r'\\(?![nrtu"\\/])', r'\\\\', text)
    
    return text


def bulk_load_file_staging(connection, file_path: str, table_name: str) -> int:
    """ステージング方式での一括ロード（行単位処理）"""
    logger.info(f"📁 Loading {Path(file_path).name}")
    
    start_time = time.time()
    
    with connection.cursor() as cursor:
        try:
            # 1. ステージングテーブル作成
            logger.info("Creating staging table...")
            cursor.execute("CREATE TEMP TABLE staging_raw (data jsonb)")
            
            # 2. 行単位でJSONL処理とストリーミング送信
            logger.info("Starting COPY FROM STDIN...")
            with cursor.copy("COPY staging_raw(data) FROM STDIN") as copy:
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        if line.strip():
                            try:
                                # JSON解析
                                data = json.loads(line)
                                
                                # documentフィールドの改行処理
                                if 'document' in data and isinstance(data['document'], str):
                                    data['document'] = sanitize_text(data['document'])

                                # documentフィールドの改行処理
                                if "metadata" in data and isinstance(data["metadata"], dict):
                                    if "title" in data["metadata"] and isinstance(data["metadata"]["title"], str):
                                        data["metadata"]["title"] = sanitize_text(data["metadata"]["title"])
                                
                                # 処理済みJSONを送信
                                processed_line = json.dumps(data, ensure_ascii=False)
                                
                                # デバッグ用
                                """
                                parsed = json.loads(processed_line)
                                if "TBWA" in data.get("metadata", {}).get("title", ""):
                                    logger.error(f"Before sanitize title: {repr(data['metadata']['title'])}")
                                    logger.error(f"Suspicious title: {parsed['metadata']['title']}")
                                    logger.error(f"Suspicious title repr: {repr(parsed['metadata']['title'])}")
                                if "TBWA" in parsed.get("document", ""):
                                    logger.error(f"After sanitize document: {repr(data['document'])}")
                                    logger.error(f"Before sanitize document: {parsed['document']}")
                                    logger.error(f"Suspicious document: {repr(parsed['document'])}...")
                                """

                                copy.write(processed_line + '\n')
                                
                            except json.JSONDecodeError as e:
                                logger.error(f"Invalid JSON at line: {e}")
                                raise
            
            # 3. ステージングから本テーブルに変換・挿入
            logger.info("COPY completed, starting INSERT...")
            cursor.execute(f"""
                INSERT INTO {table_name} (id, collection_id, embedding, document, cmetadata)
                SELECT
                    data->>'record_id',
                    (data->>'collection_id')::uuid,
                    (data->'embedding')::text::vector,
                    data->>'document',
                    data->'metadata'
                FROM staging_raw
            """)
            
            # 4. 件数取得（本テーブルから）
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]

            # コミット
            logger.info("Committing transaction...")
            connection.commit()

        except Exception as e:
            logger.error(f"❌ Detailed error at step: {e}")
            connection.rollback()  # 明示的にロールバック
            raise
    
    elapsed = time.time() - start_time
    logger.info(f"✅ Completed {Path(file_path).name}: {elapsed:.1f}s")
    return count


def process_files(connection, target_files: List[str], table_name: str):
    """複数ファイルを順次処理"""
    total_processed = 0
    total_start_time = time.time()
    
    for file_path in target_files:
        try:
            processed = bulk_load_file_staging(connection, file_path, table_name)
            total_processed += processed
        except Exception as e:
            logger.error(f"❌ Failed: {Path(file_path).name} - {e}")
            raise  # エラーで即座に停止
    
    total_elapsed = time.time() - total_start_time
    logger.info(f"🎉 All completed: {total_processed:,} records exist in {table_name} : {total_elapsed:.1f}s")


def bulk_load_command(
    data_dir: str = typer.Option("/app/data/embedded", "--data-dir", help="Input directory"),
    file: Optional[str] = typer.Option(None, "--file", help="Process specific file only"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show configuration and files without executing"),
    log_level: str = typer.Option("INFO", "--log-level", help="Set logging level"),
):
    """Bulk load embeddings to PostgreSQL"""
    
    # ログ設定
    global logger
    logger = setup_logger(log_level)
    
    try:
        # 設定読み込み
        config = load_config()
        table_name = config['table_name']
        
        # 対象ファイル取得
        target_files = get_target_files(data_dir, file)
        
        logger.info("🚀 Starting bulk load...")
        logger.info(f"📁 Target files: {len(target_files)} files")
        logger.info(f"📋 Target table: {table_name}")
        
        if dry_run:
            # データベース情報表示
            logger.info("🔍 Dry run mode - showing configuration and files:")
            logger.info(f"   🗄️  Database: {config['database']} on {config['host']}:{config['port']}")
            logger.info(f"   📋 Target table: {table_name}")
            logger.info(f"   📁 Source directory: {data_dir}")
            logger.info(f"   📄 Files to be processed:")
            
            total_records = 0
            for f in target_files:
                record_count = count_lines(f)
                total_records += record_count
                logger.info(f"      • {Path(f).name} ({record_count:,} records)")
            
            logger.info(f"   📊 Total records to load: {total_records:,}")
            logger.info("   💡 Processing method: Line-by-line with newline normalization")
            return
        
        # 実際の処理実行（URL形式の接続文字列を使用）
        connection = psycopg.connect(config['connection'])
        
        try:
            process_files(connection, target_files, table_name)
        finally:
            connection.close()
        
    except BulkLoadError as e:
        logger.error(f"❌ Configuration error: {e}")
        raise typer.Exit(1)
    except FileNotFoundError as e:
        logger.error(f"❌ File error: {e}")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Bulk load interrupted by user")
        raise typer.Exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        raise typer.Exit(1)


def main():
    """CLI entry point"""
    typer.run(bulk_load_command)


if __name__ == "__main__":
    main()
