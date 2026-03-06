# Pitfalls Research

**Domain:** Claude API tool-use agent (CLI observability investigation agent)
**Researched:** 2026-03-06
**Confidence:** HIGH (based on official Anthropic documentation + verified community sources)

## Critical Pitfalls

### Pitfall 1: Broken Agent Loop — Not Checking `stop_reason`

**What goes wrong:**
The agent loop only fires tool execution when Claude's content contains a `tool_use` block, but never checks `stop_reason`. If Claude returns `end_turn` with no tools, the loop exits correctly by accident. If Claude returns `max_tokens` (truncated mid-tool-call), the code tries to execute a partial tool block and crashes or silently drops the call.

**Why it happens:**
Developers iterate over `response.content` looking for `type == "tool_use"` blocks and assume that's sufficient. The `stop_reason` field is overlooked because the happy path works without checking it.

**How to avoid:**
Always gate tool execution on `stop_reason == "tool_use"`. Handle the three other stop reasons explicitly:
- `end_turn` → extract final text and return
- `max_tokens` → raise an error or increase `max_tokens`
- `stop_sequence` → treat as `end_turn`

```python
if response.stop_reason == "tool_use":
    # execute tools
elif response.stop_reason == "end_turn":
    return response.content[0].text
elif response.stop_reason == "max_tokens":
    raise RuntimeError("Response truncated — increase max_tokens")
```

**Warning signs:**
- Agent silently returns empty output on some queries
- Occasional `AttributeError` when accessing `.text` on a tool_use block

**Phase to address:** Core agent loop implementation (Phase 1 / foundation)

---

### Pitfall 2: Malformed Message History — Wrong Conversation Structure

**What goes wrong:**
The API raises `"tool_use ids were found without tool_result blocks immediately after"` or silently misinterprets context. Common violations:
1. Inserting any extra `user` message between the assistant's `tool_use` response and the `tool_result` reply
2. Sending multiple separate user messages — one per tool result — when Claude called multiple tools in parallel
3. Placing text content before `tool_result` blocks in the content array

**Why it happens:**
The alternating `user/assistant` role contract is intuitive for plain chat but becomes non-obvious when a single turn must carry structured tool results. Developers often build the history incrementally and accidentally interleave messages.

**How to avoid:**
Follow the strict pattern:
```
messages = [
  {role: user, content: "original question"},         # turn 1
  {role: assistant, content: [tool_use_block, ...]},  # turn 2 (Claude's response — include ALL content blocks)
  {role: user, content: [tool_result, tool_result]},  # turn 3 (ALL results in ONE message)
]
```
Never split tool results across multiple user messages. Always append the full `response.content` list (not just tool blocks) as the assistant turn.

**Warning signs:**
- API error: `"tool_use ids were found without tool_result blocks"`
- Claude forgets earlier investigation context after tool calls

**Phase to address:** Core agent loop implementation (Phase 1 / foundation)

---

### Pitfall 3: No Loop Termination Guard — Infinite Agent Loops

**What goes wrong:**
The agent loop has no maximum iteration count. If Claude gets stuck — calling the same tool repeatedly, misinterpreting results, or oscillating between two tools — the process runs indefinitely, burning API tokens and hanging the CLI.

**Why it happens:**
The natural termination condition (`stop_reason == "end_turn"`) relies on Claude deciding it's done. In practice, Claude can get stuck if: tool outputs are ambiguous, the scenario data doesn't match what Claude expects, or tool descriptions imply Claude should keep searching.

**How to avoid:**
Add a hard iteration cap (e.g., 10 turns) with a clear error on breach:
```python
MAX_TURNS = 10
for turn in range(MAX_TURNS):
    response = client.messages.create(...)
    if response.stop_reason == "end_turn":
        break
    # ... handle tool_use
else:
    raise RuntimeError(f"Agent exceeded {MAX_TURNS} turns — possible loop")
```
For this project, 7 turns is a reasonable cap (5-7 API calls per spec).

**Warning signs:**
- `python investigate.py` hangs longer than 60 seconds
- Console shows the same tool being called repeatedly

