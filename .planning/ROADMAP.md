# Roadmap: Grafana Investigation Agent

## Overview

Build a realistic AI agent CLI in three tight phases: first get the core loop and tools working correctly (the hardest part), then add Rich terminal UI and the CLI entry point, then write the README and product artifacts that make this a portfolio piece. Each phase delivers something complete and verifiable before the next phase begins.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Agent Core** - Scenario data, five observability tools, and working agent loop with correct Claude API mechanics (completed 2026-03-06)
- [x] **Phase 2: Terminal UX and CLI** - Rich real-time output, structured summary panel, and click entry point (completed 2026-03-06)
- [x] **Phase 3: README and Product Artifacts** - Product Learnings, architecture mapping, and setup documentation (completed 2026-03-06)

## Phase Details

### Phase 1: Agent Core
**Goal**: The agent receives a natural-language query, autonomously selects and sequences tool calls, and produces a root cause conclusion — demonstrating correct Claude API mechanics before any UI is added
**Depends on**: Nothing (first phase)
**Requirements**: LOOP-01, LOOP-02, LOOP-03, LOOP-04, LOOP-05, LOOP-06, TOOL-01, TOOL-02, TOOL-03, TOOL-04, TOOL-05, TOOL-06, DATA-01, DATA-02, DATA-03, DATA-04, DATA-05, DATA-06, DATA-07
**Success Criteria** (what must be TRUE):
  1. Running `python investigate.py "Why is checkout slow?"` (or equivalent test invocation) causes the agent to make 5-7 Claude API calls and print a raw text root cause conclusion without crashing
  2. The agent calls tools selectively — it does not exhaustively call all five tools unconditionally — demonstrating evidence-based triage behavior
  3. Tool results for a single turn are batched into one user message; the conversation history alternates roles correctly across all turns
  4. A query for an unknown service name returns a graceful message rather than a KeyError or traceback
  5. The loop terminates on `stop_reason == "end_turn"` and enforces a MAX_TURNS guard that prevents infinite execution
**Plans**: 3 plans

Plans:
- [ ] 01-01-PLAN.md — Scenario data (`data/scenarios.py`) — three services with internally consistent DB pool exhaustion story
- [ ] 01-02-PLAN.md — Tool handlers (`tools/handlers.py`) and schemas (`tools/definitions.py`) — five handlers with graceful unknown-service handling
- [ ] 01-03-PLAN.md — Agent loop (`agent/loop.py`) — while-loop with stop_reason branching, history accumulation, tool dispatcher, MAX_TURNS guard

### Phase 2: Terminal UX and CLI
**Goal**: The investigation runs as a polished CLI command with real-time Rich terminal output and a structured final summary panel
**Depends on**: Phase 1
**Requirements**: UX-01, UX-02, UX-03, UX-04, UX-05, CLI-01, CLI-03, CLI-04
**Success Criteria** (what must be TRUE):
  1. Running `python investigate.py "Why is the checkout service slow?"` produces colored, real-time step output as the agent works — not buffered until the end
  2. Each step displays a human-readable summary of the tool call and key finding, not raw JSON
  3. The final output shows a structured panel with Root Cause, Evidence, Impact, and Recommended Actions sections
  4. `.env.example` and `requirements.txt` with pinned versions exist, and the project runs from a fresh clone with `pip install -r requirements.txt` + setting the API key
**Plans**: 2 plans

Plans:
- [ ] 02-01-PLAN.md — Rich display layer (`ui/display.py`) and agent/loop.py callback wiring — spinner, colored step output, on_tool_call hook
- [ ] 02-02-PLAN.md — Summary renderer (`ui/summary.py`), Click CLI entry point (`investigate.py`), `.env.example`, `requirements.txt`

### Phase 3: README and Product Artifacts
**Goal**: The project is self-contained and communicates product thinking clearly to a Grafana Labs hiring panel
**Depends on**: Phase 2
**Requirements**: CLI-02
**Success Criteria** (what must be TRUE):
  1. The README contains "Why I Built This", "How It Works" with architecture mapping to Grafana Assistant components, "Quick Start", and "Product Learnings" sections
  2. The Product Learnings section reflects actual observed agent behavior — specific tool design decisions that mattered, unexpected agent choices, and UX tradeoffs discovered during the build
**Plans**: 1 plan

Plans:
- [ ] 03-01-PLAN.md — README.md — all eight sections, Mermaid flow diagram, component-to-Grafana mapping table, Product Learnings grounded in real build decisions

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Agent Core | 3/3 | Complete   | 2026-03-06 |
| 2. Terminal UX and CLI | 2/2 | Complete   | 2026-03-06 |
| 3. README and Product Artifacts | 1/1 | Complete   | 2026-03-06 |
