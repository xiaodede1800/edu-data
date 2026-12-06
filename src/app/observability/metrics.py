"""Minimal in-memory metrics registry for tests and local diagnostics."""
from __future__ import annotations

import threading
from collections import Counter, defaultdict
from typing import Any

_lock = threading.Lock()
_counters: Counter[str] = Counter()
_observations: dict[str, list[float]] = defaultdict(list)


def inc(name: str, value: int = 1, **labels: Any) -> None:
    key = name + ("|" + ",".join(f"{k}={v}" for k, v in sorted(labels.items())) if labels else "")
    with _lock:
        _counters[key] += value


def observe(name: str, value: float, **labels: Any) -> None:
    key = name + ("|" + ",".join(f"{k}={v}" for k, v in sorted(labels.items())) if labels else "")
    with _lock:
        _observations[key].append(float(value))


def snapshot() -> dict[str, Any]:
    with _lock:
        return {"counters": dict(_counters), "observations": {k: list(v) for k, v in _observations.items()}}


def reset() -> None:
    with _lock:
        _counters.clear()
        _observations.clear()
