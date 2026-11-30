"""配置与环境变量加载。

配置优先级：环境变量 > config.json > config.example.json。
API Key 不写进代码，统一从环境变量（或 .env 文件）读取。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.json"
EXAMPLE_CONFIG_PATH = BASE_DIR / "config.example.json"
ENV_PATH = BASE_DIR / ".env"


def _load_dotenv() -> None:
    """简单解析 .env 文件，不覆盖已存在的环境变量（避免依赖 python-dotenv）。"""
    if not ENV_PATH.exists():
        return
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_config(config_path: str | os.PathLike | None = None) -> dict:
    """加载配置；若 config.json 不存在则回退到 example。"""
    _load_dotenv()
    path = Path(config_path) if config_path else CONFIG_PATH
    if not path.exists():
        path = EXAMPLE_CONFIG_PATH
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def get_api_key(cfg: dict) -> str:
    """按配置里的环境变量名读取 API Key；读不到返回空串（走离线模式）。"""
    env_name = cfg["model"].get("api_key_env", "ARK_API_KEY")
    return os.environ.get(env_name, "").strip()
