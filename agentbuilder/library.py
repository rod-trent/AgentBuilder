"""Agent library management.

Agents are stored as YAML files in ~/.agentbuilder/agents/.
"""

from pathlib import Path
from typing import Optional
import yaml

from .config import AGENTS_DIR, ensure_dirs


def list_agents() -> list[dict]:
    """Return metadata for every agent in the library."""
    ensure_dirs()
    agents = []
    for yaml_file in sorted(AGENTS_DIR.glob("*.yaml")):
        try:
            with open(yaml_file, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if not isinstance(data, dict) or not data:
                continue
            agent_name = next(iter(data))
            cfg = data[agent_name]
            agents.append(
                {
                    "name": agent_name,
                    "file": yaml_file.name,
                    "path": str(yaml_file),
                    "role": str(cfg.get("role", "")).strip(),
                    "goal": str(cfg.get("goal", ""))[:80].strip(),
                    "tools": cfg.get("tools") or [],
                    "llm": cfg.get("llm") or "grok-3",
                }
            )
        except Exception:
            pass
    return agents


def save_agent(yaml_content: str, name: str) -> Path:
    """Save agent YAML to the library.

    Args:
        yaml_content: Raw YAML string.
        name: Agent name (used to derive the filename).

    Returns:
        Path to the saved file.
    """
    ensure_dirs()
    filename = _safe_filename(name) + ".yaml"
    path = AGENTS_DIR / filename
    path.write_text(yaml_content, encoding="utf-8")
    return path


def delete_agent(name: str) -> bool:
    """Delete an agent from the library by name or filename stem.

    Returns True if deleted, False if not found.
    """
    ensure_dirs()
    for yaml_file in AGENTS_DIR.glob("*.yaml"):
        try:
            with open(yaml_file, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if not isinstance(data, dict) or not data:
                continue
            agent_name = next(iter(data))
            if agent_name == name or yaml_file.stem == name:
                yaml_file.unlink()
                return True
        except Exception:
            pass
    return False


def get_agent_path(name: str) -> Optional[Path]:
    """Resolve an agent name or file path to an absolute Path.

    Checks in order:
      1. Direct file path (absolute or relative)
      2. Library lookup by agent name
      3. Library lookup by filename stem
    """
    # Direct file reference
    direct = Path(name)
    if direct.exists() and direct.suffix in (".yaml", ".yml"):
        return direct.resolve()

    # Library lookup
    ensure_dirs()
    for yaml_file in AGENTS_DIR.glob("*.yaml"):
        try:
            with open(yaml_file, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if not isinstance(data, dict) or not data:
                continue
            agent_name = next(iter(data))
            if agent_name == name or yaml_file.stem == name:
                return yaml_file
        except Exception:
            pass
    return None


def import_agent(source_path: str) -> Path:
    """Copy an external YAML file into the library."""
    ensure_dirs()
    src = Path(source_path)
    if not src.exists():
        raise FileNotFoundError(f"File not found: {source_path}")

    with open(src, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict) or not data:
        raise ValueError("File does not appear to be a valid agent YAML")

    agent_name = next(iter(data))
    dest = AGENTS_DIR / (_safe_filename(agent_name) + ".yaml")
    dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    return dest


def _safe_filename(name: str) -> str:
    """Convert an agent name to a safe lowercase filename."""
    return "".join(c if c.isalnum() or c == "_" else "_" for c in name.lower())
