"""Configuration management for AgentBuilder.

Config lives at ~/.agentbuilder/config.toml
Agent library lives at ~/.agentbuilder/agents/
"""

import os
import sys
from pathlib import Path
from typing import Optional

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

import tomli_w

AGENTBUILDER_DIR = Path.home() / ".agentbuilder"
CONFIG_FILE = AGENTBUILDER_DIR / "config.toml"
AGENTS_DIR = AGENTBUILDER_DIR / "agents"

_ENV_MAP = {
    "xai": "XAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "serper": "SERPER_API_KEY",
}


def ensure_dirs() -> None:
    """Create ~/.agentbuilder/ directory structure if it doesn't exist."""
    AGENTBUILDER_DIR.mkdir(parents=True, exist_ok=True)
    AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_bytes(tomli_w.dumps({"api_keys": {}}))


def load_config() -> dict:
    """Load configuration from ~/.agentbuilder/config.toml."""
    ensure_dirs()
    try:
        return tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(config: dict) -> None:
    """Write configuration to ~/.agentbuilder/config.toml."""
    ensure_dirs()
    CONFIG_FILE.write_bytes(tomli_w.dumps(config))


def get_api_key(provider: str) -> Optional[str]:
    """Return an API key, checking config file first then environment variables."""
    config = load_config()
    stored = config.get("api_keys", {}).get(provider)
    if stored:
        return stored
    env_var = _ENV_MAP.get(provider)
    if env_var:
        return os.getenv(env_var)
    return None


def set_api_key(provider: str, value: str) -> None:
    """Persist an API key to the config file."""
    config = load_config()
    api_keys = config.get("api_keys", {})
    api_keys[provider] = value
    config["api_keys"] = api_keys
    save_config(config)
