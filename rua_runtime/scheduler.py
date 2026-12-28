"""Small, model-agnostic scheduling primitives for embodied inference."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Mapping


class Backend(StrEnum):
    NATIVE = "native"
    DFLASH = "dflash"
    NGRAM = "ngram"


@dataclass(frozen=True)
class SchedulerAction:
    """A deployable request-level scheduling action.

    The scheduler never changes a model's action schema. ``draft_tokens`` is
    interpreted by the backend adapter and is zero for non-speculative actions.
    """

    backend: Backend
    draft_tokens: int = 0
    kv_mode: str = "recompute"

    def __post_init__(self) -> None:
        if self.draft_tokens < 0:
            raise ValueError("draft_tokens must be non-negative")
        if self.backend is Backend.NATIVE and self.draft_tokens:
            raise ValueError("native does not accept draft_tokens")
        if self.backend is Backend.NGRAM and self.draft_tokens == 0:
            raise ValueError("ngram requires a positive draft_tokens value")
        if self.backend is Backend.DFLASH and self.draft_tokens == 0:
            raise ValueError("dflash requires a positive draft_tokens value")
        if self.kv_mode not in {"recompute", "prefix", "active"}:
            raise ValueError("kv_mode must be recompute, prefix, or active")

    @property
    def action_id(self) -> str:
        suffix = f"-{self.draft_tokens}" if self.draft_tokens else ""
        return f"{self.backend.value}{suffix}+kv-{self.kv_mode}"

    @classmethod
    def parse(cls, value: str) -> "SchedulerAction":
        try:
            name, kv = value.split("+kv-", 1)
            if "-" in name:
                backend, draft = name.rsplit("-", 1)
                return cls(Backend(backend), int(draft), kv)
            return cls(Backend(name), 0, kv)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"invalid scheduler action {value!r}") from exc


DEFAULT_ACTIONS = (
    SchedulerAction(Backend.NATIVE),
    SchedulerAction(Backend.NATIVE, kv_mode="prefix"),
    SchedulerAction(Backend.NGRAM, 4),
    SchedulerAction(Backend.DFLASH, 4),
    SchedulerAction(Backend.DFLASH, 7),
)


@dataclass(frozen=True)
class ShieldDecision:
    action: SchedulerAction
    allowed: bool
    reasons: tuple[str, ...] = ()


class RuleShield:
    """Deterministic feasibility layer used before a learned scheduler.

    The shield only consumes runtime-visible state. It does not inspect task
    success, future observations, or a completed model response.
    """

    def __init__(self, *, memory_watermark: float = 0.96) -> None:
        if not 0 < memory_watermark <= 1:
            raise ValueError("memory_watermark must be in (0, 1]")
        self.memory_watermark = memory_watermark

    def decide(self, state: Mapping[str, object], action: SchedulerAction) -> ShieldDecision:
        reasons: list[str] = []
        model = str(state.get("model", "")).lower()
        if action.backend is Backend.DFLASH and model and "pear" not in model:
            reasons.append("dflash_model_unsupported")
        if not bool(state.get("version_valid", True)):
            reasons.append("version_invalid")
        if not bool(state.get("backend_available", True)):
            reasons.append("backend_unavailable")
        if action.backend is not Backend.NATIVE and state.get("speculation_supported") is False:
            reasons.append("speculation_unsupported")
        if action.kv_mode == "active" and state.get("active_history_supported") is False:
            reasons.append("active_history_unsupported")

        slack = state.get("deadline_slack_s")
        if isinstance(slack, (int, float)) and slack <= 0 and (
            action.backend is not Backend.NATIVE or action.kv_mode == "active"
        ):
            reasons.append("deadline_miss")

        budget = state.get("memory_budget_gib")
        used = state.get("memory_used_gib")
        if isinstance(budget, (int, float)) and isinstance(used, (int, float)):
            if used >= budget * self.memory_watermark and (
                action.backend is not Backend.NATIVE or action.kv_mode == "active"
            ):
                reasons.append("memory_watermark")

        return ShieldDecision(action, not reasons, tuple(reasons))

    def allowed(self, state: Mapping[str, object], actions=DEFAULT_ACTIONS) -> tuple[SchedulerAction, ...]:
        return tuple(action for action in actions if self.decide(state, action).allowed)

    def mask(self, state: Mapping[str, object], actions=DEFAULT_ACTIONS) -> tuple[bool, ...]:
        return tuple(self.decide(state, action).allowed for action in actions)
