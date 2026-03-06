# Feature Research

**Domain:** AI agent CLI portfolio project — observability investigation demo
**Researched:** 2026-03-06
**Confidence:** HIGH (project scope is well-defined in PROJECT.md; Grafana Assistant Investigations is publicly documented)

---

## Feature Landscape

### Table Stakes (Reviewers Expect These)

Features a PM hiring panel at Grafana Labs expects to see. Missing any of these signals the candidate didn't understand the domain or didn't finish.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Genuine agent loop (not a script) | Core claim of the project; reviewers will read the code to confirm the LLM is actually deciding tool calls, not a deterministic pipeline | MEDIUM | Claude `tool_use` API blocks; the model must select and sequence tools autonomously |
| Multi-step tool chaining | Grafana Assistant Investigations is defined by its multi-step, evidence-building loop — a single tool call followed by a summary is not an agent | MEDIUM | Agent should make 5-7 calls: broad health check → anomaly spotted → drill into logs → correlate metrics → confirm with deployment timeline → synthesize |
| 5 observability tools covering the MELT stack | Metrics, Events/Logs, and Traces are the Grafana data model; a reviewer will notice if you only have logs and metrics | LOW | Tools: `get_service_health`, `query_logs`, `query_metrics`, `get_deployments`, `get_alerts` — all returning realistic hardcoded data |
| One coherent investigation scenario | A single tight story (DB pool exhaustion) that the agent can fully resolve is more credible than multiple shallow scenarios | LOW | Data must be internally consistent — logs, metrics, and deployments must all point at the same root cause |
| CLI entry point (`python investigate.py "<question>"`) | Standard interface expectation for any CLI tool; must be copy-pasteable from the README | LOW | `click` handles argument parsing; the command must work on first run with a single `pip install` |
| Real-time terminal output during investigation | Observability UIs show live status; a CLI that blocks silently for 30s then dumps output feels broken | MEDIUM | `rich` Live/Spinner components; each tool call result printed as it arrives, not batched at the end |
| Structured final report (Root Cause / Evidence / Impact / Actions) | Grafana Assistant Investigations outputs a structured report with these exact sections; mirroring the format signals domain awareness | LOW | Print as a Rich Panel or table after the loop completes |
| README with product thinking | The stated goal of the project; a technical demo without product context is just a code sample | LOW | Must include: what problem it solves, why it's architecturally interesting, product learnings |
| Graceful handling of unknown inputs | Any production agent must handle out-of-scope queries without crashing | LOW | Return a clear "I couldn't find data for service X" rather than a Python traceback |

### Differentiators (Competitive Advantage for a PM Portfolio)

Features that distinguish this demo from a generic LangChain tutorial. These are where the project signals PM-level thinking, not just technical execution.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| "Product Learnings" section in README | Demonstrates what a PM uniquely contributes — reflection on agent UX tradeoffs, tool design, failure modes observed during build | LOW | Document: what the agent got right/wrong, where you had to constrain its behavior, what you'd build differently at Grafana scale |
| Agent that genuinely narrows scope (not brute-force) | Grafana Assistant is designed to start broad and drill down — demonstrating this pattern mirrors the product's actual value prop | HIGH | The scenario data must be designed so that calling all tools at once gives a worse result than following the evidence; requires careful data design |
| Realistic simulated data with internal consistency | Hardcoded data that tells a real story (connection pool metrics spike at 14:23, logs show "connection refused" at 14:24, deployment at 14:20) is more compelling than random numbers | LOW | All timestamps and values in `scenarios.py` must be causally consistent |
| Explicit mapping of CLI implementation to Grafana Assistant architecture | A section or comment showing "this `run_agent_loop()` maps to the Lead Investigator; these tool handlers map to Specialist Agents" signals deep product understanding | LOW | Can be a diagram in README or inline code comments |
| Agent reasoning visible in output | Showing the model's `thinking` or tool selection rationale (not just the tool result) mirrors the "Activity log" feature in Grafana Investigations | MEDIUM | Print the assistant's text between tool calls — this is the chain-of-thought the agent uses to pick the next tool |
| Confidence signal in final report | Grafana Investigations reports include a confidence score (e.g., 0.91) — including one, even if heuristic, mirrors the product | LOW | Can be derived from: number of corroborating signals found / total signals checked |

