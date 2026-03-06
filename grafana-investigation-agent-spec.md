# Grafana Investigation Agent — Project Specification

## What This Is

A portfolio project for a PM (AI) role at Grafana Labs. It demonstrates understanding of how Grafana Assistant works under the hood — specifically its agentic, multi-step investigation workflow where an LLM autonomously decides which tools to call, chains results, and synthesizes a root cause analysis.

This is NOT a production tool. It's a well-scoped demo with realistic simulated data, clean code, a strong README, and thoughtful "Product Learnings" documentation.

## Tech Stack

- Python 3.11+
- Anthropic Claude API (claude-sonnet-4-20250514) with tool use / function calling
- CLI interface (use `click` or `rich` for clean terminal output)
- No database, no frontend, no deployment — just a runnable local script

## Core Architecture

### The Agent Loop

The heart of the project is an **agent loop** that:

1. Takes a user question in natural language (e.g., "Why is the checkout service slow?")
2. Sends it to Claude API with a set of available tools
3. Claude decides which tool to call first
4. The tool returns simulated data
5. Claude sees the result, decides whether to call another tool or respond
6. Repeat steps 3-5 until Claude has enough information to synthesize an answer
7. Claude returns a structured investigation summary

This mirrors how Grafana Assistant Investigations works — it coordinates specialized agents to analyze metrics, logs, traces, and profiles to find anomalies.

### Key Design Principle

The agent should make **realistic multi-step decisions**. Not just "call all tools and dump results." The sequence should feel like a real SRE investigation:
- Start broad (check service health)
- Find an anomaly (high latency detected)
- Drill down (what do the logs say?)
- Correlate (do metrics confirm the log evidence?)
- Conclude (synthesize root cause + recommendation)

## Tools to Implement

Define these as Python functions that return simulated data. Each tool should return realistic, structured data that includes both normal and anomalous signals.

### Tool 1: `check_service_health`

**Purpose:** Get a quick overview of a service's current status.

**Parameters:**
- `service_name` (string, required)

**Returns:** JSON with:
- `status`: "healthy" | "degraded" | "down"
- `latency_p50_ms`: number
- `latency_p99_ms`: number
- `error_rate_percent`: number
- `uptime_percent`: number
- `last_deploy`: timestamp string
- `active_alerts`: list of alert names

**Sample data scenarios (hardcoded per service):**
- `checkout-service`: degraded, high p99 latency (2400ms), elevated error rate (4.2%), recent deploy 2 hours ago, active alert "High Latency - checkout"
- `payment-gateway`: healthy, normal latency, no alerts
- `user-service`: healthy, normal metrics
- `inventory-service`: healthy, slightly elevated latency but within SLO
- `database-primary`: degraded, high connection count, active alert "Connection Pool Near Limit"

### Tool 2: `query_logs`

**Purpose:** Search recent logs for a specific service.

**Parameters:**
- `service_name` (string, required)
- `severity` (string, optional: "error" | "warn" | "info" | "all", default "error")
- `time_range` (string, optional: "last_5m" | "last_15m" | "last_1h" | "last_6h", default "last_1h")

**Returns:** JSON with:
- `total_count`: number of matching log entries
- `entries`: list of 5-8 log entries, each with:
  - `timestamp`: ISO string
  - `severity`: "ERROR" | "WARN" | "INFO"
  - `message`: realistic log message
  - `trace_id`: string (for correlation)
  - `metadata`: dict with relevant k/v pairs

**Sample data for checkout-service errors:**
```
"Connection timeout to database-primary after 5000ms (pool exhausted)"
"Failed to process order #89234: database connection unavailable"
"Retry attempt 3/3 failed for payment processing - upstream timeout"
"Circuit breaker OPEN for database-primary: 15 failures in last 60s"
"Request to /api/v1/checkout exceeded SLO: 3200ms (target: 500ms)"
```

**Sample data for database-primary errors:**
```
"Max connections reached (150/150), rejecting new connections"
"Slow query detected: SELECT * FROM orders WHERE... (12400ms)"
"Replication lag to secondary: 45s (threshold: 10s)"
"Connection pool: 150 active, 0 idle, 23 waiting"
```

### Tool 3: `get_metrics`

**Purpose:** Query a specific metric for a service over a time range.

**Parameters:**
- `service_name` (string, required)
- `metric_name` (string, required — one of: "request_rate", "error_rate", "latency_p99", "cpu_usage", "memory_usage", "db_connections", "queue_depth")
- `time_range` (string, optional: "last_15m" | "last_1h" | "last_6h", default "last_1h")

**Returns:** JSON with:
- `metric_name`: string
- `unit`: string (ms, percent, count, etc.)
- `current_value`: number
- `values`: list of 6-8 datapoints, each with `timestamp` and `value` (showing a trend — this is important for the agent to reason about)
- `threshold`: number (the SLO/alert threshold)
- `is_breaching`: boolean