**Phase to address:** Core agent loop implementation (Phase 1 / foundation)

---

### Pitfall 4: Tool Schema Design — Vague Descriptions Lead to Wrong Tool Selection

**What goes wrong:**
Claude calls the wrong tool, calls tools in the wrong order, or passes incorrect parameter values. The investigation feels like Claude is guessing rather than reasoning. For the observability scenario, this means Claude might call `get_metrics` before `get_service_health`, skipping the natural triage flow.

**Why it happens:**
Tool descriptions are written from the implementer's perspective ("returns metric data") rather than Claude's decision-making perspective ("use this when you need to understand resource consumption after identifying a suspect service"). Short descriptions are easy to write and pass basic testing but fail when tools are similar.

**How to avoid:**
Each tool description must answer: (1) what data it returns, (2) when Claude should call it vs. similar tools, (3) what parameters mean. For this project:

```json
{
  "name": "get_logs",
  "description": "Retrieve recent log entries for a specific service. Use this AFTER get_service_health identifies an unhealthy service, to find specific error patterns and stack traces. Returns last N log lines. Do NOT use this for metrics or deployment history."
}
```

Include a `description` on each parameter, not just the top-level tool.

**Warning signs:**
- Claude calls all 5 tools regardless of findings
- Investigation summary doesn't reflect a logical drill-down sequence
- Claude calls `get_metrics` and `get_logs` simultaneously on the first turn

**Phase to address:** Tool definition phase (Phase 1 / tool schema design)

---

### Pitfall 5: Tool Results Too Large — Context Window Bloat

**What goes wrong:**
Each tool result is appended to the conversation history and persists for all future API calls. If `get_logs` returns 200 log lines or `get_metrics` returns a dense time-series array, the context fills rapidly. After 3-4 tool calls, Claude has less room to reason and may start making worse decisions or hitting `max_tokens`.

**Why it happens:**
It's tempting to return realistic-looking data from simulated tools. More data feels more authentic. But the cumulative cost of full tool results across 6 turns is underestimated.

**How to avoid:**
Return summarized, signal-dense tool results. For simulated data, return only what Claude needs to reason: 5-10 log lines (pre-filtered to relevant errors), 3-5 metric data points (key percentiles), not full time-series. Keep each tool result under ~500 tokens.

**Warning signs:**
- Investigation takes 10+ API calls despite simple scenario
- Later tool calls produce less coherent reasoning than early ones
- Token usage per call increases across the conversation

**Phase to address:** Tool implementation / data design (Phase 1 / scenario data)

---

### Pitfall 6: Missing `tool_use_id` in Tool Results

**What goes wrong:**
The API silently associates tool results incorrectly, or raises an error. Claude receives results but can't tell which tool call they correspond to — especially damaging if multiple tools were called in the same turn.

**Why it happens:**
Developers hardcode a fake ID or forget to thread the ID through from the tool_use block to the tool_result block. Easy to miss in early prototypes where only one tool is called at a time.

**How to avoid:**
Always extract the `id` from each `tool_use` block and pass it back verbatim:
```python
tool_results = []
for block in response.content:
    if block.type == "tool_use":
        result = execute_tool(block.name, block.input)
        tool_results.append({
            "type": "tool_result",
            "tool_use_id": block.id,  # exact ID from block
            "content": result
        })
```

**Warning signs:**
- API error mentioning tool_use_id mismatch
- Claude produces non-sequitur reasoning after tool calls

**Phase to address:** Core agent loop implementation (Phase 1 / foundation)

---

### Pitfall 7: Streaming + Rich — Accumulating Partial JSON Tool Inputs

**What goes wrong:**
When using `stream=True` with `rich` for real-time display, text delta events (`text_delta`) are straightforward. But tool input arrives as JSON fragments via `input_json_delta` events — you cannot execute the tool until the complete JSON is assembled. If you try to display or execute on partial deltas, you get malformed JSON errors.

**Why it happens:**
The streaming event model has different delta types for text vs. tool input. Developers who learn streaming from text examples assume all content streams the same way.

