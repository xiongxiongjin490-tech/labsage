"""Configuration and environment variable loading.

Precedence: environment variables > config.json > config.example.json.
The API key is never hard-coded; it is read from the environment (or a .env file).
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
    """Minimal .env parser; does not overwrite existing environment variables
    (avoids a python-dotenv dependency)."""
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
    """Load configuration; fall back to the example file if config.json is absent."""
    _load_dotenv()
    path = Path(config_path) if config_path else CONFIG_PATH
    if not path.exists():
        path = EXAMPLE_CONFIG_PATH
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def get_api_key(cfg: dict) -> str:
    """Read the API key using the env var name from config; empty string means offline mode."""
    env_name = cfg["model"].get("api_key_env", "ARK_API_KEY")
    return os.environ.get(env_name, "").strip()
