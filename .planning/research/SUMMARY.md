# Project Research Summary

**Project:** Grafana Investigation Agent — AI Agent CLI Portfolio Project
**Domain:** Python CLI AI agent with observability simulation (Claude tool use)
**Researched:** 2026-03-06
**Confidence:** HIGH

## Executive Summary

This is a portfolio CLI project that demonstrates an autonomous AI investigation agent, directly modeled after Grafana's Assistant Investigations product. The agent accepts a natural-language question about a service issue, then uses Claude's tool-use API to autonomously select and sequence calls to five observability tools (covering the MELT stack: metrics, events/logs, traces) before synthesizing a structured Root Cause / Evidence / Impact / Actions report. The entire loop is built with the raw Anthropic SDK — no LangChain, no abstraction layer — so the mechanics of tool calling are fully visible and auditable, which is the core portfolio signal.

The recommended approach is a minimal, tightly scoped build: one internally consistent investigation scenario (DB pool exhaustion affecting checkout service), five hardcoded tool handlers returning signal-dense data, and a while-loop agent that accumulates the full conversation history across 5-7 Claude API calls. The stack is Python 3.11, anthropic SDK 0.84.0, rich 14.3.3, and click 8.3.1 — all stable, low-dependency choices. The terminal output should show each step arriving in real time via Rich panels and spinners, mirroring Grafana's live activity log UX.

The key risk is implementation correctness around the Claude API's strict conversation structure rules: message history must alternate roles without interruption, all tool results for a given turn must be batched into a single user message, and every tool_result must carry the exact tool_use_id from the originating block. A secondary risk is behavioral: if the system prompt or tool descriptions don't actively constrain Claude, the agent will call all five tools unconditionally rather than demonstrating the evidence-based drill-down that the project is supposed to showcase. Both risks are fully preventable by following the patterns documented in ARCHITECTURE.md and PITFALLS.md.

## Key Findings

### Recommended Stack

The stack is intentionally minimal. The anthropic SDK handles the agentic loop natively — returning `ToolUseBlock` and `TextBlock` objects without string parsing — making it the only valid choice for a project that aims to demonstrate how tool-use agents work at the API level. `rich` is the de-facto Python terminal UI library and provides everything needed: spinners, colored panels, live output, and structured tables. `click` keeps the CLI entry point to a single decorator. `python-dotenv` is standard for API key loading. No framework (LangChain, LangGraph, CrewAI, Claude Agent SDK) belongs here — they obscure the loop mechanics that are the entire point.

**Core technologies:**
- Python 3.11+: Runtime — 3.11 is the safe baseline; fastest CPython, best error messages, full dependency compatibility
- anthropic 0.84.0: Claude API client — native tool_use blocks, idiomatic agentic loop, no JSON parsing required
- rich 14.3.3: Terminal UI — spinners, panels, live output; the only choice for a multi-section real-time display
- click 8.3.1: CLI entry point — single decorator, clean `--help`, minimal code for a single-command tool
- python-dotenv 1.0.1: API key loading from `.env` — standard pattern, eliminates shell export friction

### Expected Features

The MVP is well-defined. A hiring panel at Grafana Labs will verify: (1) the LLM genuinely selects tools, not a script; (2) the investigation builds evidence across 5-7 steps; (3) tools cover the MELT observability stack; (4) output appears in real time; and (5) the README reflects PM-level product thinking. Missing any of these signals the project is incomplete.

**Must have (table stakes):**
- Genuine agent loop — Claude selects and sequences tools autonomously, not a deterministic pipeline
- Multi-step tool chaining — 5-7 API calls building from broad health check to root cause confirmation
- 5 MELT-stack observability tools — `get_service_health`, `query_logs`, `query_metrics`, `get_deployments`, `get_alerts`
- One coherent DB pool exhaustion scenario — internally consistent timestamps and values (connection pool spike at 14:23, logs at 14:24, deploy at 14:20)
- CLI entry point — `python investigate.py "Why is checkout slow?"` working on first run
- Real-time Rich terminal output — spinner between calls, tool results printed as they arrive
- Structured final report — Root Cause / Evidence / Impact / Recommended Actions sections
- README with product thinking and Product Learnings section
- Graceful handling of unknown service queries

**Should have (competitive):**
- Agent reasoning visible in output — print Claude's chain-of-thought between tool calls, mirrors Grafana's activity log
- Confidence score in final report — even heuristic (corroborating signals found / total checked), mirrors Grafana Investigations output
- Architecture mapping in README — explicit mapping of CLI components to Grafana Assistant components (Lead Investigator, Specialist Agents)
- "Product Learnings" section — PM-level reflection on agent UX tradeoffs, tool design decisions, failure modes

