#!/usr/bin/env python3
"""
Wikipedia Vector Database Processor

Phase 1: Wikipedia dump downloader with bandwidth control
"""

import sys
from pathlib import Path

# プロジェクトルートをPATHに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.cli.commands import main

if __name__ == "__main__":
    main()