### Anti-Features (Deliberately Excluded)

Features that seem like improvements but would hurt the portfolio's effectiveness.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Multiple investigation scenarios | "More coverage = more impressive" | Dilutes the narrative; each scenario needs its own internally consistent data and its own proof that the agent uses evidence rather than brute force; shallow scenarios look worse than one deep one | One scenario executed perfectly; note in README that the `scenarios.py` structure supports extension |
| Real API integrations (Prometheus, Loki) | "More realistic" | Adds auth complexity, network dependencies, environment setup friction — reviewers won't run it if it requires a Grafana Cloud account | Hardcoded realistic data in `scenarios.py` is explicitly the right call for a portfolio piece |
| Web UI or dashboard | "More visual" | Project.md says CLI only; a web UI shifts focus to frontend work, which is irrelevant to this PM role | `rich` terminal output is itself a UI choice worth discussing in the README |
| LangChain / LangGraph / CrewAI framework | "Industry standard" | Hides the agent loop mechanics; the point of this project is to demonstrate understanding of how tool-use agents work at the API level | Raw Anthropic SDK with manual tool dispatch loop — this is the differentiator |
| Persistent memory / conversation history | "More capable agent" | Introduces state management complexity for zero portfolio benefit; the investigation is a single-shot task | Stateless per run; note this as a deliberate tradeoff in product learnings |
| Streaming token output | "Real-time feel" | Adds complexity to the response handling loop; the agent needs complete tool-use blocks before it can act | Buffer complete responses; use `rich` Spinners between calls to signal activity |
| Test suite | "Professional" | Project.md explicitly excludes tests; time spent on tests is time not spent on README quality, which matters more for a PM portfolio | Document test strategy you'd apply in production in the README |
| Docker / deployment | "Portable" | Adds setup complexity with no portfolio benefit for a local demo | Single `pip install -r requirements.txt` and a working `python investigate.py` command |

---

## Feature Dependencies

```
[CLI entry point]
    └──requires──> [Agent loop]
                       └──requires──> [5 observability tools]
                                          └──requires──> [Coherent scenario data]

[Real-time terminal output]
    └──requires──> [Agent loop] (must stream tool results as they arrive)

[Structured final report]
    └──requires──> [Agent loop] (report is synthesized from tool results)

[Agent reasoning visible in output]
    └──enhances──> [Real-time terminal output]

[Confidence signal]
    └──enhances──> [Structured final report]

[Product Learnings README section]
    └──requires──> [Agent loop] (learnings are grounded in actual implementation experience)

[Agent that narrows scope]
    └──requires──> [Coherent scenario data] (data must be designed to reward selective tool use)
    └──conflicts──> [Brute-force all-tools-first approach] (must NOT call all tools on first pass)
```

### Dependency Notes

- **Agent loop requires 5 observability tools:** The loop cannot demonstrate multi-step reasoning without distinct tools that return different signals. Having fewer than 5 means the agent runs out of investigative paths before reaching a conclusion.
- **Agent narrowing scope requires coherent scenario data:** The data in `scenarios.py` must be deliberately designed so that a brute-force approach (call everything) produces a worse or longer answer than following the evidence trail. This is the hardest design constraint.
- **Real-time output requires agent loop:** The spinner/status updates only make sense if there is a perceivable delay between tool calls (which there is — each LLM call is 2-5s). The output strategy is tightly coupled to the loop structure.
- **Product Learnings requires actual build experience:** This section cannot be written speculatively. It must be written after the agent loop is working and the author has observed real agent behavior — where it got confused, what tool design choices mattered, where it surprised them.

