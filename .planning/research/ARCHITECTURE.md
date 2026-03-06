# Architecture Research

**Domain:** CLI AI agent with tool use / function calling (Python)
**Researched:** 2026-03-06
**Confidence:** HIGH

## Standard Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Entry Layer                           │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  CLI (investigate.py / click)                        │   │
│  │  Parses user query → kicks off agent loop            │   │
│  └──────────────────────────┬───────────────────────────┘   │
└─────────────────────────────┼───────────────────────────────┘
                              │ query string
┌─────────────────────────────▼───────────────────────────────┐
│                       Agent Layer                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Agent Loop (agent/loop.py)                          │   │
│  │  - Builds messages array (conversation history)      │   │
│  │  - Calls Claude API with tools                       │   │
│  │  - Checks stop_reason: tool_use vs end_turn          │   │
│  │  - Dispatches tool calls → collects results          │   │
│  │  - Appends tool_result blocks → iterates             │   │
│  └───────────────┬──────────────────┬────────────────────┘  │
│                  │                  │                        │
│  ┌───────────────▼──┐  ┌────────────▼──────────────────┐    │
│  │  Tool Registry   │  │  Display / Progress           │    │
│  │  (tools/)        │  │  (ui/display.py)              │    │
│  │  Maps name →     │  │  Rich console, real-time      │    │
│  │  handler fn      │  │  step output                  │    │
│  └───────────────┬──┘  └───────────────────────────────┘    │
└──────────────────┼──────────────────────────────────────────┘
                   │ tool name + input
┌──────────────────▼──────────────────────────────────────────┐
│                       Tool Layer                             │
│  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌──────────┐  │
│  │ service_  │  │   logs    │  │  metrics  │  │  alerts  │  │
│  │  health   │  │           │  │           │  │          │  │
│  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘  └────┬─────┘  │
│        └──────────────┴──────────────┴─────────────┘         │
│                              │ reads from                     │
│  ┌───────────────────────────▼───────────────────────────┐   │
│  │  Scenario Data (data/scenarios.py)                    │   │
│  │  Hardcoded dict: service → metric/log/alert data      │   │
│  └───────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────┐
│                      Output Layer                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Summary Renderer (ui/summary.py)                    │   │
│  │  Root Cause / Evidence / Impact / Actions — rich     │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Notes |
|-----------|----------------|-------|
| `investigate.py` | CLI entry point. Accepts query, sets up Rich console, invokes agent loop, prints summary. | Uses `click`. One file, ~40 lines. |
| `agent/loop.py` | The core agentic loop. Maintains `messages` array. Calls Claude API. Dispatches tool calls. Checks `stop_reason`. Returns final text. | The most important file in the project. |
| `tools/__init__.py` | Tool registry. Maps tool name strings to handler functions. Returns Claude-formatted `tools` list (JSON Schema). | Clean dispatch: `TOOL_HANDLERS = {"get_service_health": get_service_health, ...}` |
| `tools/*.py` | One file per tool. Each function accepts structured `input` dict, reads from `data/scenarios.py`, returns a string or dict. | Pure functions — no side effects beyond reading data. |
| `data/scenarios.py` | Single source of truth for all simulated observability data. One scenario dict keyed by service name. | Hardcoded; realistic enough to tell the DB pool story. |
| `ui/display.py` | Real-time Rich output during agent execution. Called from the loop on each step. | Colored panels, spinners, tool call display. |
| `ui/summary.py` | Renders final structured investigation summary from agent's last response. | Parses agent text or accepts structured dict. |

## Recommended Project Structure

```
investigation-agent/
├── investigate.py          # CLI entry point (click command)
├── agent/
│   ├── __init__.py
│   └── loop.py             # Core agentic loop — the heart of the project
├── tools/
│   ├── __init__.py         # Tool registry + Claude tool schemas
│   ├── service_health.py   # Tool: check service status
│   ├── logs.py             # Tool: query recent log lines
│   ├── metrics.py          # Tool: fetch time-series metrics
│   ├── deployments.py      # Tool: check recent deploys
│   └── alerts.py           # Tool: list active alerts
├── data/
│   └── scenarios.py        # All hardcoded observability data
├── ui/
│   ├── __init__.py
│   ├── display.py          # Rich live output during agent run
│   └── summary.py          # Final investigation summary renderer
├── requirements.txt
└── README.md
```

### Structure Rationale

