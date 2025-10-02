#!/usr/bin/env python3
"""
Embedding Generator

OpenAI APIを使用してチャンクされたテキストの埋め込みベクトルを生成します。
JSONLファイルから読み込み、埋め込みベクトル付きJSONLファイルを出力します。
"""

import os
import sys
import json
import uuid
import glob
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

try:
    import typer
    from dotenv import load_dotenv
    from langchain_openai import OpenAIEmbeddings
except ImportError as e:
    print(f"Required package not found: {e}")
    print("Please install required packages:")
    print("pip install typer python-dotenv langchain-openai")
    sys.exit(1)

# Global logger
logger = None


class EmbeddingGenerationError(Exception):
    """Embedding generation error"""
    pass


def setup_logger(level: str = "INFO") -> logging.Logger:
    """独立したログ設定"""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/generate_embeddings.log') if Path('logs').exists() else logging.NullHandler()
        ]
    )
    
    # 外部ライブラリのログを抑制（HTTPリクエストログを非表示）
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    
    return logging.getLogger(__name__)


def load_config() -> Dict[str, Any]:
    """埋め込み生成に必要な設定のみ読み込み"""
    # .env.dbファイルを読み込み
    env_path = Path('.env.db')
    if env_path.exists():
        load_dotenv(env_path)
        if logger:
            logger.info(f"📄 Loaded configuration from {env_path}")
    else:
        if logger:
            logger.warning("⚠️  .env.db file not found, using environment variables only")
    
    config = {
        # OpenAI API設定（必須）
        'openai_key': os.getenv('OPENAI_API_KEY'),
        'embedding_model': os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small'),
        
        # collection_id設定（オプション）
        'collection_id': os.getenv('COLLECTION_ID'),
        
        # 処理設定
        'batch_size': int(os.getenv('BATCH_SIZE', '50')),
        'max_file_workers': int(os.getenv('MAX_FILE_WORKERS', '2')),
        'max_chunk_workers': int(os.getenv('MAX_CHUNK_WORKERS', '8')),
        
        # API待機時間設定
        'api_wait_time': float(os.getenv('API_WAIT_TIME', '0.1'))
    }
    
    # OpenAI APIキーのみ必須チェック
    if not config.get('openai_key'):
        raise EmbeddingGenerationError("Missing required configuration: OPENAI_API_KEY")
    
    return config


def get_collection_id(cli_collection_id: Optional[str] = None) -> str:
    """collection_idを取得（DB接続なし）"""
    
    # 1. CLIオプション（最優先）
    if cli_collection_id:
        return cli_collection_id
    
    # 2. 環境変数
    env_collection_id = os.getenv('COLLECTION_ID')
    if env_collection_id:
        return env_collection_id
    
    # 3. エラー
    raise EmbeddingGenerationError(
        "collection_id must be specified via --collection-id option or COLLECTION_ID environment variable"
    )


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


def generate_output_filename(input_path: str, output_dir: str) -> str:
    """入力ファイル名から出力ファイル名を生成"""
    input_file = Path(input_path)
    
    # "AA_wiki_00_chunks.jsonl" → "AA_wiki_00_embedded.jsonl"
    base_name = input_file.stem  # "AA_wiki_00_chunks"
    
    if base_name.endswith('_chunks'):
        output_name = base_name.replace('_chunks', '_embedded')
    else:
        output_name = f"{base_name}_embedded"
    
    return str(Path(output_dir) / f"{output_name}.jsonl")


def count_lines(file_path: str) -> int:
    """ファイルの行数をカウント"""
    with open(file_path, 'r') as f:
        return sum(1 for _ in f)


def process_chunk_batch(
    batch: List[Tuple[int, dict]], 
    embeddings: OpenAIEmbeddings,
    collection_id: str,
    batch_idx: int,
    api_wait_time: float = 0.1
) -> List[dict]:
    """1つのバッチ（複数チャンク）を処理するスレッド"""
    
    try:
        # バッチ内の全テキストを抽出
        texts = []
        chunk_metadata = []
        
        for line_num, chunk_data in batch:
            texts.append(chunk_data['chunked_text'])
            chunk_metadata.append((line_num, chunk_data))
        
        # 一括で埋め込みベクトル生成（1回のAPI呼び出し）
        embedding_vectors = embeddings.embed_documents(texts)
        
        # API呼び出し後の待機時間
        time.sleep(api_wait_time)
        
        # 結果データ構築
        results = []
        for i, (line_num, chunk_data) in enumerate(chunk_metadata):
            # UUID生成
            record_id = str(uuid.uuid4())
            
            result = {
                "record_id": record_id,
                "collection_id": collection_id,
                "embedding": embedding_vectors[i],
                "document": chunk_data['chunked_text'],
                "metadata": {
                    "id": chunk_data['id'],
                    "revid": chunk_data['revid'],
                    "url": chunk_data['url'],
                    "title": chunk_data['title']
                }
            }
            results.append(result)
        
        logger.debug(f"✅ Batch {batch_idx}: {len(results)} chunks processed in 1 API call")
        return results
        
    except Exception as e:
        logger.error(f"❌ Batch processing error (batch {batch_idx}): {e}")
        raise  # エラーで即座に停止


