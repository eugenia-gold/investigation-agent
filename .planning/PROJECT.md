# Grafana Investigation Agent

## What This Is

A portfolio project for a PM (AI) role at Grafana Labs. It demonstrates understanding of how Grafana Assistant Investigations works under the hood — specifically its agentic, multi-step investigation workflow where an LLM autonomously decides which tools to call, chains results across observability data sources, and synthesizes a root cause analysis. Built as a well-scoped CLI demo with realistic simulated data, a clean README, and thoughtful "Product Learnings" documentation.

## Core Value

A realistic AI agent loop that mirrors Grafana Assistant's investigation pattern — the agent must make genuine multi-step decisions (not just call all tools), so the README's product learnings are grounded in real implementation experience.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Agent loop using Claude API tool use / function calling
- [ ] 5 observability tools with realistic simulated data (service health, logs, metrics, deployments, alerts)
- [ ] One coherent investigation scenario (checkout-service DB connection pool exhaustion)
- [ ] CLI entry point: `python investigate.py "Why is checkout slow?"`
- [ ] Rich terminal output: colored, real-time step display as agent works
- [ ] Structured investigation summary (Root Cause, Evidence, Impact, Recommended Actions)
- [ ] README with product thinking and "Product Learnings" section
- [ ] Graceful handling of unknown services

### Out of Scope

- Web UI — CLI only, no frontend
- Real data sources or API integrations — simulated data only
- Database or persistence layer — stateless
- Authentication — not applicable
- Docker/deployment — local pip install only
- Tests — not worth time for portfolio piece

## Context

- Portfolio project targeting PM (AI) role at Grafana Labs
- Primary goal: learning and deeply understanding the agent loop pattern as it's built
- The README and product thinking matter more than code elegance
- Grafana Assistant Investigations uses specialized AI agent "swarms" — this project implements the core pattern in miniature
- The investigation must feel like a real SRE workflow: start broad, find anomaly, drill down, correlate, conclude — NOT just call all tools and dump results
- Agent should complete in 15-30 seconds with 5-7 API calls

## Constraints

- **Tech Stack**: Python 3.11+, Anthropic Claude API (claude-sonnet-4-20250514), `rich` for terminal UI, `click` for CLI — no alternatives
- **Data**: All observability data is hardcoded in `data/scenarios.py` — no real integrations
- **Scope**: No over-engineering; README impact > code sophistication

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Claude native tool use (not string parsing) | API returns structured tool_use blocks — parsing would be brittle and miss the point | — Pending |
| Single coherent scenario (DB pool exhaustion) | One tight story is more compelling than multiple loose ones | — Pending |
| `rich` library for terminal output | Real-time colored output mirrors production observability UX | — Pending |
| Simulated data in separate scenarios.py | Easy to extend with new scenarios later | — Pending |

---
*Last updated: 2026-03-06 after initialization*