- **`agent/`:** Isolates the loop logic from everything else. A reader can understand the project by reading one file.
- **`tools/`:** Each tool is a separate file — adding a new tool means adding one file and one registry entry, with zero changes to the loop.
- **`data/`:** Separates the "what the agent knows" from "how the agent thinks." The scenario data can be swapped without touching agent logic.
- **`ui/`:** Separates presentation from logic. The loop calls display hooks; it does not build Rich panels itself.

## Architectural Patterns

### Pattern 1: The While-Loop Agent

**What:** The agent loop is a `while True` loop. Each iteration calls the Claude Messages API with the full accumulated `messages` array. If `stop_reason == "tool_use"`, dispatch tools, append results, and continue. If `stop_reason == "end_turn"`, extract final text and break.

**When to use:** Always, for any tool-use Claude agent. This is the canonical pattern per Anthropic documentation.

**Trade-offs:** Simple and transparent. Full conversation history grows with each round-trip. For this project (5-7 calls), context growth is negligible.

**Example:**
```python
# agent/loop.py
def run_agent(query: str, display) -> str:
    messages = [{"role": "user", "content": query}]

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=get_tools(),       # Claude-formatted tool schemas
            messages=messages,
        )

        # Always append the assistant turn to history
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            return extract_text(response)

        if response.stop_reason == "tool_use":
            tool_results = dispatch_tools(response.content, display)
            messages.append({"role": "user", "content": tool_results})
        # loop continues
```

### Pattern 2: Tool Registry Dispatch

**What:** A dict maps tool name strings to handler functions. The dispatcher iterates over `tool_use` blocks, looks up the handler, calls it with `block.input`, and builds `tool_result` blocks for the next API call.

**When to use:** Whenever you have more than 2 tools. Avoids if/elif chains in the loop body.

**Trade-offs:** Slightly more indirection, but the loop body stays clean and tools are independently testable.

**Example:**
```python
# tools/__init__.py
from tools.service_health import get_service_health
from tools.logs import query_logs
from tools.metrics import get_metrics
from tools.deployments import check_deployments
from tools.alerts import list_alerts

TOOL_HANDLERS = {
    "get_service_health": get_service_health,
    "query_logs": query_logs,
    "get_metrics": get_metrics,
    "check_deployments": check_deployments,
    "list_alerts": list_alerts,
}

def dispatch_tools(content_blocks, display) -> list:
    results = []
    for block in content_blocks:
        if block.type == "tool_use":
            handler = TOOL_HANDLERS.get(block.name)
            result = handler(block.input) if handler else "Unknown tool."
            display.show_tool_call(block.name, block.input, result)
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": str(result),
            })
    return results
```

### Pattern 3: Parallel Tool Results in One User Message

**What:** When Claude returns multiple `tool_use` blocks in a single response (parallel tool calls), all results must be sent back in a single `user` message as a list of `tool_result` objects — not as separate messages.

**When to use:** Always. The API requires this. Sending results in separate messages violates the role-alternation rule and causes API errors.

**Trade-offs:** Requires collecting all results before appending to `messages`. Worth it for correctness.

## Data Flow

### Agent Loop Flow

```
User query ("Why is checkout slow?")
    │
    ▼
messages = [{"role": "user", "content": query}]
    │
    ▼  (while True)
Claude Messages API call
    │  tools + full messages history
    ▼
response (stop_reason: "tool_use" | "end_turn")
    │
    ├── stop_reason == "tool_use"
    │       │
    │       ▼
    │   Append assistant turn to messages
    │       │
    │       ▼
    │   Dispatch each tool_use block → handler(input) → result string
    │       │
    │       ▼
    │   Append tool_results as single user message to messages
    │       │
    │       └── loop back to API call
    │
    └── stop_reason == "end_turn"
            │
            ▼
        Extract final text from response.content
            │
            ▼
        Render summary → print to terminal
```

### Key Data Flows

1. **Query to context:** User string enters as first `messages` element. Every API call includes the full accumulated `messages` array — Claude sees its own prior reasoning and all tool results.

2. **Tool result format:** Tool outputs flow back as `{"type": "tool_result", "tool_use_id": block.id, "content": str(result)}` in the `user` role. Claude uses these to decide next steps.

3. **Scenario data:** All five tool handlers read from `data/scenarios.py`. The scenario dict maps `service_name → {health, logs, metrics, deployments, alerts}`. Handlers filter and format the relevant slice.