**Defer (v2+):**
- Second investigation scenario — one scenario executed perfectly beats multiple shallow ones
- Real API integrations — adds auth complexity and setup friction with no portfolio benefit
- Web UI, test suite, Docker, persistent memory, streaming token output

### Architecture Approach

The architecture is a clean four-layer stack: Entry (click CLI) → Agent (while-loop calling Claude API) → Tool Registry (dict-dispatched handlers reading scenario data) → Output (Rich panels and summary renderer). The agent layer is the entire project — `agent/loop.py` is the file a reviewer will read to evaluate technical depth. Tool handlers are pure functions with no side effects; display is injected as a parameter so the loop stays testable. The build order is deliberately bottom-up: scenario data first, then tools, then loop, then UI, then CLI entry point.

**Major components:**
1. `investigate.py` — CLI entry point; accepts query, bootstraps display, calls agent loop, renders summary
2. `agent/loop.py` — Core while-loop; accumulates messages, calls Claude API, dispatches tool calls, checks stop_reason, terminates on end_turn
3. `tools/` — Tool registry (`TOOL_HANDLERS` dict) + five handler files; pure functions reading from scenario data
4. `data/scenarios.py` — Single source of truth for all simulated observability data; all timestamps causally consistent
5. `ui/display.py` / `ui/summary.py` — Rich output during loop execution and structured final report rendering

### Critical Pitfalls

1. **Not checking `stop_reason`** — Always gate tool execution on `stop_reason == "tool_use"`; handle `end_turn`, `max_tokens`, and `stop_sequence` explicitly. Checking only content block types causes silent failures on truncated responses.
2. **Malformed message history** — All tool results for a single turn must go into one user message as a list; never split results across multiple messages, never insert extra user messages between assistant tool_use and tool_result turns. API will raise "tool_use ids found without tool_result blocks" errors.
3. **Missing `tool_use_id`** — Always pass the exact `block.id` from each tool_use block through to the corresponding tool_result. Hardcoded IDs break when Claude makes parallel tool calls.
4. **No loop termination guard** — Add a hard cap (`MAX_TURNS = 10`) with a clear RuntimeError on breach. Without it, bad tool output or ambiguous scenario data can cause indefinite loops and runaway API costs.
5. **Agent calls all tools unconditionally** — Tool descriptions must specify when NOT to call a tool; the system prompt must enforce triage-style reasoning; scenario data must make 3 of 5 services clearly healthy to give Claude genuine reason to skip them.

## Implications for Roadmap

Based on research, the build has clear bottom-up dependencies with no architectural ambiguity. Three phases are sufficient.

### Phase 1: Foundation — Scenario Data, Tools, and Agent Loop

**Rationale:** Everything else depends on the agent loop working correctly. Data must exist before tools can be written; tools must exist before the loop can dispatch them. The most critical pitfalls (message history structure, stop_reason handling, tool_use_id threading, loop termination guard) are all loop implementation issues — they must be solved before UI or CLI work begins.

**Delivers:** A working end-to-end investigation in a terminal with print() output — no Rich UI yet. The agent receives a query, makes 5-7 tool calls autonomously, and produces a raw text summary.

**Addresses (from FEATURES.md):**
- Genuine agent loop (P1)
- 5 MELT-stack observability tools (P1)
- One coherent DB pool exhaustion scenario (P1)
- Graceful unknown-service handling (P1)

**Avoids (from PITFALLS.md):**
- Pitfall 1: stop_reason handling — baked into loop from the start
- Pitfall 2: malformed message history — verified before any UI work
- Pitfall 3: no loop termination guard — MAX_TURNS set on day one
- Pitfall 6: missing tool_use_id — threaded correctly before parallel tool calls are added
- Pitfall 8: agent calls all tools — system prompt and tool descriptions written alongside tool schemas

**Build order within phase:** `data/scenarios.py` → `tools/*.py` + `tools/__init__.py` → `agent/loop.py` with raw print() → verify loop with multi-tool-call test before proceeding.

### Phase 2: Terminal UI and CLI Entry Point

**Rationale:** Once the loop is verified correct, the Rich UI is a pure presentation layer — it does not affect agent behavior. Building UI second keeps the loop logic clean and avoids coupling display concerns to business logic during the most critical phase.

**Delivers:** `rich` real-time output during investigation (spinner, tool call panels, agent reasoning text), structured final summary panel, and the `click` CLI entry point that makes the project runnable as `python investigate.py "..."`.

**Addresses (from FEATURES.md):**
- Real-time Rich terminal output (P1)
- CLI entry point (P1)
- Structured final report — Root Cause / Evidence / Impact / Actions (P1)
- Agent reasoning visible in output (P2)
- Confidence score in final report (P2)

