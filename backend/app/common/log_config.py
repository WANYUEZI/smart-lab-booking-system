# -*- coding: utf-8 -*-
"""统一日志：控制台 + 文件（backend/logs/app.log）

为什么要落文件：uvicorn 用 --reload 或后台启动时控制台日志容易丢，
AI 调用偶发失败只有 traceback 能定位，必须写进文件才查得到。
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
LOG_DIR = BASE_DIR / "logs"


def setup_logging(level: int = logging.INFO):
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(level)
    # 防止被调用两次时重复挂 handler
    if any(isinstance(h, RotatingFileHandler) for h in root.handlers):
        return

    file_handler = RotatingFileHandler(
        LOG_DIR / "app.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    # 这些库每次请求都刷 INFO，太吵，只看警告以上
    for noisy in ("httpx", "httpx2", "chromadb", "openai._base_client"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
