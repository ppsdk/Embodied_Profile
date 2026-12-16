"""Data contracts for the VLA KV handoff prototype.

The contracts intentionally describe producer-consumer behavior instead of a
specific model implementation. A real backend can translate its traced KV
regions into these objects before using the scheduler and selector.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Sequence


class HandoffPolicy(str, Enum):
    ALL_PREFIX = "all_prefix"
    PER_GROUP = "per_group"


class ExecutionMode(str, Enum):
    SERIAL = "serial"
    OVERLAP = "overlap"


@dataclass(frozen=True)
class KVLayout:
    """A physical KV representation and its measured costs.

    Costs are milliseconds for one group in the workload's reference shape.
    ``numerical_error`` is a normalized comparison error measured by the
    backend adapter. The prototype rejects layouts above the configured bound.
    """

    name: str
    write_overhead_ms: float
    read_overhead_ms: float
    bytes_per_group: int
    consumer_compatible: bool = True
    numerical_error: float = 0.0

    def __post_init__(self) -> None:
        if self.write_overhead_ms < 0 or self.read_overhead_ms < 0:
            raise ValueError("layout overheads must be non-negative")
        if self.bytes_per_group <= 0:
            raise ValueError("bytes_per_group must be positive")
        if self.numerical_error < 0:
            raise ValueError("numerical_error must be non-negative")


@dataclass(frozen=True)
class PrefixGroup:
    """One sequential producer group and the KV region it publishes."""

    name: str
    produce_ms: float
    kv_bytes: int

    def __post_init__(self) -> None:
        if self.produce_ms <= 0:
            raise ValueError("produce_ms must be positive")
        if self.kv_bytes <= 0:
            raise ValueError("kv_bytes must be positive")


@dataclass(frozen=True)
class ExpertGroup:
    """One action-expert group consumed at every denoising step."""

    name: str
    step_ms: float
    kv_group: int

    def __post_init__(self) -> None:
        if self.step_ms <= 0:
            raise ValueError("step_ms must be positive")
        if self.kv_group < 0:
            raise ValueError("kv_group must be non-negative")


@dataclass(frozen=True)
class RuntimeConfig:
    """One candidate in the layout and execution design space."""

    layout: str
    handoff: HandoffPolicy
    execution: ExecutionMode
    max_numerical_error: float = 1e-4
    max_memory_bytes: int | None = None

    @property
    def name(self) -> str:
        return f"{self.execution.value}:{self.handoff.value}:{self.layout}"


@dataclass(frozen=True)
class WorkloadSpec:
    """A traced batch-1 workload for one model and one input shape."""

    prefix_groups: Sequence[PrefixGroup]
    expert_groups: Sequence[ExpertGroup]
    denoise_steps: int
    layouts: Mapping[str, KVLayout]
    output_ms: float = 0.2
    contention_penalty: float = 0.25

    def __post_init__(self) -> None:
        if not self.prefix_groups or not self.expert_groups:
            raise ValueError("a workload needs prefix and expert groups")
        if self.denoise_steps <= 0:
            raise ValueError("denoise_steps must be positive")
        if self.output_ms < 0:
            raise ValueError("output_ms must be non-negative")
        if not 0 <= self.contention_penalty <= 1:
            raise ValueError("contention_penalty must be between zero and one")
        group_count = len(self.prefix_groups)
        for expert in self.expert_groups:
            if expert.kv_group >= group_count:
                raise ValueError("expert KV group must reference a prefix group")
        if not self.layouts:
            raise ValueError("at least one KV layout is required")

    @property
    def memory_bytes(self) -> int:
        return sum(group.kv_bytes for group in self.prefix_groups)


@dataclass(frozen=True)
class TraceEvent:
    event: str
    task: str
    start_ms: float
    end_ms: float
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SimulationResult:
    config: RuntimeConfig
    valid: bool
    fallback_used: bool
    candidate_ready_ms: float | None
    first_round_ready_ms: float | None
    memory_bytes: int
    reason: str | None
    events: tuple[TraceEvent, ...]

    @property
    def score(self) -> float:
        return float("inf") if self.candidate_ready_ms is None else self.candidate_ready_ms

    def to_dict(self) -> dict[str, Any]:
        return {
            "config": {
                "layout": self.config.layout,
                "handoff": self.config.handoff.value,
                "execution": self.config.execution.value,
                "name": self.config.name,
            },
            "valid": self.valid,
            "fallback_used": self.fallback_used,
            "candidate_ready_ms": self.candidate_ready_ms,
            "first_round_ready_ms": self.first_round_ready_ms,
            "memory_bytes": self.memory_bytes,
            "reason": self.reason,
            "events": [
                {
                    "event": item.event,
                    "task": item.task,
                    "start_ms": item.start_ms,
                    "end_ms": item.end_ms,
                    "metadata": dict(item.metadata),
                }
                for item in self.events
            ],
        }
