"""Registry of available CrewAI tools.

Maps tool name strings (used in YAML) to their classes and metadata.
"""

from typing import Dict, Any

TOOL_DESCRIPTIONS: Dict[str, str] = {
    "SerperDevTool": "Web search via Serper API (requires SERPER_API_KEY)",
    "ScrapeWebsiteTool": "Scrape and extract content from any website",
    "FileReadTool": "Read files from the local filesystem",
    "FileWriteTool": "Write or create files on the local filesystem",
    "DirectoryReadTool": "List and explore directory contents",
    "CodeInterpreterTool": "Execute Python code in an isolated sandbox",
    "JSONSearchTool": "Search and query structured JSON data",
    "GithubSearchTool": "Search GitHub repositories and code",
    "YoutubeVideoSearchTool": "Search and extract content from YouTube videos",
    "TXTSearchTool": "Semantic search over plain text files",
    "CSVSearchTool": "Search and query CSV data files",
    "PDFSearchTool": "Extract and search content from PDF files",
    "WebsiteSearchTool": "Semantic search over a specific website",
}

TOOL_REQUIREMENTS: Dict[str, str] = {
    "SerperDevTool": "SERPER_API_KEY",
    "GithubSearchTool": "GITHUB_TOKEN (optional)",
}


def get_tools_map() -> Dict[str, Any]:
    """Return a mapping of tool name -> tool class.

    Imports are done lazily so missing optional dependencies don't break
    the whole tool at import time.
    """
    tools: Dict[str, Any] = {}

    _try_import(tools, "SerperDevTool", "crewai_tools", "SerperDevTool")
    _try_import(tools, "ScrapeWebsiteTool", "crewai_tools", "ScrapeWebsiteTool")
    _try_import(tools, "FileReadTool", "crewai_tools", "FileReadTool")
    _try_import(tools, "FileWriteTool", "crewai_tools", "FileWriteTool")
    _try_import(tools, "DirectoryReadTool", "crewai_tools", "DirectoryReadTool")
    _try_import(tools, "CodeInterpreterTool", "crewai_tools", "CodeInterpreterTool")
    _try_import(tools, "JSONSearchTool", "crewai_tools", "JSONSearchTool")
    _try_import(tools, "GithubSearchTool", "crewai_tools", "GithubSearchTool")
    _try_import(tools, "YoutubeVideoSearchTool", "crewai_tools", "YoutubeVideoSearchTool")
    _try_import(tools, "TXTSearchTool", "crewai_tools", "TXTSearchTool")
    _try_import(tools, "CSVSearchTool", "crewai_tools", "CSVSearchTool")
    _try_import(tools, "PDFSearchTool", "crewai_tools", "PDFSearchTool")
    _try_import(tools, "WebsiteSearchTool", "crewai_tools", "WebsiteSearchTool")

    return tools


def _try_import(registry: dict, key: str, module: str, attr: str) -> None:
    try:
        import importlib
        mod = importlib.import_module(module)
        registry[key] = getattr(mod, attr)
    except (ImportError, AttributeError):
        pass


def instantiate_tools(tool_names: list[str]) -> list:
    """Convert a list of tool name strings into tool instances."""
    tools_map = get_tools_map()
    instances = []
    missing = []
    for name in tool_names:
        cls = tools_map.get(name)
        if cls:
            instances.append(cls())
        else:
            missing.append(name)
    if missing:
        import warnings
        warnings.warn(
            f"Could not load tools (may need installing): {missing}",
            stacklevel=2,
        )
    return instances
