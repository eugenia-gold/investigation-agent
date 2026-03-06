# Stack Research

**Domain:** Python CLI AI agent with observability simulation
**Researched:** 2026-03-06
**Confidence:** HIGH

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.11+ | Runtime | 3.11 ships with faster CPython and better error messages; 3.12+ viable but 3.11 is the safe baseline for dependency compatibility. The stack has no 3.11-specific blockers. |
| anthropic SDK | 0.84.0 | Claude API client — tool use, messages loop | Official SDK from Anthropic. Returns structured `tool_use` content blocks natively; no JSON parsing needed. The agentic loop pattern (accumulate messages, call tools, append results, loop until `end_turn`) is idiomatic to this SDK. Do not write raw HTTP. |
| rich | 14.3.3 | Terminal UI — color, panels, live output, progress | The de-facto standard for Python terminal UX. Provides `Live`, `Panel`, `Spinner`, `Syntax`, `Table` — everything needed to render an investigation feed in real time. Actively maintained by Textualize. |
| click | 8.3.1 | CLI entrypoint — argument parsing, help text | Pallets project, stable, composable. Handles `python investigate.py "Why is checkout slow?"` in a single decorator. Requires Python >=3.10 (compatible). No argument for argparse: click's decorators keep entrypoint code minimal. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| python-dotenv | 1.0.1 | Load `ANTHROPIC_API_KEY` from `.env` | Use so the user doesn't have to export env vars manually in every shell session. Standard in any project that touches API keys. |
| dataclasses (stdlib) | N/A (stdlib) | Structured tool result types | Use Python's built-in `@dataclass` for `ToolResult`, `InvestigationStep`, etc. No third-party dependency needed for this scope. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| pip / venv | Dependency isolation | No Poetry or PDM needed for a portfolio CLI. `python -m venv .venv && pip install -r requirements.txt` is the lowest-friction setup for evaluators. |
| pyproject.toml (optional) | Declare entry point | Allows `pip install -e .` to expose `investigate` as a shell command. Worth adding if the README wants a clean `investigate "Why is checkout slow?"` invocation. |

## Installation

```bash
# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# Core dependencies
pip install anthropic==0.84.0 rich==14.3.3 click==8.3.1 python-dotenv==1.0.1
```

Or pin with `requirements.txt`:

```
anthropic==0.84.0
rich==14.3.3
click==8.3.1
python-dotenv==1.0.1
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| anthropic SDK (native tool use) | LangChain / LangGraph | Use LangChain only if you need cross-model portability or pre-built chains. For a single-model, single-pattern demo, LangChain adds abstraction that obscures the agent loop — exactly the opposite of what this project wants to demonstrate. |
| anthropic SDK (native tool use) | Claude Agent SDK (claude-agent-sdk-python) | Use the Agent SDK when you need multi-agent orchestration, in-process MCP servers, or the full agentic eval loop. For a single-agent CLI demo, the Agent SDK is over-engineered and introduces conceptual noise. The direct Messages API is cleaner to reason about and document. |
| click | argparse (stdlib) | Use argparse if you want zero dependencies. For a portfolio piece, click's decorator syntax is cleaner in the README and produces better `--help` output with no extra effort. |
| rich | colorama / termcolor | Use colorama for minimal color on Windows-only projects. Rich is a strict superset: it handles color, layout, live updates, and spinners. colorama cannot produce the multi-section investigation display this project needs. |
| python-dotenv | os.environ only | Use bare `os.environ` if the evaluator is expected to set the key externally. python-dotenv makes local development frictionless and is the standard pattern for Python apps that read API keys. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| LangChain / LangGraph | Adds 50+ transitive dependencies, abstracts away the tool use loop this project is trying to demonstrate, and produces unreadable agent traces for someone learning the pattern. The "Product Learnings" section of the README requires understanding what happens at each step — LangChain makes that harder, not easier. | anthropic SDK directly |
| Claude Agent SDK | Designed for production multi-agent systems with MCP and eval loops. Using it for a five-tool single-agent CLI is like using Kubernetes to run a shell script. It also changes the mental model (agents, tasks, sessions) rather than teaching the raw messages/tool_use loop. | anthropic SDK `messages.create()` directly |
| OpenAI SDK or litellm | Project is explicitly about Claude and tool use. Using an abstraction layer defeats the purpose of demonstrating Claude API understanding. | anthropic SDK |
| Typer | Built on click with type-hint magic. Fine for larger CLIs but adds a layer of indirection over click's already-simple API. Overkill for a single command entrypoint. | click |
| Pydantic for tool schemas | Useful in production for schema validation, but for five hardcoded simulated tools, Pydantic adds dependency weight and complexity. JSON schema dicts inline in the tool definitions are sufficient and easier to read in a README walkthrough. | Plain Python dicts for `input_schema` |
| asyncio / aiohttp | The Anthropic SDK supports async, but for a sequential 5-7 step investigation loop, synchronous calls are simpler, easier to trace, and sufficient. Async would only matter for parallel tool execution, which this scenario doesn't need. | Synchronous `client.messages.create()` |

## Stack Patterns by Variant

**If the investigation needs parallel tool calls (future extension):**
- Switch `client.messages.create()` to `await client.messages.create()` with `asyncio.run()`
- Claude already returns multiple `tool_use` blocks in a single response — execute them concurrently with `asyncio.gather()`
- Keep everything else the same

**If a second scenario is added later:**
- Keep all scenario data in `data/scenarios.py` as a dict keyed by scenario ID
- Pass scenario ID through click as an option: `--scenario db-pool-exhaustion`
- No architecture change needed

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| anthropic 0.84.0 | Python 3.9–3.14 | No conflicts with rich or click |
| rich 14.3.3 | Python 3.8–3.14 | Uses `markup` and `console` APIs stable since rich 10.x |
| click 8.3.1 | Python >=3.10 | Python 3.11+ satisfies this requirement |
| python-dotenv 1.0.1 | Python 3.8+ | No conflicts |

## The Agentic Loop Pattern (Critical Context)

The core implementation follows this pattern using the anthropic SDK:

```
1. Define tools as JSON schema dicts (name, description, input_schema)
2. Send initial user message + tools to messages.create()
3. If response.stop_reason == "tool_use":
   a. Extract tool_use blocks from response.content
   b. Execute each tool (lookup in scenarios.py)
   c. Append assistant message (response.content) to history
   d. Append user message with tool_result blocks to history
   e. Call messages.create() again with accumulated history
4. If response.stop_reason == "end_turn": display final summary
```

This loop is the entire project. The anthropic SDK returns native `ToolUseBlock` and `TextBlock` objects — no string parsing required.

## Sources

- [anthropic PyPI](https://pypi.org/project/anthropic/) — version 0.84.0 confirmed current (Feb 2026)
- [Anthropic Tool Use Docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) — loop pattern and tool_use content blocks (MEDIUM confidence — official docs, WebSearch verified)
- [rich PyPI / readthedocs](https://rich.readthedocs.io/en/latest/introduction.html) — version 14.3.3 confirmed (Feb 2026)
- [click PyPI](https://pypi.org/project/click/) — version 8.3.1, Python >=3.10 requirement confirmed
- [python-dotenv PyPI](https://pypi.org/project/python-dotenv/) — version 1.0.1 standard

---
*Stack research for: Grafana Investigation Agent — Python CLI AI agent with Claude tool use and rich terminal output*
*Researched: 2026-03-06*
