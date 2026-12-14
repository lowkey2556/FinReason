import asyncio
from pathlib import Path

import pytest

from finreason.agent.calculator import CalculatorError, calculate
from finreason.agent.loop import mcp_tools, parse_tool_calls, run_agent
from finreason.agent.tools import calculator, gst_split
from finreason.data.io import load_split
from finreason.evals.backends import Generation, MockBackend
from finreason.evals.prompts import user_prompt

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("expr", "value"),
    [("1+2*3", 7), ("(1200000-75000)*0.05", 56250.0), ("2^10", 1024), ("-3 + abs(-4)", 1), ("min(5, 3)", 3)],
)
def test_calculator(expr, value):
    assert calculate(expr) == pytest.approx(value)


@pytest.mark.parametrize(
    "expr",
    ["__import__('os')", "open('x')", "a + 1", "2 ** 100000", "1/0", "[1, 2]", "x" * 600, "1 +"],
)
def test_calculator_rejects_unsafe_or_invalid(expr):
    with pytest.raises(CalculatorError):
        calculate(expr)


def test_tool_wrappers():
    assert calculator("10/4") == "2.5"
    assert calculator("import os").startswith("ERROR")
    assert gst_split(1000, 18, False) == {
        "cgst": 90.0,
        "sgst": 90.0,
        "igst": 0.0,
        "total_tax": 180.0,
        "invoice_total": 1180.0,
    }
    assert gst_split(1000, 5, True)["igst"] == 50.0


def test_parse_tool_calls():
    text = 'x <tool_call>{"name": "calculator", "arguments": {"expression": "1+1"}}</tool_call> <tool_call>{bad</tool_call>'
    assert parse_tool_calls(text) == [{"name": "calculator", "arguments": {"expression": "1+1"}}]


class LoopingBackend:
    """Always asks for a tool, to check the 5-call budget."""

    name = "loop"

    def generate(self, conversations, tools=None):
        call = '<tool_call>{"name": "calculator", "arguments": {"expression": "1+1"}}</tool_call>'
        return [Generation(call if tools else "", 3, 0.1) for _ in conversations]


def test_tool_budget_enforced():
    items = load_split(ROOT / "data", "eval")[:2]
    calls = []

    async def fake(name, args):
        calls.append(name)
        return "2"

    out = asyncio.run(run_agent(items, LoopingBackend(), [{"type": "function"}], fake, max_tool_calls=5))
    assert all(len(log) == 5 for _, log in out)
    assert len(calls) == 10


def test_agent_end_to_end_over_mcp():
    items = load_split(ROOT / "data", "eval")[:3]
    backend = MockBackend({user_prompt(it): it["gold_answer"] for it in items})

    async def go():
        async with mcp_tools() as (specs, call):
            assert {s["function"]["name"] for s in specs} == {"calculator", "gst_split"}
            return await run_agent(items, backend, specs, call)

    out = asyncio.run(go())
    for it, (gen, log) in zip(items, out, strict=True):
        assert log[0]["name"] == "calculator"
        assert f"ANSWER: {log[0]['result']}" in gen.text
        assert float(log[0]["result"]) == pytest.approx(it["gold_answer"], rel=1e-6)


class ProseAfterToolBackend:
    """Calls a tool, then answers in prose; gives the ANSWER line only when asked."""

    name = "prose"

    def generate(self, conversations, tools=None):
        out = []
        for conv in conversations:
            last = conv[-1]
            if last["role"] == "user" and "final line" in last["content"]:
                out.append(Generation("ANSWER: 2", 2, 0.1))
            elif last["role"] == "tool":
                out.append(Generation("The result is Rs 2.", 5, 0.1))
            else:
                out.append(Generation('<tool_call>{"name": "calculator", "arguments": {"expression": "1+1"}}</tool_call>', 3, 0.1))
        return out


def test_missing_final_line_gets_one_nudge():
    items = load_split(ROOT / "data", "eval")[:2]

    async def fake(name, args):
        return "2"

    out = asyncio.run(run_agent(items, ProseAfterToolBackend(), [{"type": "function"}], fake))
    for gen, log in out:
        assert gen.text == "ANSWER: 2" and len(log) == 1
        assert gen.output_tokens == 3 + 5 + 2
