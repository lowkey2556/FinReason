"""Minimal tool-using agent loop over an MCP client, batched across questions in lockstep."""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

from finreason.evals.backends import Backend, Generation
from finreason.evals.prompts import AGENT_SYSTEM_PROMPT, build_messages
from finreason.evals.scoring import parse_answer

MAX_TOOL_CALLS = 5
FINAL_LINE_NUDGE = "Now give the final line exactly as 'ANSWER: <number>' (plain digits, no units or commas)."
TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
ToolCaller = Callable[[str, dict[str, Any]], Awaitable[str]]


def parse_tool_calls(text: str) -> list[dict[str, Any]]:
    """Extracts Qwen/Hermes-style ``<tool_call>{json}</tool_call>`` blocks (malformed JSON is skipped)."""
    calls = []
    for blob in TOOL_CALL_RE.findall(text):
        try:
            obj = json.loads(blob)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("name"), str):
            args = obj.get("arguments", {})
            calls.append({"name": obj["name"], "arguments": args if isinstance(args, dict) else {}})
    return calls


async def run_agent(
    items: list[dict[str, Any]],
    backend: Backend,
    tools: list[dict[str, Any]],
    call_tool: ToolCaller,
    max_tool_calls: int = MAX_TOOL_CALLS,
) -> list[tuple[Generation, list[dict[str, Any]]]]:
    """Runs the agent on every item; each round batches all unfinished conversations.

    Args:
        items: Benchmark items.
        backend: Chat model backend (must understand the ``tools`` chat-template argument).
        tools: Function specs in OpenAI/HF format.
        call_tool: Async callable that executes a tool and returns its text result.
        max_tool_calls: Tool-call budget per question.

    Returns:
        Per item: the final generation (tokens and latency summed over rounds) and the tool-call log.
    """
    convs = [build_messages(it, AGENT_SYSTEM_PROMPT) for it in items]
    logs: list[list[dict[str, Any]]] = [[] for _ in items]
    tokens = [0] * len(items)
    latency = [0.0] * len(items)
    final: dict[int, str] = {}
    nudged: set[int] = set()
    active = list(range(len(items)))
    while active:
        gens = backend.generate([convs[i] for i in active], tools=tools)
        still = []
        for i, g in zip(active, gens, strict=True):
            tokens[i] += g.output_tokens
            latency[i] += g.latency_s
            calls = parse_tool_calls(g.text)
            convs[i].append({"role": "assistant", "content": g.text})
            budget = max_tool_calls - len(logs[i])
            if not calls or budget <= 0:
                # After tool use the model often ends with a prose sentence; ask once for the required final line.
                if logs[i] and i not in nudged and not parse_answer(g.text)[1]:
                    nudged.add(i)
                    convs[i].append({"role": "user", "content": FINAL_LINE_NUDGE})
                    still.append(i)
                    continue
                final[i] = g.text
                continue
            for call in calls[:budget]:
                result = await call_tool(call["name"], call["arguments"])
                logs[i].append({**call, "result": result})
                convs[i].append({"role": "tool", "name": call["name"], "content": result})
            if len(logs[i]) >= max_tool_calls:
                convs[i].append({"role": "user", "content": "Tool budget used up. Give the final line now."})
            still.append(i)
        active = still
    return [(Generation(final[i], tokens[i], latency[i]), logs[i]) for i in range(len(items))]


@asynccontextmanager
async def mcp_tools():
    """Starts the finreason MCP server over stdio; yields (tool specs, async tool caller)."""
    from mcp import Client, StdioServerParameters

    params = StdioServerParameters(command=sys.executable, args=["-m", "finreason.agent.server"])
    async with Client(params) as client:
        listed = await client.list_tools()
        specs = [
            {
                "type": "function",
                "function": {"name": t.name, "description": t.description or "", "parameters": t.input_schema},
            }
            for t in listed.tools
        ]

        async def call(name: str, arguments: dict[str, Any]) -> str:
            try:
                res = await client.call_tool(name, arguments)
            except Exception as e:  # noqa: BLE001 - a failed tool call is reported back to the model
                return f"ERROR: {e}"
            text = " ".join(getattr(c, "text", "") for c in res.content) or json.dumps(res.structured_content)
            return f"ERROR: {text}" if res.is_error else text

        yield specs, call
