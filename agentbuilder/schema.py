"""Pydantic schema and validation for agent YAML configurations."""

from typing import Optional, List
import yaml

from pydantic import BaseModel, field_validator

VALID_TOOLS: set[str] = {
    "SerperDevTool",
    "ScrapeWebsiteTool",
    "FileReadTool",
    "FileWriteTool",
    "DirectoryReadTool",
    "CodeInterpreterTool",
    "JSONSearchTool",
    "GithubSearchTool",
    "YoutubeVideoSearchTool",
    "TXTSearchTool",
    "CSVSearchTool",
    "PDFSearchTool",
    "WebsiteSearchTool",
}


class AgentConfig(BaseModel):
    role: str
    goal: str
    backstory: str
    verbose: bool = True
    allow_delegation: bool = False
    tools: Optional[List[str]] = None
    llm: Optional[str] = None
    task_description: Optional[str] = None
    task_expected_output: Optional[str] = "A comprehensive and well-structured response."

    @field_validator("role", "goal", "backstory")
    @classmethod
    def not_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field cannot be empty")
        return stripped

    @field_validator("tools")
    @classmethod
    def validate_tools(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v:
            invalid = [t for t in v if t not in VALID_TOOLS]
            if invalid:
                raise ValueError(
                    f"Unknown tools: {invalid}. "
                    f"Run 'agentbuilder tools' to see valid options."
                )
        return v


def validate_yaml_file(path: str) -> tuple[str, AgentConfig]:
    """Load and validate an agent YAML file.

    Returns:
        (agent_name, config) tuple
    Raises:
        ValueError, FileNotFoundError, yaml.YAMLError, pydantic.ValidationError
    """
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return _parse_data(data)


def validate_yaml_string(yaml_str: str) -> tuple[str, AgentConfig]:
    """Validate agent YAML from a raw string.

    Returns:
        (agent_name, config) tuple
    """
    # Strip markdown fences if the LLM accidentally included them
    yaml_str = yaml_str.strip()
    if yaml_str.startswith("```"):
        lines = yaml_str.splitlines()
        yaml_str = "\n".join(
            line for line in lines if not line.startswith("```")
        ).strip()

    data = yaml.safe_load(yaml_str)
    return _parse_data(data)


def _parse_data(data: object) -> tuple[str, AgentConfig]:
    if not isinstance(data, dict) or not data:
        raise ValueError("YAML must contain a top-level agent definition dict")
    agent_name = next(iter(data))
    config_data = data[agent_name]
    if not isinstance(config_data, dict):
        raise ValueError(f"Agent '{agent_name}' config must be a mapping")
    config = AgentConfig(**config_data)
    return agent_name, config