**Key scenario data:**
- checkout-service latency_p99: gradually climbing from 180ms → 450ms → 1200ms → 2400ms over the last hour (clear degradation trend)
- database-primary db_connections: climbing from 80 → 120 → 145 → 150 (saturated)
- checkout-service error_rate: jumped from 0.1% → 1.2% → 4.2% (correlates with db saturation)
- database-primary cpu_usage: steady at 78% (high but not the cause)

### Tool 4: `list_recent_deployments`

**Purpose:** Check if any recent deploys could have caused the issue.

**Parameters:**
- `service_name` (string, optional — if empty, show all recent deploys)
- `time_range` (string, optional: "last_1h" | "last_6h" | "last_24h", default "last_6h")

**Returns:** JSON with list of deployments:
- `service`: string
- `version`: string (e.g., "v2.14.3")
- `deployed_at`: timestamp
- `deployed_by`: string (username)
- `change_summary`: string (1-line description)
- `rollback_available`: boolean

**Key scenario data:**
- checkout-service v2.14.3 deployed 2 hours ago by "alex.k" — "Added batch order processing for holiday campaign"
- inventory-service v1.8.1 deployed 5 hours ago — "Cache TTL optimization" (irrelevant)

### Tool 5: `get_related_alerts`

**Purpose:** Find active and recently resolved alerts related to a service or across the system.

**Parameters:**
- `service_name` (string, optional)
- `status` (string, optional: "firing" | "resolved" | "all", default "all")

**Returns:** JSON with list of alerts:
- `alert_name`: string
- `service`: string
- `severity`: "critical" | "warning" | "info"
- `status`: "firing" | "resolved"
- `started_at`: timestamp
- `message`: string

**Key scenario data:**
- "High Latency - checkout" — firing since 45 min ago, critical
- "Connection Pool Near Limit - database-primary" — firing since 1h ago, warning
- "Error Rate Elevated - checkout" — firing since 30 min ago, warning
- "Replication Lag - database-secondary" — resolved 20 min ago, info

## The Investigation Scenario

All the sample data above tells ONE coherent story that the agent should be able to piece together:

**Root cause chain:**
1. A new deployment to checkout-service (v2.14.3 — batch order processing) introduced a query pattern that creates many concurrent database connections
2. database-primary connection pool saturated (150/150)
3. checkout-service requests start timing out waiting for DB connections
4. Error rate climbs, latency spikes, circuit breaker opens
5. Some requests fail entirely, others succeed but with degraded latency

**Expected agent investigation flow:**
- User asks: "The checkout service seems slow, can you investigate?"
- Agent checks service health → sees degraded status, high latency
- Agent checks logs → finds DB connection timeout errors, circuit breaker messages
- Agent checks DB connections metric → sees pool saturation trend
- Agent checks recent deployments → finds the batch processing deploy 2 hours ago
- Agent checks related alerts → sees correlated alerts across checkout + database
- Agent synthesizes: recent deploy likely caused excessive DB connections → pool exhaustion → cascading timeouts

## CLI User Experience

```
$ python investigate.py "Why is the checkout service slow?"

🔍 Starting investigation...

Step 1: Checking checkout-service health...
  → Status: DEGRADED | p99 Latency: 2400ms | Error Rate: 4.2%
  → 1 active alert: "High Latency - checkout"

Step 2: Querying error logs for checkout-service...
  → Found 47 errors in last hour
  → Key pattern: "Connection timeout to database-primary (pool exhausted)"

Step 3: Checking database-primary connection metrics...
  → DB connections: 150/150 (SATURATED)
  → Trend: 80 → 120 → 145 → 150 over last hour

Step 4: Checking recent deployments...
  → checkout-service v2.14.3 deployed 2h ago: "Added batch order processing"

Step 5: Checking related alerts...
  → 3 active alerts across checkout-service and database-primary

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📋 INVESTIGATION SUMMARY

Root Cause: The deployment of checkout-service v2.14.3 (batch order
processing) 2 hours ago appears to have introduced a query pattern
that exhausts the database-primary connection pool.

Evidence:
• DB connection pool at 150/150 (capacity), trending up since deploy
• checkout-service logs show "connection timeout" and "pool exhausted"
• Error rate climbed from 0.1% to 4.2% correlating with pool saturation
• Circuit breaker for database-primary is OPEN

Impact: checkout-service degraded — p99 latency 2400ms (SLO: 500ms),
4.2% error rate affecting order processing.

Recommended Actions:
1. IMMEDIATE: Consider rolling back checkout-service to v2.14.2
2. SHORT-TERM: Increase database connection pool limit or add read replicas
3. INVESTIGATE: Review the batch order processing code for connection leak
   or missing connection pooling

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Use colors in terminal output (via `rich` library):
- Tool calls: blue
- Anomalous values: red/yellow
- Normal values: green
- Summary headers: bold white
- The step-by-step display should show in real-time as the agent works (not all at once)

## Project Structure

```
grafana-investigation-agent/
├── README.md                    # The most important file — see below
├── investigate.py               # Main entry point
├── agent/
│   ├── __init__.py
│   ├── loop.py                  # Core agent loop logic
│   └── prompts.py               # System prompt and formatting
├── tools/
│   ├── __init__.py
│   ├── definitions.py           # Tool schemas for Claude API
│   ├── service_health.py        # check_service_health implementation
│   ├── logs.py                  # query_logs implementation
│   ├── metrics.py               # get_metrics implementation
│   ├── deployments.py           # list_recent_deployments implementation
│   └── alerts.py                # get_related_alerts implementation
├── data/
│   └── scenarios.py             # All simulated data in one place
├── requirements.txt             # anthropic, click, rich
└── .env.example                 # ANTHROPIC_API_KEY=your-key-here
```

## System Prompt for the Agent

This is critical. The system prompt should instruct Claude to behave like an SRE investigation agent:

```
You are an AI investigation agent for a cloud infrastructure monitoring platform.
Your job is to diagnose service issues by systematically gathering evidence using
the available tools.

