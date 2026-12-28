# Adaptive Inference Active-History and Paper Draft Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a minimal QCC-inspired active-history policy to the existing freshness-aware Direct-Action scheduler and start an evidence-grounded English paper draft without changing model weights or action semantics.

**Architecture:** The policy operates at the prompt-history admission layer. It keeps the initial instruction, a dynamic suffix of recent turns, and the latest milestone turns, while retaining the complete trace for replay. The existing Rule Shield and backend scheduler remain unchanged. The paper presents active-history as a bounded-GPU/prompt-state optimization, with QCC as a motivation and systems reference rather than a copied kernel implementation.

**Tech Stack:** Python, existing TurboRUA/hiAgent runtime, LIBERO, Slurm, Markdown manuscript, unittest.

---

### Task 1: Add a pure active-history selector

**Files:**
- Create: `rua_runtime/history.py`
- Create: `tests/test_active_history.py`

- [x] **Step 1: Write failing tests**

Test that the selector preserves the first turn, recent suffix, and latest non-null milestones, and that it returns all turns below the compression threshold.

- [x] **Step 2: Run the focused tests and verify failure**

Run `python -m unittest tests.test_active_history -v`.

Expected failure: `ModuleNotFoundError` for `rua_runtime.history`.

- [x] **Step 3: Implement the smallest selector**

Expose `select_active_turns(turn_count, milestone_kinds, keep_first=1, min_recent=3, max_recent=8, trigger_turns=10, max_milestones=4)`. Return sorted zero-based turn indices. Use a dynamic recent count that grows from `min_recent` to `max_recent` as the turn count increases. Include the latest milestone indices up to `max_milestones`.

- [x] **Step 4: Run focused tests and verify pass**

Run `python -m unittest tests.test_active_history -v`.

- [ ] **Step 5: Commit**

Commit `feat: add active history admission selector`.

### Task 2: Connect active history to the runtime entry point

**Files:**
- Modify: `rua_runtime/agent.py`
- Modify: `rua_runtime/libero.py`
- Modify: `tests/test_active_history.py`

- [x] **Step 1: Add a failing integration-level selector test**

Exercise `build_history` with a small scripted turn list and `history_mode="active"`, and verify that omitted turns use the existing compact message path.

- [x] **Step 2: Run the focused test and verify failure**

Run `python -m unittest tests.test_active_history -v`.

Expected failure: `build_history` does not accept `history_mode`.

- [x] **Step 3: Implement the connection**

Add `history_mode="static"` to `build_history` and `TurboRUAEpisode`. For `active`, call `select_active_turns` and keep the existing `compact_user_message` and `compact_assistant_message` behavior for evicted turns. Add `active` to the `--context` choices in `rua_runtime/libero.py`, use the same `ContextWindowConfig` parameters as the current window path, and record `context_mode="active"` in the report.

- [x] **Step 4: Run focused tests and existing scheduler tests**

Run `python -m unittest tests.test_active_history tests.test_scheduler tests.test_scheduler_jobs -v`.

- [ ] **Step 5: Commit**

Commit `feat: expose active history runtime mode`.

### Task 3: Freeze the paper story and evidence tables

**Files:**
- Create: `paper/adaptive-inference-draft.md`
- Modify: `docs/research-plan.md`
- Modify: `docs/benchmark-protocol.md`

- [x] **Step 1: Draft the title, abstract, introduction, and method around one claim**

The claim is that long-reasoning Direct-Action agents need runtime decisions conditioned on action freshness and observation validity. The method freezes the RUA, uses Rule Shield plus an offline scheduler, and treats active history as one runtime action.

- [x] **Step 2: Add only verified results**

Use the existing TurboRUA LIBERO400 results and PEAR LIBERO-40 behavior-panel results. Mark scheduler and active-history results as pending until measured. Include the exact support coverage and the current negative result that bandit has not yet established a CQL advantage.

- [x] **Step 3: Add a top-conference-aligned experiment matrix**

Use AgenticCache and Sutradhara as systems narrative references, AdaServe and Sarathi-Serve as serving baselines, and VLA-ATTC, AdaNav, SpecPrune-VLA, SP-VLA, and OneTwoVLA as adaptive-VLA neighbors. Separate model-changing methods from frozen-runtime comparisons.

- [ ] **Step 4: Check numbers and source links**

Run the local number trace or manually reconcile every reported number against `results/*.json`, `results/*.csv`, and `docs/experimental-results.md`.

- [ ] **Step 5: Commit**

Commit `docs: start adaptive inference manuscript and evidence plan`.

### Task 4: Run the smallest discriminating active-history experiment

**Files:**
- Modify: `scripts/scheduler-behavior.sbatch` only if the runtime command requires it
- Create or update: `results/active_history_panel.json`

- [ ] **Step 1: Run the runtime/unit checks before Slurm submission**

Confirm the active context entry point parses and the focused tests pass.

- [ ] **Step 2: Run a paired 40-episode development panel** (job 86399 is running)

Compare the existing PEAR native full-history configuration, the existing fixed window configuration, and active history under one GPU per job and at most two project GPUs. Record success, invalid actions, request failures, action-ready P50/P95, prompt tokens, and peak GPU memory.

- [ ] **Step 3: Interpret the result against two explanations**

If active history lowers prompt cost and tail latency while preserving success and parse rate, retain it as the QCC-inspired optimization. If it lowers latency but harms action validity, retain it as a failure boundary and keep the main claim focused on freshness-aware routing.

- [ ] **Step 4: Update the manuscript only with measured values**

Do not present the panel as full LIBERO400 evidence. Label it as a development-panel mechanism study.

- [ ] **Step 5: Commit and push all changes**

Run the full available tests, path-privacy check, `git diff --check`, commit, and push to `origin/main`.
