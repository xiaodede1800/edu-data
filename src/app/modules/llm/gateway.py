"""Vendor-neutral LLM gateway interface.

MVP defaults to a deterministic mock. The interface is intentionally small;
a production deployment can add Anthropic/OpenAI-compatible adapters without
changing the intent, retrieval or task modules.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.api.errors import AppError
from app.config import get_settings
from app.observability.security import filter_model_output, wrap_untrusted


@dataclass
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class TextResult:
    text: str
    model: str
    usage: LLMUsage = field(default_factory=LLMUsage)
    degraded: bool = False


@dataclass
class StructuredResult:
    data: dict[str, Any]
    model: str
    usage: LLMUsage = field(default_factory=LLMUsage)
    degraded: bool = False


@dataclass
class EmbeddingResult:
    available: bool
    vectors: list[list[float]] | None = None
    model: str | None = None
    dimension: int | None = None


class LLMGateway:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def mode(self) -> str:
        return self.settings.cs_llm_mode

    @property
    def model(self) -> str:
        return self.settings.cs_llm_model

    def complete_text(self, task_code: str, system_prompt: str, messages: list[dict[str, str]]) -> TextResult:
        if self.mode == "mock":
            last = messages[-1]["content"] if messages else ""
            return TextResult(text=f"我理解你的问题：{last[:80]}", model="mock", usage=LLMUsage(0, 0))
        raise AppError("CS_LLM_UNAVAILABLE", "模型服务未配置或暂不可用")

    def complete_structured(self, task_code: str, system_prompt: str,
                            messages: list[dict[str, str]], schema: dict[str, Any]) -> StructuredResult:
        if self.mode == "mock":
            return StructuredResult(data={}, model="mock")
        raise AppError("CS_LLM_UNAVAILABLE", "模型服务未配置或暂不可用")

    def stream_text(self, task_code: str, system_prompt: str, messages: list[dict[str, str]]):
        result = self.complete_text(task_code, system_prompt, messages)
        for i in range(0, len(result.text), 12):
            yield result.text[i:i + 12]

    def embed(self, texts: list[str]) -> EmbeddingResult:
        if not self.settings.cs_embedding_enabled:
            return EmbeddingResult(available=False)
        return EmbeddingResult(available=True, vectors=[[0.0] * 8 for _ in texts], model="mock", dimension=8)

    def check_health(self, config_key: str | None = None) -> dict[str, Any]:
        return {"configKey": config_key, "connected": self.mode == "mock", "model": self.model}

    def wrap_untrusted(self, source_type: str, content: str) -> str:
        return wrap_untrusted(source_type, content)

    def filter_output(self, text: str) -> str:
        return filter_model_output(text)


_gateway: LLMGateway | None = None


def get_llm_gateway() -> LLMGateway:
    global _gateway
    if _gateway is None:
        _gateway = LLMGateway()
    return _gateway


def reset_llm_gateway() -> None:
    global _gateway
    _gateway = None
