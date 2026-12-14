"""Prompt format shared by evaluation, SFT and GRPO."""

from __future__ import annotations

from typing import Any

SYSTEM_PROMPT = (
    "You are a careful Indian finance and tax analyst. Work step by step with brief calculations. "
    "Use only the rules and numbers given. End with a final line exactly of the form "
    "'ANSWER: <number>' using plain digits (no units, no commas)."
)

AGENT_SYSTEM_PROMPT = SYSTEM_PROMPT + (
    " You may call the calculator and gst_split tools for arithmetic; call at most 5 tools. "
    "After the tool results, always finish with the 'ANSWER: <number>' line."
)


def user_prompt(item: dict[str, Any]) -> str:
    """Builds the user turn for an item."""
    return f"{item['context']}\n\nQuestion: {item['question']}\nUnit of the answer: {item['unit']}"


def build_messages(item: dict[str, Any], system: str = SYSTEM_PROMPT) -> list[dict[str, str]]:
    """Chat messages for one item."""
    return [{"role": "system", "content": system}, {"role": "user", "content": user_prompt(item)}]