**How to avoid:**
Maintain a per-block accumulator. Only execute tools after `content_block_stop`:
```python
tool_input_buffer = {}
for event in stream:
    if event.type == "content_block_start" and event.content_block.type == "tool_use":
        tool_input_buffer[event.index] = {"id": event.content_block.id, "name": event.content_block.name, "input": ""}
    elif event.type == "content_block_delta" and event.delta.type == "input_json_delta":
        tool_input_buffer[event.index]["input"] += event.delta.partial_json
    elif event.type == "content_block_stop":
        if event.index in tool_input_buffer:
            entry = tool_input_buffer.pop(event.index)
            tool_input = json.loads(entry["input"])
            # NOW safe to execute
```

For this project: if streaming adds complexity without meaningful UX gain (the agent is fast, not slow), use non-streaming and display each completed step with `rich` panels. Non-streaming is simpler and sufficient.

**Warning signs:**
- `json.JSONDecodeError` during tool execution in streaming mode
- Tool executes with empty or partial parameters

**Phase to address:** Terminal output / streaming phase (Phase 2 / UX)

---

### Pitfall 8: Agent Calls All Tools Regardless of Findings (No Real Decision-Making)

**What goes wrong:**
The agent calls all 5 tools unconditionally every investigation — not because it needs to, but because the system prompt or tool descriptions imply it should be thorough. The README's "product learnings" claim the agent "reasons autonomously" but the trace shows sequential calls to all tools. This undermines the portfolio value of the project.

**Why it happens:**
If the system prompt says "investigate the issue thoroughly using available tools" and tool descriptions don't indicate when NOT to call them, Claude defaults to exhaustive coverage. The scenario data also plays a role: if all tools return interesting data, there's no signal to stop early.

**How to avoid:**
Design the system prompt to encourage triage-style reasoning:
- "Start broad, find anomalies, drill down only on affected services"
- "Do NOT call metrics or logs tools for services that are healthy"

Design scenario data so that 3 of 5 services are clearly healthy — giving Claude a genuine reason to skip them. The checkout-service DB pool exhaustion scenario is naturally scoped; ensure `get_service_health` returns obviously-healthy status for unrelated services so Claude has no reason to drill deeper.

**Warning signs:**
- Agent always makes exactly 5 tool calls (one per tool) regardless of query
- Investigation summary mentions all services equally

**Phase to address:** System prompt + scenario data design (Phase 1)

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Hardcode `tool_use_id` as a static string | Faster early testing | ID mismatch errors when parallel tools are added | Never — thread real IDs from the start |
| Return full simulated data (100+ lines) from tools | "Realistic" output | Context bloat, slower reasoning on later turns | Never for this project |
| Skip `stop_reason` check, just iterate content | Simpler loop code | Silent failures on `max_tokens`, `stop_sequence` | Never |
| No iteration cap on agent loop | Simpler loop | Infinite hang, runaway API costs | Never |
| Single-shot (no loop), manually inject tool results | Avoids loop complexity | Doesn't actually demonstrate agent pattern | Never — defeats project purpose |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Anthropic Python SDK | Passing `response.content` as a string instead of list | Pass `response.content` directly — it's already a list of content blocks |
| Anthropic Python SDK | Serializing `ContentBlock` objects manually | SDK objects are not dicts; use `.model_dump()` or build dicts from block attributes |
| `rich` + agent loop | Printing inside the loop before agent finishes | Use `rich.Live` or print complete panel per turn after each API response |
| `click` CLI | Swallowing exceptions silently | Use `standalone_mode=False` and let exceptions propagate with `rich` traceback display |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Large tool result payloads | Each API call gets slower; reasoning quality drops mid-investigation | Cap tool results at ~500 tokens each | After 3+ tool calls with large results |
| All tools defined in every request | Unnecessary token overhead | For 5 tools this is fine; would matter at 20+ tools | At 15+ tools with detailed schemas |
| Synchronous tool execution (sequential) | Slow if tools could run in parallel | For simulated tools (instant), irrelevant; for real I/O, use asyncio | Not relevant for this project |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| No progress display during API calls | CLI appears hung for 15-30 seconds | Show a spinner or "Calling [tool_name]..." with `rich` before each tool execution |
| Dumping raw JSON tool results to terminal | Unreadable, looks like a debugging artifact | Format each tool result as a `rich` Panel with a summary |
| Printing final summary before agent fully completes | Partial investigation shown as complete | Only render summary after `stop_reason == "end_turn"` |
| Exception tracebacks shown to user on API error | Looks broken | Catch `anthropic.APIError` and display a clean `rich` error message |

