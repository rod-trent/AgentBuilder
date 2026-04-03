# AgentBuilder

A standalone CLI tool for building and running [CrewAI](https://www.crewai.com/) agents from natural language descriptions. Describe the agent you want, pick an LLM backend, and AgentBuilder generates a validated YAML configuration and runs it — all from your terminal.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Features

- **Natural language → agent** — describe an agent in plain English, get a ready-to-run YAML config
- **Multi-backend generation** — use Anthropic Claude (default), xAI Grok, or OpenAI to generate configs
- **Pydantic validation** — every YAML is validated before execution
- **Agent library** — save, list, and manage agents in `~/.agentbuilder/agents/`
- **Task templating** — define reusable `task_description` templates with `{input}` placeholders in your YAML
- **13 built-in tools** — web search, scraping, file I/O, code execution, PDF/CSV/JSON search, and more
- **Rich terminal output** — syntax-highlighted YAML previews, tables, spinners
- **Secure config** — API keys stored in `~/.agentbuilder/config.toml`, never committed

---

## Install

```bash
git clone https://github.com/rod-trent/AgentBuilder.git
cd AgentBuilder
pip install -e .
```

Requires Python 3.10+.

---

## Quick Start

### 1. Configure API keys

```bash
agentbuilder init
```

This walks you through entering keys interactively. Keys are stored in `~/.agentbuilder/config.toml`.

You need **at least one** generation backend key:

| Key | Backend | Used for |
|-----|---------|----------|
| `ANTHROPIC_API_KEY` | Anthropic Claude | Generation (default), execution |
| `XAI_API_KEY` | xAI Grok | Generation, execution |
| `OPENAI_API_KEY` | OpenAI | Generation, execution |
| `SERPER_API_KEY` | Serper | `SerperDevTool` web search |

You can also set keys manually:

```bash
agentbuilder config set anthropic_api_key sk-ant-...
agentbuilder config set xai_api_key xai-...
agentbuilder config set serper_api_key ...
```

### 2. Create an agent

```bash
agentbuilder create "a stock market analyst that monitors NASDAQ trends"
```

AgentBuilder calls your chosen LLM backend, generates a YAML config, shows you a syntax-highlighted preview, and asks what to do next (save to library, run, save to file, or discard).

```bash
# Use a specific backend
agentbuilder create "a Python code reviewer" --backend xai

# Save directly without the interactive prompt
agentbuilder create "a travel planner" --save

# Generate and immediately run
agentbuilder create "a news summarizer" --run --task "Summarize today's AI news"
```

### 3. Run an agent

```bash
# Run by library name
agentbuilder run stock_analyst --task "Analyze NVDA stock performance this week"

# Run from a local file
agentbuilder run ./agents/stock_analyst.yaml --task "Analyze AAPL"

# Run quietly (suppress step-by-step CrewAI output)
agentbuilder run stock_analyst --task "Analyze TSLA" --no-verbose
```

### 4. Manage your library

```bash
agentbuilder list                        # list all saved agents
agentbuilder show stock_analyst          # view an agent's config
agentbuilder edit stock_analyst          # open in $EDITOR
agentbuilder import ./my_agent.yaml      # import an external YAML into library
agentbuilder delete stock_analyst        # remove from library
```

---

## Agent YAML Format

AgentBuilder uses a simple, declarative YAML format. The top-level key is the agent's name (snake_case).

```yaml
stock_analyst:
  role: Stock Market Analyst
  goal: >
    Analyze stock market trends and provide actionable investment recommendations
  backstory: >
    You are a seasoned financial analyst with 15 years of experience tracking
    equities, reading earnings reports, and interpreting macroeconomic signals.
  verbose: true
  allow_delegation: false
  llm: grok-3                            # grok-3 | claude-opus-4-6 | gpt-4o | etc.
  tools:
    - SerperDevTool
    - ScrapeWebsiteTool
  task_description: >
    Research and analyze {input}. Gather current price data, recent news,
    earnings history, and analyst sentiment.
  task_expected_output: >
    A structured analysis with price action, key catalysts, risks,
    and a buy / hold / sell recommendation.
```

### Fields

| Field | Required | Description |
|-------|----------|-------------|
| `role` | Yes | The agent's title / persona |
| `goal` | Yes | What the agent is trying to achieve |
| `backstory` | Yes | Background that shapes the agent's behavior |
| `tools` | No | List of tools the agent can use |
| `llm` | No | Model name (defaults to `grok-3`) |
| `verbose` | No | Show step-by-step reasoning (default `true`) |
| `allow_delegation` | No | Allow task delegation (default `false`) |
| `task_description` | No | Default task template; use `{input}` as placeholder |
| `task_expected_output` | No | Describes the desired output format |

---

## Available Tools

```bash
agentbuilder tools
```

| Tool | Description | Requires |
|------|-------------|----------|
| `SerperDevTool` | Web search via Serper API | `SERPER_API_KEY` |
| `ScrapeWebsiteTool` | Scrape content from any URL | |
| `FileReadTool` | Read local files | |
| `FileWriteTool` | Write local files | |
| `DirectoryReadTool` | Explore directory contents | |
| `CodeInterpreterTool` | Execute Python in a sandbox | |
| `JSONSearchTool` | Query JSON data | |
| `GithubSearchTool` | Search GitHub repos and code | |
| `YoutubeVideoSearchTool` | Search YouTube video content | |
| `TXTSearchTool` | Semantic search over text files | |
| `CSVSearchTool` | Search CSV data | |
| `PDFSearchTool` | Extract and search PDF content | |
| `WebsiteSearchTool` | Semantic search over a website | |

---

## Supported LLM Backends

| Model | Backend | YAML `llm` value |
|-------|---------|-----------------|
| Claude Opus 4.6 | Anthropic | `claude-opus-4-6` |
| Claude Sonnet 4.6 | Anthropic | `claude-sonnet-4-6` |
| Grok 3 | xAI | `grok-3` |
| Grok 2 | xAI | `grok-2` |
| GPT-4o | OpenAI | `gpt-4o` |

---

## Example Agents

Two ready-to-use agents are included in the `agents/` folder:

| File | Agent | Description |
|------|-------|-------------|
| `agents/stock_analyst.yaml` | `stock_analyst` | Analyzes stocks using web search and scraping |
| `agents/news_agent.yaml` | `ai_news_researcher` | Tracks and summarizes AI news |

Import either into your library:

```bash
agentbuilder import agents/stock_analyst.yaml
agentbuilder run stock_analyst --task "Analyze NVDA"
```

---

## Configuration

All configuration is stored in `~/.agentbuilder/config.toml`.

```bash
agentbuilder config show     # view current config
agentbuilder config set xai_api_key YOUR_KEY
```

You can also set keys as environment variables — AgentBuilder checks both.

---

## Project Structure

```
AgentBuilder/
├── agentbuilder/
│   ├── __init__.py         # version
│   ├── cli.py              # Click CLI entry point
│   ├── config.py           # config + ~/.agentbuilder/ management
│   ├── generator.py        # multi-backend YAML generation
│   ├── runner.py           # CrewAI execution engine
│   ├── schema.py           # Pydantic validation models
│   ├── tools_registry.py   # tool name → class registry
│   └── library.py          # agent library CRUD
├── agents/
│   ├── stock_analyst.yaml
│   └── news_agent.yaml
└── pyproject.toml
```

---

## License

MIT
