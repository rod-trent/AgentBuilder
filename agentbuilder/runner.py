"""Agent execution engine.

Builds CrewAI agents from validated configs and runs them.
"""

import os
from crewai import Agent, Task, Crew, LLM

from .schema import AgentConfig
from .tools_registry import instantiate_tools
from .config import get_api_key


def build_llm(model_name: str) -> LLM:
    """Construct a CrewAI LLM for the given model name.

    Routing logic:
      - grok-* models  → xAI endpoint
      - claude-* models → Anthropic via LiteLLM prefix
      - everything else → OpenAI
    """
    if not model_name:
        model_name = "grok-3"

    if model_name.startswith("grok"):
        api_key = get_api_key("xai")
        if not api_key:
            raise ValueError(
                "xAI API key required to run Grok models.\n"
                "Run: agentbuilder config set xai_api_key YOUR_KEY"
            )
        return LLM(
            model=model_name,
            api_key=api_key,
            base_url="https://api.x.ai/v1",
        )

    elif model_name.startswith("claude"):
        api_key = get_api_key("anthropic")
        if not api_key:
            raise ValueError(
                "Anthropic API key required to run Claude models.\n"
                "Run: agentbuilder config set anthropic_api_key YOUR_KEY"
            )
        # CrewAI/LiteLLM expects the 'anthropic/' prefix for Anthropic models
        os.environ["ANTHROPIC_API_KEY"] = api_key
        litellm_model = (
            model_name if model_name.startswith("anthropic/")
            else f"anthropic/{model_name}"
        )
        return LLM(model=litellm_model)

    else:
        api_key = get_api_key("openai")
        if not api_key:
            raise ValueError(
                "OpenAI API key required.\n"
                "Run: agentbuilder config set openai_api_key YOUR_KEY"
            )
        return LLM(model=model_name, api_key=api_key)


def run_agent(
    agent_name: str,
    config: AgentConfig,
    task_input: str,
    verbose: bool = True,
) -> str:
    """Execute an agent with the given config and task input.

    Args:
        agent_name: Human-readable name used in logs.
        config: Validated AgentConfig.
        task_input: The user's task string / query.
        verbose: Whether CrewAI logs step-by-step reasoning.

    Returns:
        String result from the agent.
    """
    llm = build_llm(config.llm or "grok-3")

    tools = instantiate_tools(config.tools or [])

    agent = Agent(
        role=config.role,
        goal=config.goal,
        backstory=config.backstory,
        verbose=verbose,
        allow_delegation=config.allow_delegation,
        tools=tools,
        llm=llm,
    )

    # Fill task template — support both {input} and legacy {input_data}
    task_desc = config.task_description or "Perform the following task: {input}"
    task_desc = task_desc.replace("{input_data}", task_input).replace("{input}", task_input)

    task = Task(
        description=task_desc,
        expected_output=config.task_expected_output
        or "A comprehensive and well-structured response.",
        agent=agent,
    )

    crew = Crew(
        agents=[agent],
        tasks=[task],
        verbose=verbose,
    )

    result = crew.kickoff(inputs={"input": task_input})
    return str(result)