**Uses (from STACK.md):** rich 14.3.3 (`Live`, `Panel`, `Spinner`, `Syntax`), click 8.3.1

**Avoids (from PITFALLS.md):**
- Pitfall 7: streaming + Rich JSON accumulation — use non-streaming by default; Rich spinners between complete responses are sufficient and far simpler
- UX pitfalls: no silent hang, no raw JSON dumps, no partial summary on still-running agents

### Phase 3: README and Product Artifacts

**Rationale:** Product Learnings cannot be written speculatively — they must be grounded in actual observed agent behavior. The README is the last deliverable, written after the author has seen what Claude gets right, where it made unexpected choices, and what tool design decisions mattered. The architecture mapping section (CLI components to Grafana Assistant components) is also most accurate after the build is complete.

**Delivers:** Complete README with product context, Product Learnings section, architecture mapping, and clear setup instructions (`pip install -r requirements.txt` + `python investigate.py "..."`).

**Addresses (from FEATURES.md):**
- README with product thinking (P1)
- Architecture mapping in README (P2)
- Product Learnings section (differentiator)

### Phase Ordering Rationale

- **Data before tools before loop:** Tools are pure functions of scenario data; the loop dispatches tools. The dependency chain is strict and sequential.
- **Loop before UI:** The loop is the hardest part and the one with the most correctness constraints. UI is additive. Mixing them adds debugging complexity.
- **README last:** Product Learnings is the highest-value PM signal in the project and requires real build experience to write honestly. Writing it last ensures it reflects actual observations, not speculation.
- **No research phase needed:** All patterns are well-documented in official Anthropic sources. The agentic loop, tool registry dispatch, and Rich terminal patterns are all established with working code examples.

### Research Flags

Phases with standard patterns (skip deeper research):
- **Phase 1 (Loop + Tools):** Canonical pattern documented in official Anthropic docs with code examples. ARCHITECTURE.md and PITFALLS.md provide sufficient implementation guidance.
- **Phase 2 (UI + CLI):** Rich and click are extensively documented; patterns are standard.
- **Phase 3 (README):** No research needed — this is authoring from build experience.

No phases need `/gsd:research-phase` during planning. The research conducted is comprehensive and directly actionable.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All versions verified via PyPI and official Anthropic docs; compatibility confirmed across packages |
| Features | HIGH | Grounded in public Grafana Assistant Investigations docs + explicit PROJECT.md constraints |
| Architecture | HIGH | Canonical agentic loop pattern from official Anthropic engineering sources; no ambiguity |
| Pitfalls | HIGH | Based on official API docs with explicit error messages and community-confirmed failure modes |

**Overall confidence:** HIGH

### Gaps to Address

- **Tool description wording:** The exact phrasing of tool descriptions determines whether Claude demonstrates evidence-based triage or brute-force tool calling. This requires iteration during Phase 1 — write initial descriptions, run the agent, inspect the trace, revise. No external research needed, but plan for 2-3 iteration cycles.
- **System prompt tuning:** Same as above. The system prompt must balance "be thorough" with "don't call tools for healthy services." Observed behavior during testing is the only reliable signal.
- **Confidence score heuristic:** FEATURES.md notes this should be derived from corroborating signals found vs. total signals checked. The exact formula is unspecified — define it pragmatically after the loop is stable.

## Sources

### Primary (HIGH confidence)
- [Anthropic Tool Use Docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) — agentic loop pattern, tool_use content blocks
- [Anthropic: How to implement tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use) — message history structure, stop_reason handling
- [Anthropic: Advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) — parallel tool calls, tool_use_id requirements
- [Anthropic: Handling stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) — stop_reason enum values
- [Grafana Assistant Investigations — Public Preview](https://grafana.com/whats-new/2025-10-08-introducing-assistant-investigations--now-in-public-preview/) — product feature reference
- [Grafana Assistant GA blog post](https://grafana.com/blog/grafana-assistant-ga-assistant-investigations-preview/) — agent workflow detail
- anthropic PyPI (0.84.0), rich PyPI (14.3.3), click PyPI (8.3.1) — version confirmation

### Secondary (MEDIUM confidence)
- [Temporal: Agentic Loop with Claude and Tool Calling](https://docs.temporal.io/ai-cookbook/agentic-loop-tool-call-claude-python) — loop pattern, verified against official docs
- [Claude Code GitHub Issue #26171](https://github.com/anthropics/claude-code/issues/26171) — real-world infinite loop observation

---
*Research completed: 2026-03-06*
*Ready for roadmap: yes*
