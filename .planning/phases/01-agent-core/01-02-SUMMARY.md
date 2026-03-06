---
phase: 01-agent-core
plan: "02"
subsystem: tools
tags: [python, observability, claude-api, tool-schemas, handlers, dispatcher]

requires:
  - phase: 01-agent-core plan 01
    provides: SCENARIOS dict in data/scenarios.py — all observability data consumed by handlers

provides:
  - TOOL_DEFINITIONS list in tools/definitions.py — five Claude API tool schemas ready for the tools parameter
  - DISPATCHER dict in tools/handlers.py — routes tool name strings to callable handler functions
  - Five handler functions: check_service_health, query_logs, get_metrics, list_recent_deployments, get_related_alerts

affects: [agent-loop]

tech-stack:
  added: []
  patterns:
    - "DISPATCHER pattern: dict[str, callable] maps tool name strings to handler functions — loop.py calls DISPATCHER[tool_name](**tool_inputs)"
    - "Graceful unknown-service: every handler checks service_name not in SCENARIOS and returns error + available_services list"
    - "Tool descriptions describe WHAT is returned and WHEN relevant — no sequential or ordering language"

key-files:
  created:
    - tools/__init__.py
    - tools/definitions.py
    - tools/handlers.py
  modified: []

key-decisions:
  - "Handler functions accept but do not filter optional params (severity, time_range, status) — data is pre-curated for the scenario, filtering adds complexity without value"
  - "get_metrics returns available_metrics list on unknown metric_name — mirrors unknown-service pattern for consistent graceful errors"

patterns-established:
  - "DISPATCHER[tool_name](**tool_inputs) — loop.py dispatch pattern, no if/elif chains"
  - "SCENARIOS[service][dimension] access — handlers read directly, return plain dict slices"

requirements-completed: [TOOL-01, TOOL-02, TOOL-03, TOOL-04, TOOL-05, TOOL-06]

duration: 3min
completed: 2026-03-06
---

# Phase 01 Plan 02: Tools Layer Summary

**Five Claude API tool schemas and handler functions with DISPATCHER registry — graceful unknown-service and unknown-metric errors on every path**

## Performance

- **Duration:** ~3 min
- **Started:** 2026-03-06T12:59:05Z
- **Completed:** 2026-03-06T13:00:00Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Created tools/definitions.py with TOOL_DEFINITIONS — five schema dicts ready for the Claude API `tools` parameter
- Created tools/handlers.py with five handler functions and DISPATCHER dict
- All handlers return plain Python dicts (json.dumps-able); graceful error response on unknown service or unknown metric

## Task Commits

Each task was committed atomically:

1. **Task 1: Create tools/definitions.py with five Claude API tool schemas** - `fe870ac` (feat)
2. **Task 2: Create tools/handlers.py with five handler functions and DISPATCHER** - `7558df6` (feat)

## Files Created/Modified
- `tools/__init__.py` - Empty file making tools a Python package
- `tools/definitions.py` - TOOL_DEFINITIONS list with five Claude API tool schemas
- `tools/handlers.py` - Five handler functions + DISPATCHER registry, imports from data.scenarios

## Decisions Made
- Handler functions accept but do not filter optional params — pre-curated scenario data makes filtering unnecessary; kept handlers simple
- Unknown metric returns error + available_metrics list, mirroring the unknown-service pattern for consistency

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `from tools.definitions import TOOL_DEFINITIONS` and `from tools.handlers import DISPATCHER` both work
- agent/loop.py can import both and begin the agent loop implementation (plan 01-03)
- DISPATCHER routes all five tool names to tested handlers

---
*Phase: 01-agent-core*
*Completed: 2026-03-06*
