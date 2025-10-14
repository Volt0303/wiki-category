"""
Async vector database connection service using asyncpg

tmp_refのsearch_similar_documents関数を非同期化し、
環境変数対応の検索パラメータを追加
"""
import asyncpg
from typing import Dict, Any, List, Tuple, Optional
from contextlib import asynccontextmanager
from urllib.parse import quote_plus
import logging
import time
from core.exceptions import DatabaseError

logger = logging.getLogger(__name__)


class AsyncVectorDBService:
    """
    pgvector特化の非同期データベースサービス
    tmp_refのロジックを踏襲しつつ非同期化
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.pool: Optional[asyncpg.Pool] = None
        
        # 環境変数から検索パラメータを取得
        self.default_limit = config.get('vector_search_limit', 5)
        self.default_threshold = config.get('vector_search_threshold', 0.4)
        
        logger.info(f"🔧 Vector search defaults: limit={self.default_limit}, threshold={self.default_threshold}")
    
    async def initialize_pool(self, min_size: int = 1, max_size: int = 10):
        """
        接続プール初期化（URL形式）
        tmp_refの接続設定を参考にした非同期版
        """
        try:
            # URLを構築（特殊文字対応）
            user = quote_plus(self.config['vector_db_user'])
            password = quote_plus(self.config['vector_db_password'])
            host = self.config['vector_db_host']
            port = self.config['vector_db_port']
            database = self.config['vector_db_name']
            
            dsn = f"postgresql://{user}:{password}@{host}:{port}/{database}"
            
            # デバッグ用：構築されたDSNを表示（パスワードは隠す）
            #debug_dsn = f"postgresql://{user}:****@{host}:{port}/{database}"
            #logger.info(f"🔗 DSN: {repr(debug_dsn)}")
            
            self.pool = await asyncpg.create_pool(
                dsn=dsn,
                min_size=min_size,
                max_size=max_size,
                command_timeout=240,
                timeout=180
            )
            
            logger.info(f"🗄️ Database pool initialized: {database} on {host}")
            logger.info(f"📊 Pool config: min_size={min_size}, max_size={max_size}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize database pool: {e}")
            raise DatabaseError(f"Failed to initialize database pool: {e}")
    
    @asynccontextmanager
    async def get_connection(self):
        """接続プールから接続取得"""
        if not self.pool:
            raise DatabaseError("Database pool not initialized. Call initialize_pool() first.")
        
        try:
            async with self.pool.acquire() as connection:
                yield connection
        except Exception as e:
            logger.error(f"❌ Failed to acquire database connection: {e}")
            logger.error(f"❌ Exception type: {type(e).__name__}")
            logger.error(f"❌ Exception args: {e.args}")
            raise DatabaseError(f"Failed to acquire database connection: {e}")
    
    async def search_similar_documents(
        self, 
        query_vector: List[float], 
        limit: Optional[int] = None,
        threshold: Optional[float] = None
    ) -> List[Tuple[str, str, str, float]]:
        """
        ベクトル検索実行
        tmp_refのsearch_similar_documents関数を非同期化し、環境変数対応
        
        Args:
            query_vector: クエリのベクトル表現
            limit: 取得件数（Noneの場合は環境変数の値を使用）
            threshold: 類似度閾値（Noneの場合は環境変数の値を使用）
        
        Returns:
            List[Tuple[str, str, str, float]]: (document, title, url, similarity_score)
        """
        # デフォルト値の適用
        actual_limit = limit if limit is not None else self.default_limit
        actual_threshold = threshold if threshold is not None else self.default_threshold
        
        # バリデーション
        if not 1 <= actual_limit <= 20:
            logger.warning(f"⚠️ Invalid limit {actual_limit}, using default {self.default_limit}")
            actual_limit = self.default_limit
        
        if not 0.0 <= actual_threshold <= 1.0:
            logger.warning(f"⚠️ Invalid threshold {actual_threshold}, using default {self.default_threshold}")
            actual_threshold = self.default_threshold
        
        # ベクトルを文字列形式に変換（tmp_refと同様）
        vector_str = '[' + ','.join(map(str, query_vector)) + ']'
        table_name = self.config['vector_db_table']
        
        logger.info(f"🔍 Vector search: limit={actual_limit}, threshold={actual_threshold}")
        
        try:
            async with self.get_connection() as conn:
                start_time = time.time()
                
                # tmp_refと同じクエリ構造を使用
                results = await conn.fetch("""
                    SELECT 
                        document,
                        cmetadata->>'title' as title,
                        cmetadata->>'url' as url,
                        1 - (embedding <=> $1::vector) as similarity_score
                    FROM """ + table_name + """
                    WHERE 1 - (embedding <=> $1::vector) >= $2
                    ORDER BY embedding <=> $1::vector
                    LIMIT $3
                """, vector_str, actual_threshold, actual_limit)
                
                elapsed = time.time() - start_time
                logger.info(f"📊 Found {len(results)} results in {elapsed:.2f}s")
                
                return [(r['document'], r['title'], r['url'], r['similarity_score']) 
                       for r in results]
                
        except Exception as e:
            logger.error(f"❌ Vector search failed: {e}")
            raise DatabaseError(f"Vector search failed: {e}")
    
    async def test_connection(self) -> bool:
        """
        データベース接続テスト
        """
        try:
            async with self.get_connection() as conn:
                result = await conn.fetchval("SELECT 1")
                if result == 1:
                    logger.info("✅ Database connection test successful")
                    return True
                else:
                    logger.error("❌ Database connection test failed: unexpected result")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Database connection test failed: {e}")
            return False
    
    async def check_table_exists(self) -> bool:
        """
        テーブル存在確認
        """
        try:
            table_name = self.config['vector_db_table']
            
            async with self.get_connection() as conn:
                result = await conn.fetchval("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = $1
                    )
                """, table_name)
                
                if result:
                    logger.info(f"✅ Table '{table_name}' exists")
                else:
                    logger.warning(f"⚠️ Table '{table_name}' does not exist")
                
                return result
                
        except Exception as e:
            logger.error(f"❌ Failed to check table existence: {e}")
            return False
    
    async def get_table_stats(self) -> Optional[Dict[str, Any]]:
        """
        テーブル統計情報取得
        """
        try:
            table_name = self.config['vector_db_table']
            
            async with self.get_connection() as conn:
                # レコード数取得
                count = await conn.fetchval(f"SELECT COUNT(*) FROM {table_name}")
                
                # サンプルレコード取得
                sample = await conn.fetchrow(f"""
                    SELECT 
                        cmetadata->>'title' as title,
                        cmetadata->>'url' as url,
                        LENGTH(document) as doc_length
                    FROM {table_name} 
                    LIMIT 1
                """)
                
                stats = {
                    'table_name': table_name,
                    'total_records': count,
                    'sample_title': sample['title'] if sample else None,
                    'sample_url': sample['url'] if sample else None,
                    'sample_doc_length': sample['doc_length'] if sample else None
                }
                
                logger.info(f"📊 Table stats: {stats}")
                return stats
                
        except Exception as e:
            logger.error(f"❌ Failed to get table stats: {e}")
            return None
    
    async def close(self):
        """接続プールを閉じる"""
        if self.pool:
            await self.pool.close()
            logger.info("🔌 Database connection pool closed")
    
    async def health_check(self) -> Dict[str, Any]:
        """
        ヘルスチェック
        """
        health_status = {
            'database_connected': False,
            'table_exists': False,
            'pool_info': None,
            'table_stats': None
        }
        
        try:
            # 接続テスト
            health_status['database_connected'] = await self.test_connection()
            
            # テーブル存在確認
            health_status['table_exists'] = await self.check_table_exists()
            
            # プール情報
            if self.pool:
                health_status['pool_info'] = {
                    'size': self.pool.get_size(),
                    'min_size': self.pool.get_min_size(),
                    'max_size': self.pool.get_max_size()
                }
            
            # テーブル統計
            if health_status['table_exists']:
                health_status['table_stats'] = await self.get_table_stats()
            
        except Exception as e:
            logger.error(f"❌ Health check failed: {e}")
            health_status['error'] = str(e)
        
        return health_status
