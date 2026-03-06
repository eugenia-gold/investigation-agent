# Grafana Investigation Agent

An AI-powered multi-step incident investigation tool inspired by Grafana Assistant

---

## Why I Built This

Grafana Assistant Investigations uses specialized AI agents to analyze observability data during incidents — querying metrics, logs, traces, and deployment history to synthesize a root cause without requiring the on-call engineer to do that correlation manually. The architectural pattern that makes this work is the same one behind modern AI agents: an LLM decides which tools to call, chains evidence across data sources across multiple turns, and synthesizes a root cause when it has enough signal. I built this project to implement that pattern in miniature — a working agent loop that mirrors Grafana's investigation flow using Claude's native tool use API, so I could reason from the inside about where the real design tradeoffs live.

---

## Demo

```
$ python investigate.py "Why is the checkout service slow?"

Investigation started...

Step 1: Checking checkout-service health...
  → Status: DEGRADED | p99 Latency: 2400ms | Error Rate: 4.2%

Step 2: Querying error logs for checkout-service...
  → Found 47 errors in last hour
  → Key pattern: "Connection timeout to database-primary (pool exhausted)"

Step 3: Checking database-primary connection metrics...
  → DB connections: 150/150 (SATURATED)

Step 4: Checking recent deployments...
  → checkout-service v2.14.3 deployed 2h ago: "Added batch order processing"

Step 5: Checking related alerts...
  → 3 active alerts across checkout-service and database-primary

╭─────────────────────────────────────────────────────────────────────────╮
│                        Investigation Summary                            │
╰─────────────────────────────────────────────────────────────────────────╯

Root Cause
checkout-service v2.14.3 batch processing exhausts DB connection pool

Evidence
• checkout-service health DEGRADED: p99 latency 2400ms, 4.2% error rate
• 47 errors in last hour — "Connection timeout to database-primary (pool exhausted)"
• database-primary connections at 150/150 (SATURATED)
• checkout-service v2.14.3 deployed 2h ago: "Added batch order processing"
• 3 active alerts corroborating degradation across both services

Impact
checkout-service degraded; payment-service healthy (confirming blast radius)

Recommended Actions
1. Roll back checkout-service to v2.14.2 or disable batch processing feature flag
2. Increase database-primary connection pool limit as short-term mitigation
3. Add connection pool monitoring alert at 80% threshold
```

---

## How It Works

### Agent Loop

```mermaid
flowchart TD
    A[User query] --> B[Claude API + tool definitions]
    B --> C{stop_reason?}
    C -->|tool_use| D[Execute tool handler]
    D --> E[Append result to history]
    E --> B
    C -->|end_turn| F[Render summary panel]
```

Claude receives the user's query and a set of tool definitions. When it decides to call a tool, the loop executes the handler, appends the result to conversation history, and calls the API again with the updated context. This continues until Claude stops requesting tools and returns a final synthesis — at which point the summary panel renders.

### Component-to-Grafana Mapping

This project implements the same conceptual layers as Grafana Assistant. The mapping below is the architecture: each component here corresponds to a real component in Grafana's investigation system.

| This Project | Grafana Assistant Equivalent |
|---|---|
| `agent/loop.py` while-loop | Investigation orchestrator / coordinator agent |
| `tools/definitions.py` schemas | Tool definitions received by the agent swarm |
| `tools/handlers.py` functions | Specialized agents (metrics agent, logs agent, etc.) |
| `data/scenarios.py` | Datasources (Prometheus, Loki, Tempo) |
| `ui/display.py` step output | Investigation timeline / step-by-step UI |
| `ui/summary.py` panel | Investigation summary card |
| `agent/prompts.py` SYSTEM_PROMPT | Agent instructions / persona |

---

## The Investigation Scenario

The simulated incident is a database connection pool exhaustion event on `checkout-service`, triggered by a batch order processing feature introduced in deployment v2.14.3 approximately two hours before the query. Three services participate in the scenario: `checkout-service` is degraded (p99 latency 2400ms, 4.2% error rate); `database-primary` is the root cause dependency (connection pool saturated at 150/150); and `payment-service` is a healthy bystander that provides a critical triage signal — the degradation is not payment-wide, so the blast radius is contained to the checkout path and its shared database. This three-service structure (degraded entry point + root-cause dependency + healthy bystander) is what enables the agent to make a genuine triage decision rather than enumerating tools exhaustively.

---

## Quick Start

```bash
git clone <repo-url>
cd grafana-investigation-agent
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=your-key-here
python investigate.py "Why is the checkout service slow?"
```

---

## Product Learnings

These are design decisions discovered during this build — not general AI agent advice.

### 1. Tool schemas are a product design problem, not an engineering one

The description field in `tools/definitions.py` — not the function name — determines whether Claude triages in the right order. Writing `check_service_health` with a description that makes broad triage the obvious first step required iterative testing: run agent, read the tool call trace, revise the description, repeat. With the wrong description, Claude called `query_logs` first and skipped the service health triage that establishes blast radius. In Grafana's system this maps directly to how specialized agent capabilities are described to the coordinator — the coordinator has no code to inspect, only descriptions.

### 2. One user message per turn is a non-obvious API constraint

The Claude API requires all tool results from a single assistant turn to be batched into ONE user message. `agent/loop.py` collects all `tool_results` in a list and appends them together before calling the API again. Sending each result as a separate message causes an API error. This constraint is invisible to the end user but shapes the entire loop architecture and is easy to get wrong on first implementation.

### 3. Keep the agent loop UI-free

An early design put Rich display code directly in the loop. The decision to route all output through an `on_tool_call` callback — with only `show_spinner` imported into `loop.py` — means the agent runs in any context (tests, scripts, alternative UIs) without modification. This is the same separation Grafana uses between its investigation engine and its rendering layer: the engine emits structured events; the UI layer decides what to render. The `on_tool_call=None` default also preserves the Phase 1 CLI fallback without breaking changes.

### 4. Scenario coherence drives reasoning quality

Five correlated signals across two services — DB saturation trend, connection timeout errors in logs, circuit breaker state, deployment timing, and active alert count — give the agent real evidence to chain. Weak correlations (unrelated services, generic error messages) produce hedged, non-committal root cause statements. Tool output richness, not tool count, drives investigation quality. A single well-constructed scenario produces better agent reasoning than three loose ones.

### What I'd build next

- **Investigation memory**: link related incidents by symptom fingerprint so the agent can surface "this pattern was seen before"
- **Confidence scoring**: weight the root cause confidence by number of corroborating signals (3 signals = medium confidence, 5 = high)
- **Multi-scenario support**: `--scenario` CLI flag to load different incident scenarios from `data/` without code changes

---

## Built With

- Python 3.11+
- [Anthropic Claude API](https://docs.anthropic.com/) — tool use / function calling
- [Rich](https://github.com/Textualize/rich) — terminal UI
- [Click](https://click.palletsprojects.com/) — CLI entry point
- [python-dotenv](https://github.com/theskumar/python-dotenv) — environment variable loading