Investigation methodology:
1. Start by checking the health of the service(s) mentioned in the user's question
2. Look for anomalies in the health data — focus on what's NOT normal
3. Drill into logs to find error patterns that explain the anomaly
4. Use metrics to confirm trends and correlations
5. Check deployments and alerts for context and triggering events
6. Synthesize your findings into a clear root cause analysis

Rules:
- Always explain your reasoning for each tool call
- Don't call tools unnecessarily — each call should follow logically from what you've learned
- If you find the root cause early, still verify with additional evidence
- Be specific: cite actual values, timestamps, and error messages from tool results
- End with a structured summary: Root Cause, Evidence, Impact, Recommended Actions
```

## README.md Structure

This is the file the hiring team will actually read. It should demonstrate PM thinking, not just developer docs.

### Sections:

1. **Title + One-liner**: "Grafana Investigation Agent — An AI-powered multi-step incident investigation tool inspired by Grafana Assistant"

2. **Why I Built This** (3-4 sentences): "Grafana Assistant Investigations uses specialized AI agents to analyze observability data during incidents. I wanted to understand the core architectural pattern: how an LLM agent decides which tools to call, chains evidence across multiple data sources, and synthesizes a root cause analysis. This project implements that pattern in miniature."

3. **Demo** (GIF or screenshot of terminal output — record with `asciinema` or a screenshot)

4. **How It Works** (brief architecture diagram or description):
   - User asks a question
   - Agent loop sends to Claude API with tool definitions
   - Claude decides which tool to call
   - Tool returns simulated observability data
   - Loop continues until Claude synthesizes a conclusion
   - Include a simple flow diagram (can be mermaid or ASCII)

5. **The Investigation Scenario** (brief description of the simulated incident)

6. **Quick Start** (how to run it — keep it to 4-5 lines)

7. **Product Learnings** — THIS IS THE KEY SECTION. Write about:
   - **Agent orchestration tradeoffs**: The agent sometimes calls tools in suboptimal order. How would you guide it without hardcoding the sequence? (Grafana solves this with specialized agent "swarms")
   - **Confidence and hallucination**: When the agent doesn't find a clear signal, it sometimes fabricates connections. How would you detect and prevent this in production?
   - **Tool design matters**: The schema of what each tool returns heavily influences how well the agent reasons. Poorly structured tool output → poor agent decisions. This is a product design problem, not just an engineering one.
   - **Multi-step cost**: Each investigation uses 3-7 API calls. At scale, how do you balance thoroughness vs. cost? When should the agent stop investigating and ask the human?
   - **What I'd build next**: Investigation memory (link to your GitHub feature request), correlation across multiple incidents, learning which tool sequences work best for different alert types.

8. **Built With**: Python, Claude API (tool use), Rich (terminal UI)

## Important Implementation Notes

- Use Claude's native tool use / function calling — do NOT do string parsing or regex to extract tool calls. The API returns structured tool_use blocks.
- The agent loop should handle the `stop_reason` field: if it's "tool_use", execute the tool and continue. If it's "end_turn", the investigation is complete.
- Keep the simulated data in a separate `data/scenarios.py` file so it's easy to add new scenarios later.
- Use `rich` library for colored, formatted terminal output. Show each step as it happens with a brief pause (0.5s) for readability.
- Handle the case where the user asks about a service that doesn't exist — the agent should say "I don't have data for that service" gracefully.
- The total investigation should complete in 15-30 seconds (5-7 API calls).

## What NOT to Build

- No web UI — CLI only
- No real data sources or API integrations
- No database or persistence
- No authentication
- No deployment/Docker — just `pip install -r requirements.txt && python investigate.py`
- No tests (nice to have but not worth the time for a portfolio piece)
- Don't over-engineer — the README and product thinking matter more than code elegance

## Success Criteria

The project is done when:
1. `python investigate.py "Why is checkout slow?"` runs a realistic 5-7 step investigation and outputs a clear summary
2. The terminal output is clean, colored, and easy to follow
3. The README tells a compelling story about why this matters and what you learned
4. A PM or engineer at Grafana could look at this in 5 minutes and think "this person understands how our product works"