4. **Display hooks:** The loop calls `display.show_tool_call(name, input, result)` after each tool execution, before appending to messages. Display is a side effect; it does not affect the messages array.

## Build Order

Components have clear dependencies — build in this order:

1. **`data/scenarios.py`** — No dependencies. Define the full checkout-service scenario data first. Everything else reads from this.
2. **`tools/*.py` + `tools/__init__.py`** — Depend only on `data/`. Implement and verify each tool handler returns sensible strings.
3. **`agent/loop.py`** — Depends on `tools/`. Implement the while-loop, API call, dispatch, and termination. Test with a raw `print()` before wiring up Rich UI.
4. **`ui/display.py`** — Implement Rich live output. Wire into `loop.py` via display hooks.
5. **`ui/summary.py`** — Implement the final summary renderer.
6. **`investigate.py`** — CLI entry point. Wire `click` command to `agent/loop.py` and `ui/summary.py`.

## Anti-Patterns

### Anti-Pattern 1: String Parsing Instead of Native Tool Use

**What people do:** Ask Claude to output JSON or structured text, then parse it with regex or `json.loads`.
**Why it's wrong:** Brittle. Misses the entire point of the API's `tool_use` block mechanism. Claude's tool calling is structured and reliable; string parsing introduces failure modes for no benefit.
**Do this instead:** Use the `tools` parameter in `client.messages.create`. Check `block.type == "tool_use"`. Access `block.name` and `block.input` directly.

### Anti-Pattern 2: Calling Tools From the System Prompt Description

**What people do:** Describe tools in the system prompt and ask Claude to "output a JSON tool call".
**Why it's wrong:** Same as above, plus it confuses Claude and wastes tokens on format enforcement.
**Do this instead:** Pass tool schemas via the `tools` parameter. Claude handles formatting automatically.

### Anti-Pattern 3: Rebuilding Messages Instead of Accumulating

**What people do:** Reconstruct the `messages` array from scratch on each iteration, losing prior context.
**Why it's wrong:** Claude loses visibility into its own prior reasoning and tool results. The agent can loop, repeat calls, or make contradictory decisions.
**Do this instead:** Append to a single `messages` list. Pass the full history on every API call.

### Anti-Pattern 4: Sending Each Tool Result as a Separate Message

**What people do:** `messages.append(result1)` then `messages.append(result2)` for parallel tool calls.
**Why it's wrong:** Violates role alternation (user/assistant/user must alternate). Causes API errors or unexpected behavior.
**Do this instead:** Collect all `tool_result` blocks into one list, then do a single `messages.append({"role": "user", "content": [result1, result2]})`.

### Anti-Pattern 5: No Loop Termination Guard

**What people do:** Trust Claude to always terminate cleanly.
**Why it's wrong:** Edge cases (bad tool output, unexpected model behavior) can cause infinite loops and runaway API spend.
**Do this instead:** Add a `max_iterations` counter (e.g., 15). If exceeded, break and return a partial result with a warning.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Anthropic Claude API | `anthropic.Anthropic().messages.create(...)` — synchronous HTTP | Use `claude-sonnet-4-20250514` per project constraints. Set `ANTHROPIC_API_KEY` env var. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| `loop.py` ↔ `tools/` | Direct function call via `TOOL_HANDLERS` dict | Loop never imports individual tool files — only the registry |
| `loop.py` ↔ `ui/display.py` | Display object passed as parameter to `run_agent()` | Keeps loop testable without Rich dependency |
| `tools/*.py` ↔ `data/scenarios.py` | Direct dict lookup | Tools are pure functions of scenario data |
| `investigate.py` ↔ `agent/loop.py` | Single function call: `run_agent(query, display)` | Entry point knows nothing about the loop internals |

## Sources

- [Anthropic: How to implement tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use) — HIGH confidence (official docs)
- [Temporal: Basic Agentic Loop with Claude and Tool Calling](https://docs.temporal.io/ai-cookbook/agentic-loop-tool-call-claude-python) — MEDIUM confidence (verified against official docs)
- [Anthropic: Advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) — HIGH confidence (official engineering post)
- [Anthropic: Building agents with the Claude Agent SDK](https://www.anthropic.com/engineering/building-agents-with-the-claude-agent-sdk) — HIGH confidence

---
*Architecture research for: Claude API tool-use agent loop (CLI AI investigation agent)*
*Researched: 2026-03-06*
