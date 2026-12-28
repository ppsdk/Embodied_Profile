"""Prompt-history admission policies for long-horizon Direct-Action agents."""

from __future__ import annotations


def select_active_turns(
    turn_count: int,
    milestone_kinds: list[object],
    *,
    keep_first: int = 1,
    min_recent: int = 3,
    max_recent: int = 8,
    trigger_turns: int = 10,
    max_milestones: int = 4,
) -> list[int]:
    """Select the prompt turns that remain active for the next request.

    The complete history remains available in the trace. This selector only
    controls which turns are rendered verbatim in the next prompt. Milestone
    ``i`` belongs to the observation visible on turn ``i + 1``.
    """
    if turn_count < 0:
        raise ValueError("turn_count must be non-negative")
    if turn_count == 0:
        return []
    if not 0 <= keep_first <= turn_count:
        raise ValueError("keep_first must be within the turn count")
    if not 0 <= min_recent <= max_recent:
        raise ValueError("recent-turn bounds are invalid")
    if trigger_turns < 0 or max_milestones < 0:
        raise ValueError("trigger_turns and max_milestones must be non-negative")
    if turn_count <= trigger_turns:
        return list(range(turn_count))

    growth = (turn_count - trigger_turns) // 4 + 1
    recent_count = min(max_recent, min_recent + growth)
    selected = set(range(max(0, turn_count - recent_count), turn_count))
    selected.update(range(keep_first))

    milestone_indices = [
        index + 1
        for index, kind in enumerate(milestone_kinds)
        if kind is not None and index + 1 < turn_count
    ]
    selected.update(milestone_indices[-max_milestones:])
    return sorted(selected)
