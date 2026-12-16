"""Reference workload and command-line entry point for the four-cell test."""

from __future__ import annotations

import argparse
import json

from .model import ExecutionMode, HandoffPolicy, KVLayout, RuntimeConfig, WorkloadSpec
from .selector import RuntimeSelector
from .simulator import RuntimeSimulator
from .model import ExpertGroup, PrefixGroup


def demo_workload() -> WorkloadSpec:
    return WorkloadSpec(
        prefix_groups=(
            PrefixGroup("P1", produce_ms=4.0, kv_bytes=2_000_000),
            PrefixGroup("P2", produce_ms=4.5, kv_bytes=2_000_000),
            PrefixGroup("P3", produce_ms=5.0, kv_bytes=2_000_000),
            PrefixGroup("P4", produce_ms=5.5, kv_bytes=2_000_000),
        ),
        expert_groups=(
            ExpertGroup("E1", step_ms=2.8, kv_group=0),
            ExpertGroup("E2", step_ms=2.8, kv_group=1),
            ExpertGroup("E3", step_ms=2.8, kv_group=2),
            ExpertGroup("E4", step_ms=2.8, kv_group=3),
        ),
        denoise_steps=4,
        layouts={
            "native": KVLayout("native", 0.10, 0.32, 8_000_000),
            "consumer_direct": KVLayout("consumer_direct", 0.28, 0.12, 8_000_000),
        },
        output_ms=0.5,
        contention_penalty=0.30,
    )


def run_four_grid(workload: WorkloadSpec) -> list[dict[str, object]]:
    simulator = RuntimeSimulator()
    rows = []
    for layout in ("native", "consumer_direct"):
        for handoff in (HandoffPolicy.ALL_PREFIX, HandoffPolicy.PER_GROUP):
            config = RuntimeConfig(
                layout=layout,
                handoff=handoff,
                execution=ExecutionMode.OVERLAP,
            )
            result = simulator.run(workload, config)
            rows.append(
                {
                    "config": config.name,
                    "layout": layout,
                    "execution": config.execution.value,
                    "handoff": config.handoff.value,
                    "valid": result.valid,
                    "first_round_ready_ms": result.first_round_ready_ms,
                    "candidate_ready_ms": result.candidate_ready_ms,
                    "memory_bytes": result.memory_bytes,
                }
            )
    serial_config = RuntimeConfig(
        layout="native",
        handoff=HandoffPolicy.ALL_PREFIX,
        execution=ExecutionMode.SERIAL,
    )
    serial_result = simulator.run(workload, serial_config)
    rows.append(
        {
            "config": serial_config.name,
            "layout": serial_config.layout,
            "execution": serial_config.execution.value,
            "handoff": serial_config.handoff.value,
            "valid": serial_result.valid,
            "first_round_ready_ms": serial_result.first_round_ready_ms,
            "candidate_ready_ms": serial_result.candidate_ready_ms,
            "memory_bytes": serial_result.memory_bytes,
            "role": "strong_serial_baseline",
        }
    )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the VLA KV handoff prototype")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args()

    workload = demo_workload()
    grid = run_four_grid(workload)
    selection = RuntimeSelector().select(workload)
    payload = {"four_grid": grid, "selected": selection.selected.to_dict()}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    for row in grid:
        print(
            f"{row['config']:42} first={row['first_round_ready_ms']:7.3f} ms "
            f"ready={row['candidate_ready_ms']:7.3f} ms"
        )
    print(f"selected: {selection.selected.config.name}")


if __name__ == "__main__":
    main()