## "Looks Done But Isn't" Checklist

- [ ] **Agent loop:** Verify it handles `stop_reason == "max_tokens"` — don't just test the happy path
- [ ] **Tool IDs:** Verify `tool_use_id` in results matches `block.id` from the actual response, not a hardcoded string
- [ ] **Multi-tool turn:** Test a scenario where Claude calls 2 tools in one turn — verify all results go in a single user message
- [ ] **Loop termination:** Verify the iteration cap fires and raises a clear error (not a hang)
- [ ] **Scenario data:** Verify healthy services return clearly-healthy data so Claude has genuine reason to skip them
- [ ] **Tool descriptions:** Verify Claude does NOT call all 5 tools on a simple query — check the trace
- [ ] **Error tool results:** Verify that if a "tool" raises an exception, it's returned as `is_error: true` not propagated as a Python exception

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Broken message history structure | LOW | Fix append logic; all history is in-memory, no persistence to migrate |
| Wrong `stop_reason` handling | LOW | Add conditional; already have the response object |
| Infinite loop (no cap) | LOW | Add `for i in range(MAX_TURNS)` wrapper |
| Context bloat from large tool results | MEDIUM | Trim simulated data in `scenarios.py`; re-test full investigation |
| Claude calls all tools unconditionally | MEDIUM | Revise system prompt + tool descriptions; requires iteration and testing |
| Streaming JSON accumulation bug | HIGH (if streaming chosen) | Rewrite streaming handler or switch to non-streaming (recommended) |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Not checking `stop_reason` | Foundation: agent loop | Run investigation; assert `stop_reason` handled in all branches |
| Malformed message history | Foundation: agent loop | Inspect `messages` list after each turn; verify role alternation |
| No loop termination guard | Foundation: agent loop | Inject a scenario that forces 10+ turns; verify cap fires |
| Vague tool descriptions | Tool schema design | Check investigation trace — Claude should skip healthy services |
| Tool result context bloat | Scenario data design | Count tokens in `messages` after full run; keep under 20K total |
| Missing `tool_use_id` | Foundation: agent loop | Test with 2 simultaneous tool calls; verify IDs match |
| Streaming partial JSON | Terminal output phase | If using streaming: test tool execution only fires on `content_block_stop` |
| Agent calls all tools always | System prompt + data design | Run 3 different queries; at least one should use fewer than 5 tools |

## Sources

- [How to implement tool use — Claude API Docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use) — HIGH confidence, official
- [Tool use with Claude — overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) — HIGH confidence, official
- [Handling stop reasons — Claude API Docs](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) — HIGH confidence, official
- [Streaming Messages — Claude API Docs](https://platform.claude.com/docs/en/build-with-claude/streaming) — HIGH confidence, official
- [Basic Agentic Loop with Claude — Temporal Docs](https://docs.temporal.io/ai-cookbook/agentic-loop-tool-call-claude-python) — MEDIUM confidence, verified against official docs
- [Agent burns tokens endlessly — Claude Code GitHub Issue #26171](https://github.com/anthropics/claude-code/issues/26171) — MEDIUM confidence, real-world observation
- [Context Rot: Why AI Gets Worse the Longer You Chat](https://www.producttalk.org/context-rot/) — MEDIUM confidence, aligns with official context window docs
- [Introducing advanced tool use — Anthropic Engineering](https://www.anthropic.com/engineering/advanced-tool-use) — HIGH confidence, official

---
*Pitfalls research for: Claude API tool-use agent (Grafana Investigation Agent)*
*Researched: 2026-03-06*