---

## MVP Definition

### Launch With (v1)

- [ ] Agent loop using Claude tool_use API — the model selects and sequences tools autonomously
- [ ] 5 observability tools with realistic internally-consistent hardcoded data for DB pool exhaustion scenario
- [ ] CLI entry point: `python investigate.py "Why is checkout slow?"`
- [ ] Real-time Rich terminal output — spinner between calls, tool results printed as they arrive, agent reasoning shown
- [ ] Structured final report — Root Cause, Evidence, Impact, Recommended Actions sections
- [ ] Graceful handling of unknown service queries
- [ ] README with product thinking and Product Learnings section

### Add After Validation (v1.x)

- [ ] Confidence score in final report — add after the base loop is stable and behavior is observed
- [ ] Explicit architecture mapping in README (CLI components mapped to Grafana Assistant components) — write after build is complete so the mapping is accurate

### Future Consideration (v2+)

- [ ] Second investigation scenario — only if the first scenario is fully polished and there is time remaining
- [ ] Agent reasoning visibility (printing chain-of-thought between tool calls) — nice UX but adds output complexity; defer if it complicates the loop

---

## Feature Prioritization Matrix

| Feature | Portfolio Value | Implementation Cost | Priority |
|---------|----------------|---------------------|----------|
| Genuine agent loop (tool_use API) | HIGH | MEDIUM | P1 |
| 5 MELT-stack observability tools | HIGH | LOW | P1 |
| Real-time Rich terminal output | HIGH | MEDIUM | P1 |
| Coherent DB pool exhaustion scenario data | HIGH | LOW | P1 |
| Structured final report | HIGH | LOW | P1 |
| Graceful unknown-service handling | MEDIUM | LOW | P1 |
| Product Learnings README section | HIGH | LOW | P1 |
| Agent reasoning visible in output | MEDIUM | MEDIUM | P2 |
| Confidence score in report | MEDIUM | LOW | P2 |
| Architecture mapping in README | HIGH | LOW | P2 |
| Second investigation scenario | LOW | MEDIUM | P3 |

**Priority key:**
- P1: Must have for a credible submission
- P2: Adds differentiation, include if not over budget
- P3: Nice to have, skip unless everything else is done

---

## Competitor Feature Analysis

The "competitors" here are other AI agent portfolio projects a PM hiring panel might see. The relevant comparison is how this project's features signal PM thinking vs. just engineering execution.

| Feature | Generic LangChain Tutorial | ReAct Agent Demo | This Project |
|---------|---------------------------|------------------|--------------|
| Agent loop transparency | Framework hides loop | Loop visible but abstract | Raw SDK loop — fully visible and annotated |
| Domain specificity | Generic QA or search | Generic task execution | Observability + SRE investigation — Grafana's exact domain |
| Product reflection | None | None | Product Learnings section grounded in build experience |
| Data realism | Mock or toy data | Mock or toy data | MELT-consistent scenario data with causal timestamps |
| Output quality | JSON dump or plain text | Plain text | Rich terminal output mirroring production observability UX |
| Scope discipline | Often over-engineered | Often over-engineered | Deliberately constrained; out-of-scope items documented |

---

## Sources

- [Grafana Assistant Investigations — Public Preview announcement](https://grafana.com/whats-new/2025-10-08-introducing-assistant-investigations--now-in-public-preview/)
- [Grafana Assistant GA blog post — agent workflow detail](https://grafana.com/blog/grafana-assistant-ga-assistant-investigations-preview/)
- [Grafana Cloud — Run Investigations guide](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/guides/investigation/)
- PROJECT.md — project requirements and constraints (primary source for scope)

---
*Feature research for: Grafana Investigation Agent (AI agent CLI portfolio project)*
*Researched: 2026-03-06*
