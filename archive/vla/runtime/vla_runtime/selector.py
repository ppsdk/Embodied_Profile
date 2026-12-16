"""Candidate enumeration and runtime configuration selection."""

from __future__ import annotations

from dataclasses import dataclass

from .model import ExecutionMode, HandoffPolicy, RuntimeConfig, SimulationResult, WorkloadSpec
from .simulator import RuntimeSimulator


@dataclass(frozen=True)
class Selection:
    selected: SimulationResult
    candidates: tuple[SimulationResult, ...]


class RuntimeSelector:
    """Select the fastest valid configuration from a bounded candidate set."""

    def __init__(self, simulator: RuntimeSimulator | None = None) -> None:
        self.simulator = simulator or RuntimeSimulator()

    def enumerate_configs(self, workload: WorkloadSpec) -> tuple[RuntimeConfig, ...]:
        configs = []
        for layout in workload.layouts:
            for handoff in HandoffPolicy:
                for execution in ExecutionMode:
                    configs.append(RuntimeConfig(layout, handoff, execution))
        return tuple(configs)

    def select(self, workload: WorkloadSpec) -> Selection:
        results = tuple(
            self.simulator.run(workload, config)
            for config in self.enumerate_configs(workload)
        )
        valid = [result for result in results if result.valid]
        if not valid:
            raise RuntimeError("no valid runtime configuration")
        return Selection(min(valid, key=lambda result: result.score), results)