def prepare_file_processing(input_path: str, output_dir: str, config: dict, skip_existing: bool) -> tuple:
    """ファイル処理の事前準備"""
    output_path = generate_output_filename(input_path, output_dir)
    
    # 既存ファイルのスキップ判定
    if skip_existing and Path(output_path).exists():
        logger.info(f"⏭️  Skipping existing file: {Path(input_path).name}")
        return None, None
    
    # OpenAI Embeddings初期化
    embeddings = OpenAIEmbeddings(
        model=config['embedding_model'],
        api_key=config['openai_key']
    )
    
    return output_path, embeddings


def read_and_batch_chunks(input_path: str, batch_size: int) -> List[List[Tuple[int, dict]]]:
    """ファイルを読み込んでバッチに分割"""
    chunk_batches = []
    current_batch = []
    
    with open(input_path, 'r') as infile:
        for line_num, line in enumerate(infile, 1):
            try:
                chunk_data = json.loads(line)
                current_batch.append((line_num, chunk_data))
                
                if len(current_batch) >= batch_size:
                    chunk_batches.append(current_batch)
                    current_batch = []
                    
            except json.JSONDecodeError as e:
                logger.error(f"❌ Invalid JSON at {input_path}:{line_num}: {e}")
                raise
    
    # 残りのバッチ
    if current_batch:
        chunk_batches.append(current_batch)
    
    return chunk_batches


def execute_parallel_batches_streaming(
    chunk_batches: List[List[Tuple[int, dict]]], 
    embeddings: OpenAIEmbeddings, 
    collection_id: str, 
    max_chunk_workers: int,
    output_file,
    input_path: str,
    api_wait_time: float = 0.1
) -> int:
    """バッチの並列処理実行（ストリーミング出力）"""
    logger.info(f"📊 Processing {len(chunk_batches)} batches with {max_chunk_workers} workers")
    
    processed_count = 0
    total_chunks = sum(len(batch) for batch in chunk_batches)
    
    with ThreadPoolExecutor(max_workers=max_chunk_workers) as thread_executor:
        # バッチ投入
        batch_futures = []
        for batch_idx, batch in enumerate(chunk_batches):
            future = thread_executor.submit(
                process_chunk_batch,
                batch,
                embeddings,
                collection_id,
                batch_idx,
                api_wait_time
            )
            batch_futures.append((batch_idx, future))
        
        # 完了順に結果をストリーミング出力
        for batch_idx, future in batch_futures:
            try:
                batch_results = future.result()
                
                # 即座にファイル書き込み
                for result in batch_results:
                    output_file.write(json.dumps(result, ensure_ascii=False) + '\n')
                    processed_count += 1
                
                # 定期的にバッファフラッシュ
                output_file.flush()
                
                # 進捗ログ（1000チャンクごと）
                if processed_count % 1000 == 0 or processed_count == total_chunks:
                    progress = processed_count / total_chunks * 100
                    logger.info(f"📊 {Path(input_path).name}: {processed_count}/{total_chunks} ({progress:.1f}%)")
                    
            except Exception as e:
                logger.error(f"❌ Batch {batch_idx} processing error: {e}")
                raise
        
        return processed_count


# write_results_to_file関数は不要になりました（ストリーミング出力に統合）


def process_file_batches(input_path: str, output_path: str, embeddings: OpenAIEmbeddings, collection_id: str, max_chunk_workers: int, batch_size: int, api_wait_time: float = 0.1) -> int:
    """ファイルのバッチ処理メイン関数（ストリーミング出力）"""
    
    # 1. バッチ作成
    chunk_batches = read_and_batch_chunks(input_path, batch_size)
    
    # 2. ストリーミング出力で並列処理実行
    with open(output_path, 'w') as output_file:
        processed_count = execute_parallel_batches_streaming(
            chunk_batches, 
            embeddings, 
            collection_id, 
            max_chunk_workers,
            output_file,
            input_path,
            api_wait_time
        )
    
    return processed_count


def cleanup_failed_output(output_path: str):
    """失敗時の出力ファイル削除"""
    if Path(output_path).exists():
        Path(output_path).unlink()
        logger.info(f"🧹 Cleaned up failed output: {Path(output_path).name}")


