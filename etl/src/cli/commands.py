"""CLI commands for Wikipedia processor"""

import typer
from pathlib import Path
from typing import Optional
import sys

from ..core.downloader import WikipediaDownloader, DownloadError
from ..core.wiki_filter import WikipediaFilter, FilterError
from ..core.wiki_extractor import WikipediaExtractor, ExtractError
from ..core.wiki_chunker import WikiChunker
from ..utils.config import config
from ..utils.logger import main_logger
from ..utils.file_manager import FileManager

app = typer.Typer()


@app.command("download")
def download_command(
    url: str = typer.Argument(..., help="URL to download"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output filename"),
    force: bool = typer.Option(False, "--force", "-f", help="Force download even if file exists"),
    rate_limit: Optional[str] = typer.Option(None, "--rate-limit", "-r", help="Download rate limit (e.g., 1MB, 500KB)"),
    info_only: bool = typer.Option(False, "--info", help="Show download info without downloading"),
):
    """Download file from specified URL"""
    
    def progress_callback(message: str):
        typer.echo(f"📥 {message}")
    
    try:
        # レート制限の設定
        if rate_limit:
            # 一時的に設定を上書き
            original_rate = config.config['DOWNLOAD_RATE_LIMIT']
            config.config['DOWNLOAD_RATE_LIMIT'] = rate_limit
        
        downloader = WikipediaDownloader()
        
        # URL事前検証
        if not downloader._validate_wikipedia_url(url):
            allowed_domains = config.get('ALLOWED_DOMAINS', 'dumps.wikimedia.org,download.wikimedia.org')
            typer.echo("❌ Invalid URL: Only Wikipedia dump URLs are allowed", err=True)
            typer.echo(f"   Allowed domains: {allowed_domains}", err=True)
            typer.echo(f"   Provided URL: {url}", err=True)
            raise typer.Exit(1)
        
        # 情報表示のみの場合
        if info_only:
            info = downloader.get_download_info(url)
            if info:
                typer.echo("📋 Download Information:")
                typer.echo(f"   URL: {info['url']}")
                typer.echo(f"   Filename: {info['filename']}")
                typer.echo(f"   Output path: {info['output_path']}")
                if info['content_length_formatted']:
                    typer.echo(f"   Size: {info['content_length_formatted']}")
                if info['estimated_time']:
                    typer.echo(f"   Estimated time: {info['estimated_time']}")
                typer.echo(f"   File exists: {'Yes' if info['file_exists'] else 'No'}")
            else:
                typer.echo("❌ Could not get download information", err=True)
                raise typer.Exit(1)
            return
        
        # ダウンロード実行
        output_path = downloader.download(
            url=url,
            output_filename=output,
            force=force,
            progress_callback=progress_callback
        )
        
        typer.echo(f"✅ Download completed: {output_path}")
        
        # ファイル情報表示
        file_manager = FileManager()
        file_info = file_manager.get_file_info(output_path)
        if file_info:
            typer.echo(f"   Size: {file_info['size_formatted']}")
            typer.echo(f"   Modified: {file_info['modified'].strftime('%Y-%m-%d %H:%M:%S')}")
        
    except DownloadError as e:
        typer.echo(f"❌ Download failed: {e}", err=True)
        raise typer.Exit(1)
    except KeyboardInterrupt:
        typer.echo("\n⚠️  Download interrupted by user", err=True)
        raise typer.Exit(1)
    except Exception as e:
        main_logger.error(f"Unexpected error: {e}")
        typer.echo(f"❌ Unexpected error: {e}", err=True)
        raise typer.Exit(1)
    finally:
        # レート制限設定を復元
        if rate_limit:
            config.config['DOWNLOAD_RATE_LIMIT'] = original_rate


@app.command("list-files")
def list_files_command():
    """List downloaded dump files"""
    file_manager = FileManager()
    files = file_manager.list_downloaded_files()
    
    if not files:
        typer.echo("📁 No dump files found in data/raw/")
        return
    
    typer.echo("📁 Downloaded dump files:")
    for file_info in files:
        typer.echo(f"   📄 {file_info['name']}")
        typer.echo(f"      Size: {file_info['size_formatted']}")
        typer.echo(f"      Modified: {file_info['modified'].strftime('%Y-%m-%d %H:%M:%S')}")
        typer.echo(f"      Valid: {'Yes' if file_info.get('is_valid_bz2', True) else 'No'}")
        typer.echo()


@app.command("file-info")
def file_info_command(
    filename: str = typer.Argument(..., help="Filename to check"),
):
    """Show detailed information about a file"""
    file_manager = FileManager()
    file_path = file_manager.get_download_path(filename)
    
    file_info = file_manager.get_file_info(file_path)
    if not file_info:
        typer.echo(f"❌ File not found: {filename}", err=True)
        raise typer.Exit(1)
    
    typer.echo(f"📋 File Information: {filename}")
    typer.echo(f"   Path: {file_info['path']}")
    typer.echo(f"   Size: {file_info['size_formatted']} ({file_info['size']:,} bytes)")
    typer.echo(f"   Modified: {file_info['modified'].strftime('%Y-%m-%d %H:%M:%S')}")
    typer.echo(f"   Readable: {'Yes' if file_info['readable'] else 'No'}")
    
    if 'is_valid_bz2' in file_info:
        typer.echo(f"   Valid bz2: {'Yes' if file_info['is_valid_bz2'] else 'No'}")




@app.command("cleanup")
def cleanup_command(
    partial: bool = typer.Option(True, "--partial/--no-partial", help="Remove partial download files"),
    confirm: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
):
    """Clean up temporary and partial files"""
    if not confirm:
        if not typer.confirm("🧹 Are you sure you want to cleanup files?"):
            typer.echo("Cleanup cancelled")
            return
    
    file_manager = FileManager()
    
    if partial:
        typer.echo("🧹 Cleaning up partial download files...")
        file_manager.cleanup_partial_files()
    
    typer.echo("✅ Cleanup completed")


@app.command("config")
def config_command(
    show: bool = typer.Option(False, "--show", help="Show current configuration"),
    validate: bool = typer.Option(False, "--validate", help="Validate configuration"),
):
    """Show or validate configuration"""
    if show:
        typer.echo("⚙️  Current Configuration:")
        typer.echo(f"   Wiki Language: {config.get('WIKI_LANGUAGE')}")
        typer.echo(f"   Wiki Base URL: {config.get('WIKI_BASE_URL')}")
        typer.echo(f"   Download Rate Limit: {config.get('DOWNLOAD_RATE_LIMIT')}")
        typer.echo(f"   Download Timeout: {config.get('DOWNLOAD_TIMEOUT')}s")
        typer.echo(f"   Download Retries: {config.get('DOWNLOAD_RETRIES')}")
        typer.echo(f"   Data Directory: {config.get_data_dir()}")
        typer.echo(f"   Log Level: {config.get('LOG_LEVEL')}")
        typer.echo(f"   Debug Mode: {config.get('DEBUG_MODE')}")
        
        custom_url = config.get('WIKI_CUSTOM_URL')
        if custom_url:
            typer.echo(f"   Custom URL: {custom_url}")
    
    if validate:
        try:
            config.validate()
            typer.echo("✅ Configuration is valid")
        except Exception as e:
            typer.echo(f"❌ Configuration error: {e}", err=True)
            raise typer.Exit(1)


@app.command("filter")
def filter_command(
    input_file: str = typer.Argument(..., help="Input bz2 XML file to filter"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output filename (auto-generated if not specified)"),
    categories: Optional[str] = typer.Option(None, "--categories", "-c", help="Comma-separated category keywords (overrides .env setting)"),
    info_only: bool = typer.Option(False, "--info", help="Show filter info without filtering"),
    force: bool = typer.Option(False, "--force", "-f", help="Overwrite output file if it exists"),
):
    """Filter Wikipedia XML dump by categories"""
    
    try:
        # 入力ファイルのパス解決
        input_path = Path(input_file)
        if not input_path.is_absolute():
            # 相対パスの場合、data/raw/から探す
            raw_path = config.get_raw_data_dir() / input_file
            if raw_path.exists():
                input_path = raw_path
            elif not input_path.exists():
                typer.echo(f"❌ Input file not found: {input_file}", err=True)
                typer.echo(f"   Searched in: {input_path} and {raw_path}", err=True)
                raise typer.Exit(1)
        
        # カテゴリ設定
        filter_categories = None
        if categories:
            filter_categories = [cat.strip() for cat in categories.split(',') if cat.strip()]
        
        filter_processor = WikipediaFilter()
        
        # 情報表示のみの場合
        if info_only:
            info = filter_processor.get_filter_info(input_path, filter_categories)
            typer.echo("🔍 Filter Information:")
            typer.echo(f"   Input file: {info['input_file']}")
            typer.echo(f"   Output file: {info['output_file']}")
            typer.echo(f"   File size: {info['file_size_formatted']}")
            typer.echo(f"   Filter categories: {', '.join(info['filter_categories'])}")
            typer.echo(f"   Estimated time: {info['estimated_time']}")
            return
        
        # 出力ファイルパスの決定
        if output:
            output_path = Path(output)
            if not output_path.is_absolute():
                output_path = config.get_filtered_data_dir() / output
        else:
            # 自動生成
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{input_path.stem}_filtered_{timestamp}.xml.bz2"
            output_path = config.get_filtered_data_dir() / output_filename
        
        # 出力ファイルの存在チェック
        if output_path.exists() and not force:
            typer.echo(f"❌ Output file already exists: {output_path}", err=True)
            typer.echo("   Use --force to overwrite", err=True)
            raise typer.Exit(1)
        
        typer.echo(f"🔍 Starting category filtering...")
        typer.echo(f"   Input: {input_path}")
        typer.echo(f"   Output: {output_path}")
        
        if filter_categories:
            typer.echo(f"   Categories: {', '.join(filter_categories)}")
        else:
            default_categories = config.get_filter_categories()
            typer.echo(f"   Categories (from config): {', '.join(default_categories)}")
        
        # フィルタリング実行
        result = filter_processor.filter_by_categories(
            input_file=input_path,
            output_file=output_path,
            categories=filter_categories
        )
        
        typer.echo(f"✅ Filtering completed!")
        typer.echo(f"   Output file: {result.output_file}")
        typer.echo(f"   Total pages: {result.total_pages:,}")
        typer.echo(f"   Matched pages: {result.matched_pages:,}")
        typer.echo(f"   Excluded pages: {result.excluded_pages:,}")
        match_rate = (result.matched_pages/result.total_pages*100) if result.total_pages > 0 else 0.0
        typer.echo(f"   Match rate: {match_rate:.1f}%")
        typer.echo(f"   Processing time: {result.processing_time:.1f}s")
        
        # ファイルサイズ情報
        size_before_mb = result.file_size_before / (1024 * 1024)
        size_after_mb = result.file_size_after / (1024 * 1024)
        compression_ratio = (1 - result.file_size_after / result.file_size_before) * 100
        
        typer.echo(f"   File size: {size_before_mb:.1f} MB → {size_after_mb:.1f} MB")
        typer.echo(f"   Size reduction: {compression_ratio:.1f}%")
        
    except FilterError as e:
        typer.echo(f"❌ Filter failed: {e}", err=True)
        raise typer.Exit(1)
    except KeyboardInterrupt:
        typer.echo("\n⚠️  Filtering interrupted by user", err=True)
        raise typer.Exit(1)
    except Exception as e:
        main_logger.error(f"Unexpected error in filter command: {e}")
        typer.echo(f"❌ Unexpected error: {e}", err=True)
        raise typer.Exit(1)


@app.command("extract")
def extract_command(
    input_file: str = typer.Argument(..., help="Input filtered bz2 file to extract"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output directory (overrides .env)"),
    processes: Optional[int] = typer.Option(None, "--processes", "-p", help="Number of processes (overrides .env)"),
    block_size: Optional[str] = typer.Option(None, "--block-size", "-b", help="Block size (overrides .env)"),
    no_json: bool = typer.Option(False, "--no-json", help="Disable JSON output"),
    no_unicode_decode: bool = typer.Option(False, "--no-unicode-decode", help="Disable Unicode escape decoding"),
    info_only: bool = typer.Option(False, "--info", help="Show extraction info without extracting"),
):
    """Extract Wikipedia XML dump to JSON using WikiExtractor"""
    
    try:
        # 入力ファイルのパス解決
        input_path = Path(input_file)
        if not input_path.is_absolute():
            # 相対パスの場合、data/filtered/から探す
            filtered_path = config.get_filtered_data_dir() / input_file
            if filtered_path.exists():
                input_path = filtered_path
            elif not input_path.exists():
                typer.echo(f"❌ Input file not found: {input_file}", err=True)
                typer.echo(f"   Searched in: {input_path} and {filtered_path}", err=True)
                raise typer.Exit(1)
        
        # 出力ディレクトリの決定
        if output:
            output_path = Path(output)
            if not output_path.is_absolute():
                output_path = config.get_json_data_dir() / output
        else:
            output_path = config.get_json_data_dir()
        
        # JSON設定の決定
        use_json = None if not no_json else False
        
        # Unicodeデコード設定の決定
        use_unicode_decode = None if not no_unicode_decode else False
        
        extractor = WikipediaExtractor()
        
        # 情報表示のみの場合
        if info_only:
            info = extractor.get_extract_info(input_path, output_path)
            typer.echo("🔍 Extract Information:")
            typer.echo(f"   Input file: {info['input_file']}")
            typer.echo(f"   Output directory: {info['output_dir']}")
            typer.echo(f"   File size: {info['file_size_formatted']}")
            typer.echo(f"   Processes: {info['processes']}")
            typer.echo(f"   Block size: {info['block_size']}")
            typer.echo(f"   JSON output: {'Yes' if info['json_output'] else 'No'}")
            if use_unicode_decode is False:
                typer.echo(f"   Unicode decode: Disabled")
            else:
                typer.echo(f"   Unicode decode: {'Yes' if config.get('EXTRACTOR_DECODE_UNICODE') else 'No'}")
            typer.echo(f"   Estimated time: {info['estimated_time']}")
            return
        
        typer.echo(f"🔧 Starting extraction...")
        typer.echo(f"   Input: {input_path}")
        typer.echo(f"   Output: {output_path}")
        
        if processes:
            typer.echo(f"   Processes: {processes}")
        else:
            typer.echo(f"   Processes (from config): {config.get('EXTRACTOR_PROCESSES')}")
        
        if block_size:
            typer.echo(f"   Block size: {block_size}")
        else:
            typer.echo(f"   Block size (from config): {config.get('EXTRACTOR_BLOCK_SIZE')}")
        
        if use_json is False:
            typer.echo(f"   JSON output: Disabled")
        else:
            typer.echo(f"   JSON output: {'Yes' if config.get('EXTRACTOR_JSON') else 'No'}")
        
        if use_unicode_decode is False:
            typer.echo(f"   Unicode decode: Disabled")
        else:
            typer.echo(f"   Unicode decode: {'Yes' if config.get('EXTRACTOR_DECODE_UNICODE') else 'No'}")
        
        # 抽出実行
        result = extractor.extract_to_json(
            input_file=input_path,
            output_dir=output_path,
            processes=processes,
            block_size=block_size,
            use_json=use_json,
            decode_unicode=use_unicode_decode
        )
        
        typer.echo(f"✅ Extraction completed!")
        typer.echo(f"   Output directory: {result.output_dir}")
        typer.echo(f"   Output files: {len(result.output_files):,}")
        typer.echo(f"   Total size: {result.total_size / (1024 * 1024):.1f} MB")
        typer.echo(f"   Processing time: {result.processing_time:.1f}s")
        
        # 出力ファイルリストの表示（最初の数個のみ）
        if result.output_files:
            typer.echo(f"   Sample output files:")
            for i, file_path in enumerate(result.output_files[:5]):
                relative_path = file_path.relative_to(result.output_dir)
                file_size_mb = file_path.stat().st_size / (1024 * 1024)
                typer.echo(f"     📄 {relative_path} ({file_size_mb:.1f} MB)")
            
            if len(result.output_files) > 5:
                typer.echo(f"     ... and {len(result.output_files) - 5} more files")
        
    except ExtractError as e:
        typer.echo(f"❌ Extract failed: {e}", err=True)
        raise typer.Exit(1)
    except KeyboardInterrupt:
        typer.echo("\n⚠️  Extraction interrupted by user", err=True)
        raise typer.Exit(1)
    except Exception as e:
        main_logger.error(f"Unexpected error in extract command: {e}")
        typer.echo(f"❌ Unexpected error: {e}", err=True)
        raise typer.Exit(1)


@app.command("chunk")
def chunk_command(
    directory: Optional[str] = typer.Option(None, "--directory", "-d", help="Specific directory to process (e.g., AA, AB)"),
    force: bool = typer.Option(False, "--force", "-f", help="Force overwrite existing chunk files"),
    parallel: bool = typer.Option(True, "--parallel/--no-parallel", help="Enable parallel processing"),
    chunk_size: Optional[int] = typer.Option(None, "--chunk-size", help="Override chunk size"),
    chunk_overlap: Optional[int] = typer.Option(None, "--chunk-overlap", help="Override chunk overlap"),
    info_only: bool = typer.Option(False, "--info", help="Show configuration info without processing"),
):
    """Chunk Wikipedia JSON data using langchain text splitters"""
    
    try:
        # 設定オーバーライド
        if chunk_size:
            config.config['CHUNK_SIZE'] = chunk_size
        if chunk_overlap:
            config.config['CHUNK_OVERLAP'] = chunk_overlap
        
        chunker = WikiChunker()
        
        # 情報表示のみの場合
        if info_only:
            chunk_config = config.get_chunk_config()
            json_dir = config.get_json_data_dir()
            chunked_dir = config.get_chunked_data_dir()
            
            typer.echo("📋 Chunking Configuration:")
            typer.echo(f"   Chunk size: {chunk_config['chunk_size']:,} characters")
            typer.echo(f"   Chunk overlap: {chunk_config['chunk_overlap']:,} characters")
            typer.echo(f"   Min chunk size: {chunk_config['min_size']:,} characters")
            typer.echo(f"   Parallel workers: {chunk_config['parallel_workers']}")
            typer.echo(f"   Input directory: {json_dir}")
            typer.echo(f"   Output directory: {chunked_dir}")
            
            # ディレクトリスキャン
            from ..utils.file_scanner import FileScanner
            scanner = FileScanner(json_dir)
            directories = scanner.scan_json_directories()
            
            if directories:
                typer.echo(f"\n📁 Available directories: {', '.join(directories)}")
                for dir_name in directories:
                    files = scanner.get_wiki_files(dir_name)
                    typer.echo(f"   {dir_name}: {len(files)} files")
            else:
                typer.echo("\n⚠️  No JSON directories found")
            
            return
        
        # チャンク処理実行
        typer.echo("🔧 Starting Wikipedia chunking process...")
        
        if directory:
            typer.echo(f"📁 Processing directory: {directory}")
            success = chunker.chunk_directory(directory, force=force)
        else:
            typer.echo("📁 Processing all directories")
            success = chunker.chunk_all(force=force, parallel=parallel)
        
        if success:
            typer.echo("✅ Chunking completed successfully!")
            typer.echo(f"   Output directory: {config.get_chunked_data_dir()}")
        else:
            typer.echo("❌ Chunking failed", err=True)
            raise typer.Exit(1)
            
    except Exception as e:
        main_logger.error(f"Unexpected error in chunk command: {e}")
        typer.echo(f"❌ Chunking failed: {e}", err=True)
        raise typer.Exit(1)


def main():
    """Main CLI entry point"""
    try:
        # 設定の妥当性チェック
        config.validate()
        app()
    except Exception as e:
        main_logger.error(f"CLI error: {e}")
        typer.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
