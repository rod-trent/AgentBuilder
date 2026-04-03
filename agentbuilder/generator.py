"""Multi-backend YAML generator.

Supports Anthropic Claude (default), xAI Grok, and OpenAI.
"""

from .config import get_api_key

SYSTEM_PROMPT = """\
You are an expert in creating AI agent configurations for CrewAI.
Given a user description, generate a single valid CrewAI agent YAML.

Required fields: role, goal, backstory
Optional fields:
  - tools: list from [SerperDevTool, ScrapeWebsiteTool, FileReadTool,
    FileWriteTool, DirectoryReadTool, CodeInterpreterTool, JSONSearchTool]
  - verbose: true/false (default true)
  - allow_delegation: true/false (default false)
  - llm: model name (e.g. grok-3, claude-opus-4-6, gpt-4o)
  - task_description: default task template, use {input} as placeholder
  - task_expected_output: description of expected output format

Rules:
- Output ONLY valid YAML — no markdown fences, no prose, no commentary
- Use the agent's purpose as the top-level YAML key (snake_case, e.g. stock_analyst)
- Keep role/goal/backstory concise and specific
- Only include tools the agent actually needs

Example output:
stock_analyst:
  role: Stock Market Analyst
  goal: Analyze stock market trends and provide actionable investment insights
  backstory: >
    You are a seasoned financial analyst with 15 years of experience tracking
    equities, reading earnings reports, and interpreting macroeconomic signals.
  verbose: true
  allow_delegation: false
  tools:
    - SerperDevTool
    - ScrapeWebsiteTool
  task_description: >
    Research and analyze {input}. Gather current data, identify key trends,
    and produce a structured investment outlook.
  task_expected_output: >
    A detailed analysis including current price action, key catalysts,
    risks, and a clear buy/hold/sell recommendation with rationale.
"""

BACKENDS = ("anthropic", "xai", "openai")
DEFAULT_BACKEND = "anthropic"


def generate_yaml(prompt: str, backend: str = DEFAULT_BACKEND) -> str:
    """Generate agent YAML from a natural language prompt.

    Args:
        prompt: Natural language description of the agent to create.
        backend: One of 'anthropic', 'xai', 'openai'.

    Returns:
        Raw YAML string ready to save / validate.
    """
    if backend == "anthropic":
        return _generate_anthropic(prompt)
    elif backend == "xai":
        return _generate_xai(prompt)
    elif backend == "openai":
        return _generate_openai(prompt)
    else:
        raise ValueError(
            f"Unknown backend '{backend}'. Choose from: {', '.join(BACKENDS)}"
        )


def _generate_anthropic(prompt: str) -> str:
    try:
        import anthropic
    except ImportError:
        raise ImportError(
            "anthropic package not installed. Run: pip install anthropic"
        )

    api_key = get_api_key("anthropic")
    if not api_key:
        raise ValueError(
            "Anthropic API key not configured.\n"
            "Run: agentbuilder config set anthropic_api_key YOUR_KEY\n"
            "Or set ANTHROPIC_API_KEY environment variable."
        )

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": f"Generate CrewAI agent YAML for: {prompt}"}
        ],
    )
    return message.content[0].text.strip()


def _generate_xai(prompt: str) -> str:
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("openai package not installed. Run: pip install openai")

    api_key = get_api_key("xai")
    if not api_key:
        raise ValueError(
            "xAI API key not configured.\n"
            "Run: agentbuilder config set xai_api_key YOUR_KEY\n"
            "Or set XAI_API_KEY environment variable."
        )

    client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
    response = client.chat.completions.create(
        model="grok-3",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Generate CrewAI agent YAML for: {prompt}"},
        ],
        max_tokens=1500,
        temperature=0.5,
    )
    return response.choices[0].message.content.strip()


def _generate_openai(prompt: str) -> str:
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("openai package not installed. Run: pip install openai")

    api_key = get_api_key("openai")
    if not api_key:
        raise ValueError(
            "OpenAI API key not configured.\n"
            "Run: agentbuilder config set openai_api_key YOUR_KEY\n"
            "Or set OPENAI_API_KEY environment variable."
        )

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Generate CrewAI agent YAML for: {prompt}"},
        ],
        max_tokens=1500,
        temperature=0.5,
    )
    return response.choices[0].message.content.strip()
