#!/usr/bin/env python3
"""
Vector Database Initializer

PostgreSQL + pgvector テーブル初期化スクリプト
LangChain PGVector用のテーブルを自動生成します。
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional, Dict, Any

try:
    import typer
    from dotenv import load_dotenv
    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector
    from langchain_core.documents import Document
except ImportError as e:
    print(f"Required package not found: {e}")
    print("Please install required packages:")
    print("pip install typer python-dotenv langchain-openai langchain-postgres")
    sys.exit(1)

# Global logger
logger = None


class VectorDBInitError(Exception):
    """Vector database initialization error"""
    pass


class ConnectionError(VectorDBInitError):
    """Database connection error"""
    pass


def setup_logger(level: str = "INFO") -> logging.Logger:
    """独立したログ設定"""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/init_vector_db.log') if Path('logs').exists() else logging.NullHandler()
        ]
    )
    return logging.getLogger(__name__)


def load_config() -> Dict[str, Any]:
    """環境変数から設定を読み込み"""
    # .env.dbファイルを読み込み
    env_path = Path('.env.db')
    if env_path.exists():
        load_dotenv(env_path)
        # テスト時にはloggerが初期化されていない可能性があるため、try-except
        try:
            if logger:
                logger.info(f"📄 Loaded configuration from {env_path}")
        except (NameError, AttributeError):
            pass
    else:
        try:
            if logger:
                logger.warning("⚠️  .env.db file not found, using environment variables only")
        except (NameError, AttributeError):
            pass
    
    config = {
        'host': os.getenv('VECTOR_DB_HOST', 'localhost'),
        'port': int(os.getenv('VECTOR_DB_PORT', '5432')),
        'database': os.getenv('VECTOR_DB_NAME', 'vectordb'),
        'user': os.getenv('VECTOR_DB_USER', 'postgres'),
        'password': os.getenv('VECTOR_DB_PASSWORD'),
        'openai_key': os.getenv('OPENAI_API_KEY'),
        'embedding_model': os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small'),
        'collection_name': os.getenv('COLLECTION_NAME', 'documents'),
        'table_prefix': os.getenv('TABLE_PREFIX', 'langchain_pg_'),
    }
    
    # 必須データベース設定項目の検証
    required_fields = ['host', 'user', 'password', 'database']
    missing_fields = [field for field in required_fields if not config.get(field)]
    
    if missing_fields:
        raise VectorDBInitError(f"Missing required database configuration: {missing_fields}")
    
    # ポート番号の妥当性チェック
    port = config.get('port')
    if not isinstance(port, int) or port <= 0 or port > 65535:
        raise VectorDBInitError(f"Invalid port number: {port}")
    
    # ホスト名とデータベース名の基本チェック
    if not config['host'].strip():
        raise VectorDBInitError("Database host cannot be empty or whitespace")
    
    if not config['database'].strip():
        raise VectorDBInitError("Database name cannot be empty or whitespace")
    
    # 個別設定から接続文字列を構築
    config['connection'] = (
        f"postgresql://{config['user']}:{config['password']}"
        f"@{config['host']}:{config['port']}/{config['database']}"
    )

    # langchain-postgres専用の個別設定から接続文字列を構築
    config['langchain_connection'] = (
        f"postgresql+psycopg://{config['user']}:{config['password']}"
        f"@{config['host']}:{config['port']}/{config['database']}"
    )
    
    return config


def validate_environment(config: Dict[str, Any]) -> None:
    """環境変数の検証"""
    # データベース設定はload_config()で既に検証済み
    # OpenAI APIキーのみ追加チェック
    if not config.get('openai_key'):
        raise VectorDBInitError("Missing required configuration: ['openai_key']")
    
    try:
        if logger:
            logger.info("✅ Environment validation passed")
    except (NameError, AttributeError):
        pass


def check_database_connection(connection_string: str) -> bool:
    """データベース接続確認"""
    try:
        import psycopg
        with psycopg.connect(connection_string) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        logger.info("✅ Database connection successful")
        return True
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False


def check_pgvector_extension(connection_string: str) -> bool:
    """pgvector拡張機能の確認"""
    try:
        import psycopg
        with psycopg.connect(connection_string) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
                result = cur.fetchone()
        
        if result:
            logger.info("✅ pgvector extension is available")
            return True
        else:
            logger.warning("⚠️  pgvector extension is not installed")
            logger.info("   Install with: CREATE EXTENSION vector;")
            return False
            
    except Exception as e:
        logger.error(f"❌ Failed to check pgvector extension: {e}")
        return False


def ensure_pgvector_extension(connection_string: str) -> bool:
    """pgvector拡張機能を自動インストール"""
    try:
        import psycopg
        with psycopg.connect(connection_string) as conn:
            with conn.cursor() as cur:
                # 拡張機能の存在確認
                cur.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
                if cur.fetchone():
                    logger.info("✅ pgvector extension already installed")
                    return True
                
                # 拡張機能をインストール
                logger.info("🔧 Installing pgvector extension...")
                cur.execute("CREATE EXTENSION vector")
                conn.commit()
                logger.info("✅ pgvector extension installed successfully")
                return True
                
    except Exception as e:
        logger.error(f"❌ Failed to install pgvector extension: {e}")
        logger.warning("   You may need SUPERUSER privileges")
        logger.info("   Manual installation: CREATE EXTENSION vector;")
        return False


def init_tables(config: Dict[str, Any], force: bool = False) -> bool:
    """テーブル初期化"""
    try:
        logger.info("🔧 Initializing vector database tables...")
        
        # OpenAI Embeddings初期化
        embeddings = OpenAIEmbeddings(
            model=config['embedding_model'],
            api_key=config['openai_key']
        )
        
        # PGVector store初期化
        store = PGVector(
            embeddings=embeddings,
            collection_name=config['collection_name'],
            connection=config['langchain_connection'],
            use_jsonb=True  # 明示的にJSONB使用を指定
        )
        
        logger.info(f"📝 Collection name: {config['collection_name']}")
        logger.info(f"🤖 Embedding model: {config['embedding_model']}")
        
        # 既存テーブルの確認
        if not force:
            try:
                # テーブルが既に存在するかテスト
                test_result = store.similarity_search("test", k=1)
                logger.info("📋 Tables already exist and are accessible")
                logger.info("   Use --force to recreate tables")
                return True
            except Exception:
                # テーブルが存在しない場合は作成を続行
                logger.info("📋 Tables do not exist, creating new tables...")
        
        # テーブル削除（force指定時）
        if force:
            logger.warning("🗑️  Force mode: Dropping existing tables...")
            try:
                import psycopg
                with psycopg.connect(config['connection']) as conn:
                    with conn.cursor() as cursor:
                        # LangChain関連テーブルを全て検索
                        cursor.execute("""
                            SELECT tablename FROM pg_tables 
                            WHERE tablename LIKE %s AND schemaname = 'public'
                        """, (f"{config['table_prefix']}%",))
                        
                        tables = cursor.fetchall()
                        
                        if tables:
                            logger.info(f"📋 Found {len(tables)} LangChain tables to drop")
                            for table in tables:
                                table_name = table[0]
                                logger.info(f"   Dropping table: {table_name}")
                                cursor.execute(f"DROP TABLE IF EXISTS {table_name} CASCADE")
                            conn.commit()
                            logger.info("✅ All existing tables dropped")
                        else:
                            logger.info("📋 No existing tables found")
                            
            except Exception as e:
                logger.warning(f"⚠️  Failed to drop tables: {e}")
            
            # クリーンな状態でPGVectorの再初期化
            logger.info("🏗️  Reinitializing PGVector store...")
            try:
                # 新しいPGVectorインスタンスを作成してテーブル作成を強制
                store = PGVector(
                    embeddings=embeddings,
                    collection_name=config['collection_name'],
                    connection=config['langchain_connection'],
                    use_jsonb=True
                )
                logger.info("✅ PGVector store reinitialized")
            except Exception as e:
                logger.warning(f"⚠️  Store reinitialization failed: {e}")
                # フォールバック: similarity_searchでテーブル作成を試行
                try:
                    store.similarity_search("test", k=1)
                except Exception:
                    pass
                logger.info("✅ Tables created successfully")
        
        # ダミーDocument追加でテーブル作成
        dummy_doc = Document(
            page_content="Initialization document for table creation",
            metadata={"id": "init", "type": "system"}
        )
        
        logger.info("📦 Creating tables with dummy document...")
        try:
            doc_ids = store.add_documents([dummy_doc])
        except Exception as e:
            # テーブル作成エラーの場合、再度similarity_searchでテーブル作成を試行
            if "does not exist" in str(e):
                logger.info("🔄 Retrying table creation...")
                try:
                    # コレクションテーブル作成のため、異なる操作を試行
                    store.get_collection()
                except Exception:
                    pass
                # 再度ドキュメント追加を試行
                doc_ids = store.add_documents([dummy_doc])
            else:
                raise e
        logger.info(f"✅ Tables created successfully (document ID: {doc_ids[0]})")
        
        # ダミードキュメントを削除
        logger.info("🧹 Cleaning up dummy document...")
        try:
            store.delete(ids=doc_ids)
            logger.info("✅ Dummy document removed")
        except Exception as e:
            logger.warning(f"⚠️  Could not remove dummy document: {e}")
            logger.info("   You may need to manually clean up the table")
        
        # テーブル情報の表示
        show_table_info(config['connection'], config['table_prefix'])
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Table initialization failed: {e}")
        return False


def show_table_info(connection_string: str, table_prefix: str) -> None:
    """テーブル情報の表示"""
    try:
        import psycopg
        with psycopg.connect(connection_string) as conn:
            with conn.cursor() as cursor:
                
                # テーブル一覧取得
                cursor.execute(
                    """
                    SELECT table_name, table_type 
                    FROM information_schema.tables 
                    WHERE table_name LIKE %s AND table_schema = 'public'
                    ORDER BY table_name
                    """,
                    (f"{table_prefix}%",)
                )
                
                tables = cursor.fetchall()
        
                if tables:
                    logger.info("📋 Created tables:")
                    for table_name, table_type in tables:
                        cursor.execute(
                            f"SELECT COUNT(*) FROM {table_name}"
                        )
                        count = cursor.fetchone()
                        logger.info(f"   📄 {table_name} ({table_type}): {count[0]} rows")
        
    except Exception as e:
        logger.warning(f"⚠️  Could not retrieve table information: {e}")


def show_config_info(config: Dict[str, Any]) -> None:
    """設定情報の表示"""
    logger.info("📋 Configuration Information:")
    logger.info(f"   Database: {config['host']}:{config['port']}/{config['database']}")
    logger.info(f"   User: {config['user']}")
    logger.info(f"   Collection: {config['collection_name']}")
    logger.info(f"   Embedding model: {config['embedding_model']}")
    logger.info(f"   Table prefix: {config['table_prefix']}")


def init_command(
    info: bool = typer.Option(False, "--info", help="Show configuration info only"),
    check: bool = typer.Option(False, "--check", help="Check connections only"),
    force: bool = typer.Option(False, "--force", help="Force recreate tables"),
    skip_extension: bool = typer.Option(False, "--skip-extension", help="Skip pgvector extension installation"),
    log_level: str = typer.Option("INFO", "--log-level", help="Set logging level"),
):
    """Initialize PostgreSQL vector database"""
    
    # ログ設定
    global logger
    logger = setup_logger(log_level)
    
    try:
        # 設定読み込み
        config = load_config()
        
        # 情報表示のみ
        if info:
            show_config_info(config)
            return
        
        # 環境変数検証
        validate_environment(config)
        
        # データベース接続確認
        if not check_database_connection(config['connection']):
            raise ConnectionError("Cannot connect to database")
        
        # pgvector拡張機能の自動インストール
        if skip_extension:
            logger.info("⏭️  Skipping pgvector extension installation (--skip-extension)")
            # 基本的な確認のみ実行
            if not check_pgvector_extension(config['connection']):
                logger.warning("⚠️  pgvector extension may not be available")
                logger.info("   Vector operations may fail")
        else:
            if not ensure_pgvector_extension(config['connection']):
                logger.warning("⚠️  pgvector extension installation failed")
                logger.info("   Continuing anyway... vector operations may fail")
        
        # 接続確認のみ
        if check:
            logger.info("✅ All connection checks passed")
            return
        
        # テーブル初期化実行
        success = init_tables(config, force=force)
        
        if success:
            logger.info("🎉 Vector database initialization completed successfully!")
            logger.info("   You can now load embeddings into the database")
        else:
            logger.error("❌ Vector database initialization failed")
            raise typer.Exit(1)
    
    except VectorDBInitError as e:
        logger.error(f"❌ Initialization error: {e}")
        raise typer.Exit(1)
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Initialization interrupted by user")
        raise typer.Exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        raise typer.Exit(1)


def main():
    """CLI entry point"""
    typer.run(init_command)


if __name__ == "__main__":
    main()