def process_single_file_worker(
    input_path: str,
    output_dir: str, 
    config: dict,
    collection_id: str,
    max_chunk_workers: int,
    batch_size: int,
    skip_existing: bool = False
) -> dict:
    """1つのファイルを処理する独立プロセス"""
    
    # 1. 事前準備
    output_path, embeddings = prepare_file_processing(input_path, output_dir, config, skip_existing)
    if not output_path:  # スキップの場合
        return {
            'file': input_path,
            'processed': 0,
            'skipped': True
        }
    
    # 2. ファイル処理開始
    total_chunks = count_lines(input_path)
    logger.info(f"📁 Starting {Path(input_path).name}: {total_chunks} chunks")
    start_time = time.time()
    
    try:
        # 3. バッチ作成とメイン処理
        processed_count = process_file_batches(
            input_path, output_path, embeddings, collection_id, 
            max_chunk_workers, batch_size, config['api_wait_time']
        )
        
        # 4. 完了処理
        elapsed = time.time() - start_time
        logger.info(f"✅ Completed {Path(input_path).name}: {processed_count} chunks in {elapsed/60:.1f}min")
        
        return {
            'file': input_path,
            'processed': processed_count,
            'skipped': False,
            'elapsed': elapsed
        }
        
    except Exception as e:
        cleanup_failed_output(output_path)
        raise


def generate_command(
    collection_id: Optional[str] = typer.Option(None, "--collection-id", help="Collection UUID (optional if set in .env.db)"),
    data_dir: str = typer.Option("/app/data/chunked", "--data-dir", help="Input directory"),
    output_dir: str = typer.Option("/app/data/embedded", "--output-dir", help="Output directory"),
    file: Optional[str] = typer.Option(None, "--file", help="Process specific file only"),
    batch_size: int = typer.Option(50, "--batch-size", help="API batch size"),
    max_file_workers: int = typer.Option(2, "--max-file-workers", help="File parallel workers"),
    max_chunk_workers: int = typer.Option(8, "--max-chunk-workers", help="Chunk parallel workers"),
    skip_existing: bool = typer.Option(False, "--skip-existing", help="Skip existing output files"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be processed"),
    log_level: str = typer.Option("INFO", "--log-level", help="Set logging level"),
):
    """Generate embeddings for chunked text using OpenAI API"""
    
    # ログ設定
    global logger
    logger = setup_logger(log_level)
    
    try:
        # 設定読み込み
        config = load_config()
        
        # collection_id取得
        final_collection_id = get_collection_id(collection_id)
        
        # 出力ディレクトリ作成
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # 処理対象ファイル取得
        target_files = get_target_files(data_dir, file)
        
        logger.info("🚀 Starting embedding generation...")
        logger.info(f"📁 Target files: {len(target_files)} files")
        logger.info(f"📝 Collection ID: {final_collection_id}")
        logger.info(f"🤖 Embedding model: {config['embedding_model']}")
        logger.info(f"⚙️  Config: {max_file_workers} file workers, {max_chunk_workers} chunk workers, batch size {batch_size}, API wait time {config['api_wait_time']}")
        
        if dry_run:
            logger.info("🔍 Dry run mode - showing what would be processed:")
            for file_path in target_files:
                output_path = generate_output_filename(file_path, output_dir)
                chunk_count = count_lines(file_path)
                logger.info(f"   📄 {Path(file_path).name} ({chunk_count} chunks) → {Path(output_path).name}")
            return
        
        # 処理開始
        total_start_time = time.time()
        total_processed = 0
        
        # ファイル並列処理
        with ProcessPoolExecutor(max_workers=max_file_workers) as executor:
            futures = []
            for file_path in target_files:
                future = executor.submit(
                    process_single_file_worker,
                    file_path,
                    output_dir,
                    config,
                    final_collection_id,
                    max_chunk_workers,
                    batch_size,
                    skip_existing
                )
                futures.append((file_path, future))
            
            # 結果収集
            for file_path, future in futures:
                try:
                    result = future.result()
                    if result['skipped']:
                        logger.info(f"⏭️  Skipped: {Path(file_path).name}")
                    else:
                        total_processed += result['processed']
                        logger.info(f"✅ {Path(file_path).name}: {result['processed']} chunks completed")
                except Exception as e:
                    logger.error(f"❌ Failed: {Path(file_path).name} - {e}")
                    raise  # エラーで全体停止
        
        # 最終統計
        total_elapsed = time.time() - total_start_time
        logger.info(f"🎉 All completed: {total_processed} chunks in {total_elapsed/60:.1f} minutes")
        logger.info(f"📊 Average rate: {total_processed/(total_elapsed/60):.1f} chunks/minute")
        
    except EmbeddingGenerationError as e:
        logger.error(f"❌ Generation error: {e}")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Generation interrupted by user")
        raise typer.Exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        raise typer.Exit(1)


def main():
    """CLI entry point"""
    typer.run(generate_command)


if __name__ == "__main__":
    main()
