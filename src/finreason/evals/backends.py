"""Generation backends: a labelled mock for CPU smoke tests, Hugging Face transformers, and vLLM."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any, Protocol

Messages = list[dict[str, Any]]


@dataclass
class Generation:
    """One completion with its token count and the wall time of the batch that produced it."""

    text: str
    output_tokens: int
    latency_s: float


class Backend(Protocol):
    name: str

    def generate(self, conversations: list[Messages], tools: list[dict[str, Any]] | None = None) -> list[Generation]:
        """Generates one completion per conversation."""
        ...


class MockBackend:
    """Deterministic stand-in model for CPU smoke tests. Its outputs are NOT model results.

    It reads the gold answer from an answer key and corrupts it in fixed proportions so every
    scorer branch and dashboard view gets exercised. With ``tools`` it first emits a calculator
    tool call, then answers with the tool's result.
    """

    name = "mock"

    def __init__(self, answer_key: dict[str, float], seed: str = "mock") -> None:
        """Creates a mock keyed by user prompt text.

        Args:
            answer_key: Map from user prompt to gold answer.
            seed: Changes which items get corrupted.
        """
        self.answer_key = answer_key
        self.seed = seed

    def _bucket(self, prompt: str) -> float:
        h = hashlib.sha256((self.seed + prompt).encode()).hexdigest()
        return int(h[:8], 16) / 0xFFFFFFFF

    def _reply(self, conv: Messages, tools: list[dict[str, Any]] | None) -> str:
        user = next(m["content"] for m in conv if m["role"] == "user")
        gold = self.answer_key[user]
        if tools:
            tool_msgs = [m for m in conv if m["role"] == "tool"]
            if not tool_msgs:
                call = {"name": "calculator", "arguments": {"expression": f"{gold!r} * 1"}}
                return f"I will compute this with the calculator.\n<tool_call>\n{json.dumps(call)}\n</tool_call>"
            return f"The calculator returned {tool_msgs[-1]['content']}.\nANSWER: {tool_msgs[-1]['content']}"
        b = self._bucket(user)
        first_number = next((w for w in user.replace(",", "").split() if w.replace(".", "").isdigit()), "0")
        if b < 0.55:
            return f"Mock reasoning.\nANSWER: {gold:.2f}"
        if b < 0.70:
            return f"Mock reasoning with a slip.\nANSWER: {gold * 1.01:.2f}"
        if b < 0.80:
            return f"Mock reasoning that copies an input.\nANSWER: {first_number}"
        if b < 0.90:
            return f"Mock reasoning with a wrong rule.\nANSWER: {gold * 1.3 + 7:.2f}"
        if b < 0.95:
            return f"Mock reasoning without the final line. The result is {gold:.2f}"
        return "I'm sorry, I cannot determine this."

    def generate(self, conversations: list[Messages], tools: list[dict[str, Any]] | None = None) -> list[Generation]:
        """Returns deterministic mock completions (latency 0, tokens = words)."""
        out = []
        for conv in conversations:
            text = self._reply(conv, tools)
            out.append(Generation(text, len(text.split()), 0.0))
        return out


class HFBackend:
    """Batched greedy generation with transformers (optionally a LoRA adapter and 4-bit loading)."""

    name = "hf"

    def __init__(
        self,
        model_id: str,
        adapter: str | None = None,
        load_in_4bit: bool = False,
        max_new_tokens: int = 768,
        batch_size: int = 16,
    ) -> None:
        """Loads the model and tokenizer.

        Args:
            model_id: Hugging Face model id or local path.
            adapter: Optional PEFT adapter directory.
            load_in_4bit: Load weights in 4-bit NF4 with bitsandbytes.
            max_new_tokens: Generation budget per completion.
            batch_size: Conversations per generate call.
        """
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model_id, padding_side="left")
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token
        kwargs: dict[str, Any] = {"dtype": torch.float16, "device_map": "auto"}
        if load_in_4bit:
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16
            )
        self.model = AutoModelForCausalLM.from_pretrained(model_id, **kwargs)
        if adapter:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(self.model, adapter)
        self.model.eval()
        self.max_new_tokens = max_new_tokens
        self.batch_size = batch_size

    def generate(self, conversations: list[Messages], tools: list[dict[str, Any]] | None = None) -> list[Generation]:
        """Greedy-decodes all conversations in length-sorted batches."""
        prompts = [self.tok.apply_chat_template(c, tools=tools, add_generation_prompt=True, tokenize=False) for c in conversations]
        order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
        results: dict[int, Generation] = {}
        for start in range(0, len(order), self.batch_size):
            idx = order[start : start + self.batch_size]
            enc = self.tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False)
            enc = enc.to(self.model.device)
            t0 = time.perf_counter()
            with self.torch.no_grad():
                out = self.model.generate(**enc, max_new_tokens=self.max_new_tokens, do_sample=False, pad_token_id=self.tok.pad_token_id)
            dt = time.perf_counter() - t0
            gen = out[:, enc["input_ids"].shape[1] :]
            for row, i in enumerate(idx):
                ids = [t for t in gen[row].tolist() if t != self.tok.pad_token_id]
                results[i] = Generation(self.tok.decode(ids, skip_special_tokens=True), len(ids), dt)
        return [results[i] for i in range(len(prompts))]


class VLLMBackend:
    """vLLM offline engine; ``quantization="bitsandbytes"`` gives in-flight 4-bit weights."""

    name = "vllm"

    def __init__(
        self,
        model_id: str,
        quantization: str | None = None,
        max_new_tokens: int = 768,
        batch_size: int = 32,
        max_model_len: int = 4096,
    ) -> None:
        """Starts a vLLM engine in fp16 (T4 has no bf16).

        Args:
            model_id: Model id or merged local checkpoint.
            quantization: None for fp16, or a vLLM quantization method such as ``"bitsandbytes"``.
            max_new_tokens: Generation budget per completion.
            batch_size: Requests submitted together (latency is measured per submission).
            max_model_len: Context length to reserve KV cache for.
        """
        from vllm import LLM, SamplingParams

        self.llm = LLM(
            model=model_id,
            dtype="half",
            quantization=quantization,
            max_model_len=max_model_len,
            gpu_memory_utilization=0.85,
            enforce_eager=True,
        )
        self.tok = self.llm.get_tokenizer()
        self.params = SamplingParams(temperature=0.0, max_tokens=max_new_tokens)
        self.batch_size = batch_size

    def generate(self, conversations: list[Messages], tools: list[dict[str, Any]] | None = None) -> list[Generation]:
        """Generates in submissions of ``batch_size``."""
        prompts = [self.tok.apply_chat_template(c, tools=tools, add_generation_prompt=True, tokenize=False) for c in conversations]
        out: list[Generation] = []
        for start in range(0, len(prompts), self.batch_size):
            t0 = time.perf_counter()
            res = self.llm.generate(prompts[start : start + self.batch_size], self.params, use_tqdm=False)
            dt = time.perf_counter() - t0
            out += [Generation(r.outputs[0].text, len(r.outputs[0].token_ids), dt) for r in res]
        return out
