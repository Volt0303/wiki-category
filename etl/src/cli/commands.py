"""CLI commands for Wikipedia processor"""

import typer
from pathlib import Path
from typing import Optional
import sys

from ..core.downloader import WikipediaDownloader, DownloadError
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
