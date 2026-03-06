"""Agent loop — drives the investigation using Claude's tool-use API."""

import json
import os
from dotenv import load_dotenv
import anthropic

from tools.definitions import TOOL_DEFINITIONS
from tools.handlers import DISPATCHER
from agent.prompts import SYSTEM_PROMPT
from ui.display import show_spinner

load_dotenv()

MODEL = "claude-sonnet-4-5-20250929"
MAX_TOKENS = 4096
MAX_TURNS = 15


def run_agent(query: str, on_tool_call=None) -> str:
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": query}]
    turn = 0
    response = None

    while turn < MAX_TURNS:
        with show_spinner("Investigating..."):
            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                tools=TOOL_DEFINITIONS,
                messages=messages,
            )

        if response.stop_reason == "end_turn":
            return _extract_text(response)

        if response.stop_reason == "tool_use":
            # Append full assistant content (TextBlock + ToolUseBlock) — NEVER filter
            messages.append({"role": "assistant", "content": response.content})

            # Execute ALL tool calls, collect results in ONE user message
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = DISPATCHER[block.name](**block.input)
                    if on_tool_call:
                        on_tool_call(block.name, block.input, result)
                    else:
                        print(f"  [{block.name}] -> {_summarize(result)}")  # Phase 1 fallback
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    })

            messages.append({"role": "user", "content": tool_results})
            turn += 1
            continue

        # Unexpected stop reason — break to avoid infinite loop
        break

    # MAX_TURNS reached — inject forced summary
    if response is not None:
        messages.append({"role": "assistant", "content": response.content})
    messages.append({
        "role": "user",
        "content": "You've reached the investigation limit. Summarize findings now.",
    })
    final = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        tools=TOOL_DEFINITIONS,
        messages=messages,
    )
    return _extract_text(final)


def _extract_text(response) -> str:
    """Extract the first TextBlock text from a response, or empty string."""
    return next(
        (block.text for block in response.content if hasattr(block, "text")),
        "",
    )


def _summarize(result: dict) -> str:
    """One-line summary of a tool result for Phase 1 minimal output."""
    if "error" in result:
        return f"error: {result['error']}"
    if "status" in result:
        return f"status={result['status']}, p99={result.get('p99_ms', '?')}ms"
    if "entries" in result:
        return f"{len(result['entries'])} log entries"
    if "datapoints" in result:
        return f"current={result.get('current', '?')}, breaching={result.get('is_breaching', '?')}"
    if "deployments" in result:
        return f"{len(result['deployments'])} deployments"
    if "alerts" in result:
        return f"{len(result['alerts'])} alerts"
    return str(result)[:80]


if __name__ == "__main__":
    import sys
    query = sys.argv[1] if len(sys.argv) > 1 else "Why is checkout slow?"
    print(f"\nInvestigating: {query}\n")
    conclusion = run_agent(query)
    print("\n" + "="*60)
    print(conclusion)
