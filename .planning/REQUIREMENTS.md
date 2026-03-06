# Requirements: Grafana Investigation Agent

**Defined:** 2026-03-06
**Core Value:** A realistic AI agent loop that mirrors Grafana Assistant's investigation pattern — genuine multi-step triage decisions, not tool enumeration

## v1 Requirements

### Agent Loop

- [x] **LOOP-01**: Agent loop uses Claude Messages API tool-use natively (structured `tool_use` blocks, not string parsing)
- [x] **LOOP-02**: Loop branches on `stop_reason`: `tool_use` → execute tools and continue; `end_turn` → extract summary and exit
- [x] **LOOP-03**: Message history accumulates correctly across turns (all tool results in ONE user message per turn)
- [x] **LOOP-04**: Max iterations guard (15 rounds) prevents infinite loops
- [x] **LOOP-05**: Tool dispatcher registry maps tool names to handler functions
- [x] **LOOP-06**: System prompt instructs agent to investigate selectively (triage → drill-down), not call all tools exhaustively

### Observability Tools

- [x] **TOOL-01**: `check_service_health(service_name)` — returns status, latency p50/p99, error rate, uptime, last deploy, active alerts
- [x] **TOOL-02**: `query_logs(service_name, severity, time_range)` — returns log entries with timestamp, severity, message, trace_id, metadata
- [x] **TOOL-03**: `get_metrics(service_name, metric_name, time_range)` — returns timeseries datapoints, current value, threshold, is_breaching
- [x] **TOOL-04**: `list_recent_deployments(service_name, time_range)` — returns deploy history with version, who, when, change_summary
- [x] **TOOL-05**: `get_related_alerts(service_name, status)` — returns firing/resolved alerts with severity, started_at, message
- [x] **TOOL-06**: Tool schemas defined for Claude API (name, description, input_schema with required/optional params)

### Simulated Data

- [x] **DATA-01**: All scenario data in `data/scenarios.py` — one coherent DB pool exhaustion story
- [x] **DATA-02**: checkout-service health shows degraded, high p99 latency (2400ms), 4.2% error rate, active alert
- [x] **DATA-03**: checkout-service logs show DB connection timeout, circuit breaker OPEN messages
- [x] **DATA-04**: database-primary connection metric shows saturation trend (80 → 120 → 145 → 150 over 1h)
- [x] **DATA-05**: checkout-service v2.14.3 deployment 2h ago with "batch order processing" change summary
- [x] **DATA-06**: 3 correlated active alerts (checkout high latency, checkout error rate, DB connection pool)
- [x] **DATA-07**: Graceful response for unknown service names (not a crash or KeyError)

### Terminal UX

- [x] **UX-01**: Steps display in real-time as agent works (not buffered until end)
- [x] **UX-02**: Each step shows brief summary of tool call and key finding (not raw JSON)
- [x] **UX-03**: Color coding via `rich`: blue for tool calls, red/yellow for anomalous values, green for normal
- [x] **UX-04**: Final structured summary panel: Root Cause, Evidence, Impact, Recommended Actions
- [x] **UX-05**: Brief pause (0.5s) between steps for readability

### CLI + README

- [x] **CLI-01**: Entry point: `python investigate.py "Why is the checkout service slow?"`
- [x] **CLI-02**: README with "Why I Built This", "How It Works" (architecture description), "Quick Start", and "Product Learnings" sections
- [x] **CLI-03**: `.env.example` with `ANTHROPIC_API_KEY=your-key-here`
- [x] **CLI-04**: `requirements.txt` with pinned versions (anthropic==0.84.0, rich==14.3.3, click==8.3.1, python-dotenv)

## v2 Requirements

### Extended Scenarios

- Multiple investigation scenarios beyond DB pool exhaustion
- User-selectable scenario via CLI flag

### Enhanced Output

- `--verbose` flag to show Claude's reasoning text between tool calls
- Investigation saved to file (JSON or markdown)
- Confidence score derived from number of corroborating signals found

## Out of Scope

| Feature | Reason |
|---------|--------|
| Web UI | CLI only — spec explicitly prohibits |
| Real Grafana/Prometheus API integration | Simulated data only — no real integrations |
| Database or persistence | Stateless by design |
| Authentication | Not applicable |
| Docker/deployment | Local only — `pip install` + run |
| Tests | Not worth time for portfolio piece per spec |
| LangChain / Agent SDK | Would hide the mechanics this project is meant to demonstrate |
| Streaming output | Non-streaming + rich panels is simpler and sufficient |
| asyncio | Sequential 5-7 step investigation doesn't need it |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| LOOP-01 | Phase 1 | Complete |
| LOOP-02 | Phase 1 | Complete |
| LOOP-03 | Phase 1 | Complete |
| LOOP-04 | Phase 1 | Complete |
| LOOP-05 | Phase 1 | Complete |
| LOOP-06 | Phase 1 | Complete |
| TOOL-01 | Phase 1 | Complete |
| TOOL-02 | Phase 1 | Complete |
| TOOL-03 | Phase 1 | Complete |
| TOOL-04 | Phase 1 | Complete |
| TOOL-05 | Phase 1 | Complete |
| TOOL-06 | Phase 1 | Complete |
| DATA-01 | Phase 1 | Complete |
| DATA-02 | Phase 1 | Complete |
| DATA-03 | Phase 1 | Complete |
| DATA-04 | Phase 1 | Complete |
| DATA-05 | Phase 1 | Complete |
| DATA-06 | Phase 1 | Complete |
| DATA-07 | Phase 1 | Complete |
| UX-01 | Phase 2 | Complete |
| UX-02 | Phase 2 | Complete |
| UX-03 | Phase 2 | Complete |
| UX-04 | Phase 2 | Complete |
| UX-05 | Phase 2 | Complete |
| CLI-01 | Phase 2 | Complete |
| CLI-02 | Phase 3 | Complete |
| CLI-03 | Phase 2 | Complete |
| CLI-04 | Phase 2 | Complete |

**Coverage:**
- v1 requirements: 28 total
- Mapped to phases: 28
- Unmapped: 0 ✓

---
*Requirements defined: 2026-03-06*
*Last updated: 2026-03-06 after initial definition*
