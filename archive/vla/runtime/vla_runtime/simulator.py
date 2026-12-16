"""Event-driven simulation of grouped KV publication and expert execution."""

from __future__ import annotations

from dataclasses import replace
from typing import Iterable

from .model import (
    ExecutionMode,
    HandoffPolicy,
    KVLayout,
    RuntimeConfig,
    SimulationResult,
    TraceEvent,
    WorkloadSpec,
)


class RuntimeSimulator:
    """Simulate one workload without requiring model weights or a GPU.

    Prefix groups are sequential. Expert groups preserve their model
    dependency order. In overlap mode, prefix and expert work may overlap and
    receive a bounded contention penalty. The penalty is iterated to a stable
    schedule so the resulting trace exposes the interaction rather than adding
    two independent latency numbers.
    """

    def run(self, workload: WorkloadSpec, config: RuntimeConfig) -> SimulationResult:
        layout = workload.layouts.get(config.layout)
        if layout is None:
            return self._invalid(workload, config, "unknown KV layout")
        if layout.numerical_error > config.max_numerical_error:
            return self._invalid(workload, config, "layout exceeds numerical error bound")
        if not layout.consumer_compatible and config.layout != "native":
            return self._invalid(workload, config, "layout is incompatible with the consumer")
        if (
            config.max_memory_bytes is not None
            and workload.memory_bytes > config.max_memory_bytes
        ):
            return self._invalid(workload, config, "KV allocation exceeds memory bound")

        base_durations, dependencies, task_metadata = self._build_graph(workload, config, layout)
        durations = dict(base_durations)
        schedule = self._schedule(dependencies, durations, task_metadata)

        for _ in range(32):
            updated = self._apply_contention(
                base_durations,
                schedule,
                workload.contention_penalty,
                config.execution,
            )
            new_schedule = self._schedule(dependencies, updated, task_metadata)
            if self._makespan(new_schedule) - self._makespan(schedule) < 1e-7:
                durations = updated
                schedule = new_schedule
                break
            durations = updated
            schedule = new_schedule

        events = self._to_trace(schedule, task_metadata, workload, config, layout)
        candidate_event = next(item for item in events if item.event == "candidate_ready")
        first_round_event = next(item for item in events if item.event == "first_round_ready")
        return SimulationResult(
            config=config,
            valid=True,
            fallback_used=False,
            candidate_ready_ms=candidate_event.end_ms,
            first_round_ready_ms=first_round_event.end_ms,
            memory_bytes=workload.memory_bytes,
            reason=None,
            events=tuple(events),
        )

    def run_with_fallback(
        self,
        workload: WorkloadSpec,
        config: RuntimeConfig,
        fallback: RuntimeConfig,
    ) -> SimulationResult:
        result = self.run(workload, config)
        if result.valid:
            return result
        fallback_result = self.run(workload, fallback)
        if not fallback_result.valid:
            return result
        return replace(
            fallback_result,
            fallback_used=True,
            reason=f"fallback from {config.name}: {result.reason}",
        )

    def _build_graph(self, workload: WorkloadSpec, config: RuntimeConfig, layout: KVLayout):
        durations: dict[str, float] = {}
        dependencies: dict[str, list[str]] = {}
        metadata: dict[str, dict[str, object]] = {}

        for index, group in enumerate(workload.prefix_groups):
            task = f"prefix:{index}"
            durations[task] = group.produce_ms + layout.write_overhead_ms
            dependencies[task] = [] if index == 0 else [f"prefix:{index - 1}"]
            metadata[task] = {"kind": "prefix", "group": index, "name": group.name}

        last_prefix = f"prefix:{len(workload.prefix_groups) - 1}"
        for step in range(workload.denoise_steps):
            for index, group in enumerate(workload.expert_groups):
                task = f"expert:{step}:{index}"
                durations[task] = group.step_ms + layout.read_overhead_ms
                deps: list[str] = []
                if index > 0:
                    deps.append(f"expert:{step}:{index - 1}")
                if step > 0:
                    deps.append(f"expert:{step - 1}:{len(workload.expert_groups) - 1}")
                if config.execution == ExecutionMode.SERIAL:
                    deps.append(last_prefix)
                elif config.handoff == HandoffPolicy.ALL_PREFIX:
                    deps.append(last_prefix)
                else:
                    deps.append(f"prefix:{group.kv_group}")
                dependencies[task] = deps
                metadata[task] = {
                    "kind": "expert",
                    "step": step,
                    "group": index,
                    "kv_group": group.kv_group,
                    "name": group.name,
                }

        output = "output"
        last_expert = f"expert:{workload.denoise_steps - 1}:{len(workload.expert_groups) - 1}"
        durations[output] = workload.output_ms
        dependencies[output] = [last_expert]
        metadata[output] = {"kind": "output"}
        return durations, dependencies, metadata

    @staticmethod
    def _schedule(dependencies, durations, metadata):
        end_times: dict[str, float] = {}
        start_times: dict[str, float] = {}
        remaining = set(durations)
        while remaining:
            progressed = False
            for task in sorted(remaining):
                deps = dependencies[task]
                if any(dep not in end_times for dep in deps):
                    continue
                start = max((end_times[dep] for dep in deps), default=0.0)
                start_times[task] = start
                end_times[task] = start + durations[task]
                remaining.remove(task)
                progressed = True
                break
            if not progressed:
                raise ValueError("dependency graph contains a cycle or missing task")
        return {
            task: (start_times[task], end_times[task], metadata[task])
            for task in durations
        }

    @staticmethod
    def _apply_contention(base, schedule, penalty, execution):
        if execution != ExecutionMode.OVERLAP:
            return dict(base)
        updated = dict(base)
        prefix_tasks = [task for task, (_, _, meta) in schedule.items() if meta["kind"] == "prefix"]
        expert_tasks = [task for task, (_, _, meta) in schedule.items() if meta["kind"] == "expert"]
        for task in prefix_tasks + expert_tasks:
            start, end, meta = schedule[task]
            other_tasks = expert_tasks if meta["kind"] == "prefix" else prefix_tasks
            overlap = sum(
                max(0.0, min(end, schedule[other][1]) - max(start, schedule[other][0]))
                for other in other_tasks
            )
            if overlap > 0:
                updated[task] = base[task] * (1.0 + penalty * min(1.0, overlap / base[task]))
        return updated

    @staticmethod
    def _makespan(schedule) -> float:
        return max(end for _, end, _ in schedule.values())

    @staticmethod
    def _to_trace(schedule, metadata, workload, config, layout) -> list[TraceEvent]:
        events: list[TraceEvent] = []
        for task in sorted(schedule, key=lambda name: (schedule[name][0], name)):
            start, end, meta = schedule[task]
            kind = str(meta["kind"])
            if kind == "prefix":
                event_name = "kv_published"
            elif kind == "expert":
                event_name = "expert_step"
            else:
                event_name = "candidate_ready"
            events.append(TraceEvent(event_name, task, start, end, dict(meta)))

        first_round = [item for item in events if item.task.startswith("expert:0:")]
        first_round_end = max(item.end_ms for item in first_round)
        events.append(
            TraceEvent("first_round_ready", "expert:0", first_round_end, first_round_end, {})
        )
        for index, _ in enumerate(workload.prefix_groups):
            matching = [item for item in events if item.task == f"prefix:{index}"]
            publish = matching[0]
            events.append(
                TraceEvent(
                    "kv_first_readable",
                    f"kv:{index}",
                    publish.end_ms,
                    publish.end_ms,
                    {"layout": layout.name, "config": config.name},
                )
            )
        return sorted(events, key=lambda item: (item.start_ms, item.event, item.task))

    @staticmethod
    def _invalid(workload, config, reason):
        return SimulationResult(
            config=config,
            valid=False,
            fallback_used=False,
            candidate_ready_ms=None,
            first_round_ready_ms=None,
            memory_bytes=workload.memory_bytes,
            reason=reason,
            events=(),
        )
