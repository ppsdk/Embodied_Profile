# Adaptive Inference for Long-Reasoning Direct-Action Agents

This is a content-first manuscript draft. Reported numbers are reproduced from the current repository records. The prototype implements versioned traces, a request-level Rule Shield, and active-history admission. The adaptive long-horizon scheduler remains under evaluation.

## Abstract

Long-reasoning robot-use agents increasingly generate reliable actions by spending highly variable amounts of inference computation. A fixed token budget or a fixed speculative backend treats every observation as equally urgent and can spend the most computation after an action has already become stale. We study adaptive inference for Direct-Action agents, where a model maps a visual observation and interaction history directly to a structured robot action. The model, action schema, and controller remain frozen. The runtime instead chooses among request-level computation paths under an observation-freshness budget.

Our prototype exposes a deterministic Rule Shield and a request-level scheduler interface. The shield rejects actions that violate model compatibility, observation-version validity, memory limits, or the freshness budget. The current implementation exercises native decoding, official DFlash2-7, and active-history admission through this interface. It keeps the complete trace for replay while allowing the next prompt to render a bounded active subset. Prefix reuse, cancellation recovery, and offline CQL are scheduler extensions whose long-horizon value remains to be tested. The active-history policy is the smallest component transferred from recent KV-cache work. It keeps the instruction, the current observation, recent action transitions, and selected milestone turns in the active prompt. This prompt-level policy preserves the structured-action interface without requiring a new attention kernel or model training.

The current evidence establishes the bottleneck and a backend trade-off. On 400 paired LIBERO initial states, TurboRUA Full and Window histories reach 69.25% and 68.25% success, while decode accounts for 85.4% and 87.0% of episode time. On a 40-state PEAR panel, native and official DFlash2-7 reach 22/40 and 23/40 success. DFlash2 reduces action-ready P50/P95 from 9.665/93.068 s to 3.935/25.590 s, yet produces fewer valid actions and changes the generated actions. The paired episode analysis gives a mean P95 reduction of 58.4 s with a 95% bootstrap interval of [45.2, 72.0] s, while the success-rate difference is 2.5 percentage points with an interval of [−7.5, 12.5] points. The remaining question is whether a runtime can select this trade-off from observation-visible state without treating a fast single request as a valid long-horizon policy.

## 1. Introduction

An embodied agent cannot treat inference latency as a property of an isolated language-model request. A request is generated from an observation, consumes GPU time while the robot or simulator is waiting, and produces an action whose value decays as the world changes. The same agent can therefore face two opposite situations. A difficult observation may need more reasoning, while a long response on an easy or already-changing observation may only delay the next valid action.

Current Direct-Action robot-use agents expose this tension clearly. They preserve visual frames, reasoning text, structured actions, and simulator feedback across a long episode. A full-history prompt grows after every action, and a speculative backend can reduce decode time while changing the generated action or increasing memory pressure. A fixed backend and a fixed history policy cannot account for these state-dependent trade-offs.

We ask the following question.

> Can a runtime allocate inference computation according to the freshness of the current observation and the remaining control slack, while keeping the robot-use model and its action policy fixed?

The question is different from reducing the average number of language-model tokens. The runtime must decide whether a result is still executable, whether the history needed to produce it is valid, and whether a faster backend preserves the structured action protocol. These decisions interact across multiple steps. A backend that is fast for one request can produce an invalid action or a poor next state that makes the full episode slower.

We develop a small runtime abstraction for this setting. Each request carries an observation version, a history version, a freshness deadline, and a resource snapshot. The scheduler chooses a request-level computation action. The Rule Shield removes choices that are infeasible for the current model, memory state, or observation version. An offline scheduler then chooses among the remaining actions using returns that include task success, action-ready latency, GPU time, stale actions, and fallbacks.

We transfer one narrow idea from recent long-context KV systems. The active-history policy treats the prompt as a bounded active state. It retains the first instruction, recent transitions, and milestone turns that summarize completed subgoals. Older turns remain available in the trace and can be recomputed if needed. This is a prompt-admission policy that can be implemented at the existing runtime boundary. It does not assume that a generic KV compressor preserves an embodied action, and it does not require changing the model architecture.

This paper makes three contributions.

1. We formulate long-reasoning Direct-Action inference as a freshness-constrained runtime decision problem with observation-version validity, backend reliability, and closed-loop return in one state and action space.
2. We implement a versioned trace and deterministic Rule Shield that separates deployability checks from backend selection, together with a prompt-level active-history admission policy.
3. We provide a paired TurboRUA and PEAR study that measures task success, action validity, action-ready tail latency, GPU resources, and exact observation-level action coverage in one evidence chain.

The study also identifies the evidence needed for an adaptive scheduler. On the 66 test states where the bandit action is observed, its mean action-ready latency is close to the state-wise observed oracle, but native is observed on only 16 of those states. We therefore treat this result as a single-step support diagnostic and defer any claim about offline RL or long-horizon return until matched-observation branch rollouts are available.

## 2. Related Work and Positioning

### 2.1 Runtime systems for agentic inference

SGLang uses a language-model program interface and RadixAttention to reuse shared prefixes across structured multi-call programs. Sarathi-Serve schedules chunked prefills to control the throughput-latency trade-off of mixed prefill and decode workloads. Sutradhara exposes orchestration hints to the serving engine to overlap tool execution, prefill, and cache management. AgenticCache reuses predictable plan transitions and updates them asynchronously. These systems establish that an agentic runtime must understand more than an isolated request, while their primary validity unit remains the language-model program or serving request.

Direct-Action RUA inference adds a validity condition at the action boundary. A response is committed to a physical or simulated controller after a structured JSON parse. A cached or speculative result is usable when its observation version is current, its action passes the protocol check, and its ready time remains within the freshness budget. The runtime therefore evaluates backend choices against the resulting closed-loop trajectory.

### 2.2 Adaptive reasoning and VLA acceleration

VLA-ATTC uses uncertainty to trigger additional test-time computation and a relative action critic to compare candidates. AdaNav uses action entropy to trigger reasoning in visual navigation and refines a heuristic policy with reinforcement learning. SpecPrune-VLA and SP-VLA reduce VLA computation through action-aware visual token pruning or joint model scheduling. OneTwoVLA switches between explicit reasoning and action generation inside a trained model.

These methods adapt the model, candidate generation, or visual token path. Our runtime keeps the Direct-Action model, action schema, and controller fixed. The decision variables are backend, request budget, history admission, KV reuse or recomputation, and cancellation. This separation allows the same runtime contract to be evaluated on TurboRUA and PEAR.

SpecRUA is a close embodied runtime neighbor. It separates read-only speculation within a stage from action speculation across robot execution, because physical actions are slow, state-changing, and difficult to roll back. Our setting focuses on a different decision point. Each request already produces a structured Direct-Action response, so the runtime chooses among model backends and history states while checking observation-version validity and action freshness. The comparison motivates measuring action validity and subsequent task return together with request latency.

### 2.3 Long-context KV state

QCC is a recent public project that bounds active GPU prompt state and recalls other pages from host memory. Its most useful idea for this work is the distinction between the complete historical record and the active state needed by the next query. We adopt only this abstraction at the prompt-history layer. The current work does not claim QCC's attention kernel or its reported compression ratios, because those mechanisms have not been integrated or evaluated in our Direct-Action setting.

## 3. Problem Formulation

At decision step $t$, the agent receives observation $o_t$ and maintains an interaction history $h_t$. A frozen RUA $M$ generates a structured action $u_t$ through a runtime action $a_t$.

The runtime state contains only information available before the request completes,

$$
s_t = (o_t\text{-age},\; b_t\text{-slack},\; |h_t|,\; v_t,\; m_t,\; q_t,\; r_t),
$$

where $b_t$ is the freshness slack, $v_t$ is the observation and model-version validity, $m_t$ is the memory snapshot, $q_t$ is queue and backend state, and $r_t$ contains recent runtime measurements such as accepted speculative tokens and validation time. The scheduler chooses a runtime action from

$$
a_t \in \{\text{native},\; \text{DFlash-}k,\; \text{n-gram-}k,\; \text{prefix},\; \text{recompute},\; \text{active-history},\; \text{cancel}\}.
$$

The Rule Shield returns a legal-action mask $\mathcal{A}_{\mathrm{safe}}(s_t)$. It blocks unsupported draft models, invalid observation versions, unavailable backends, memory-watermark violations, and choices whose estimated completion cannot satisfy the freshness budget. The offline scheduler selects only from $\mathcal{A}_{\mathrm{safe}}(s_t)$.

We measure both immediate and long-horizon outcomes. A transition records action-ready latency, GPU time, peak memory, output tokens, parse validity, stale-action status, fallback status, next observation version, and terminal task success. The final utility is evaluated as a constrained objective,

$$
G = \text{success} - \lambda_l \widetilde{L}_{\mathrm{ready}}
    - \lambda_g \widetilde{T}_{\mathrm{GPU}}
    - \lambda_s \mathbb{1}[\text{stale}]
    - \lambda_f \mathbb{1}[\text{fallback}].
$$

The success constraint is checked separately. A lower-latency policy that loses structured actions or task completion is not considered an improvement.

## 4. Method

### 4.1 Versioned runtime state

Every request is tagged with the observation hash, model revision, chat-template revision, history mode, and request identifier. An action-ready event is linked to the observation that generated it. When a new observation arrives, the runtime can cancel work that depends on an older version and can distinguish a cache hit from a recomputation. These tags also make offline state alignment auditable. Independent episodes are not treated as counterfactual branches merely because they have the same decision index.

### 4.2 Active-history admission

The active-history policy is the minimal QCC-inspired optimization. The trace retains every user message, assistant reasoning response, action, observation, and resource event. The next prompt renders a bounded active subset.

The policy keeps the first instruction turn, a suffix of recent turns, and the latest milestone turns. The suffix grows from three to eight turns after the history passes the compression threshold. A milestone is a transition identified by the existing typed-milestone logic, such as a gripper transition or a completed subtask. Evicted turns are represented by the existing compact summary path. The current observation and the immediately preceding action remain in the active suffix.

This policy has three properties required by the closed loop. It does not alter the action schema. It does not delete the trace needed for replay. The scheduler interface exposes full, fixed-window, and active-history choices, so a deployment policy can fall back to a less compact history when the Rule Shield marks active history unsafe or the remaining slack supports a full request.

### 4.3 Rule Shield

The Rule Shield is deterministic. It checks model compatibility, backend availability, observation-version validity, speculation support, freshness slack, and the memory watermark. Any candidate that fails a check is masked. A native request remains available as the safety fallback when a speculative or active-history candidate is unsafe.

The separation is important for offline learning. The scheduler is not rewarded for exploiting a backend that the runtime could not deploy. The learned policy only ranks actions that have passed the same checks that will be applied online.

### 4.4 Offline scheduler

The final scheduler is intended to use Conservative Q-Learning on multi-behavior branch traces. Behavior policies include native, official DFlash2 with multiple draft lengths, a fixed window, the active-history policy, and a slack heuristic. The split is by task and initial state, so different behavior traces from one initial state never cross train and test partitions.

Before CQL is trained, we run a support-matched contextual bandit and an observed state-wise oracle. The bandit is a necessary diagnostic. If it reaches the oracle on the available support, the supported interpretation is state-conditioned routing and CQL remains an ablation. CQL enters the main table only when matched-observation branches show a stable long-horizon advantage on held-out states.

## 5. Experimental Protocol

### 5.1 Environments and models

The main development environment is LIBERO. TurboRUA 4B and PEAR 27B are evaluated through their native Direct-Action interfaces. Model weights, prompts, controller limits, temperature, seed, and initial states are fixed within each paired comparison. GPU jobs use one device per run and the project uses at most two GPUs concurrently.

The evaluation is organized around three questions.

| Question | Workload | Purpose |
| --- | --- | --- |
| Q1. Where is the bottleneck? | LIBERO400 and the 40-state development panel | Measure success, action-ready latency, decode share, and stop reasons |
| Q2. What is the backend trade-off? | PEAR native and official DFlash2-7 on paired LIBERO-40 states | Measure latency, valid actions, request completion, memory, and task success |
| Q3. Is adaptive long-horizon routing identifiable? | Exact observation-level traces and matched branch rollouts | Measure support coverage and test whether a policy can improve episode return |

### 5.2 Baselines

The completed comparisons contain native full history, the existing fixed history window, fixed DFlash2, and active history. The analysis also reports a support-matched contextual bandit and a state-wise observed oracle. Prefix reuse, cancellation, IQL, CQL without the shield, Rule-only, and Rule+CQL remain planned comparisons. The observed oracle is a single-step upper bound over recorded outcomes and is not a deployable long-horizon policy.

Model-changing methods such as VLA-ATTC, AdaNav, SpecPrune-VLA, SP-VLA, and OneTwoVLA are related-work references and can appear in a separate interface comparison. They are not interchangeable baselines for a frozen-model runtime claim.

### 5.3 Metrics

The primary metrics are task success, valid structured actions, action-ready P50/P95/P99, complete episode time, stale-action rate, request failure rate, fallback rate, GPU utilization, peak memory, and GPU time. We additionally report input and output tokens, prompt history turns, and active-history admissions. All episode results retain failures in the denominator and use paired initial states.

## 6. Verified Results Before the Learned Scheduler

### 6.1 TurboRUA full history and fixed window

The existing 400-state paired run provides the motivation for runtime adaptation. Serial-Full succeeds on 277/400 states and Serial-Window on 273/400. Their action-ready P50 values are 2.641 s and 2.296 s, while P95 values are 30.014 s and 33.578 s. Decode accounts for 85.4% and 87.0% of total episode time. An idealized overlap of one previous execution window reduces P95 by only 0.85% and 1.05%, so simply moving work earlier cannot explain the required improvement. This historical run used four concurrent GPU shards on the cluster, so it is a paired motivation baseline rather than evidence under the current two-GPU project budget.

### 6.2 PEAR backend feasibility

On the paired PEAR-40 panel, native succeeds on 22/40 episodes and DFlash2-7 on 23/40. Native produces 424 valid actions, while DFlash2-7 produces 405. The action-ready P50/P95 are 9.665/93.068 s for native and 3.935/25.590 s for DFlash2-7. The backend difference is therefore large enough to motivate adaptive routing, but the success difference is small and the parse/request failure rates remain material.

The fixed-input PEAR decode study reports 3.69x higher effective token throughput for the official DFlash2 checkpoint. This is a reproduced integration measurement of the public draft checkpoint and vLLM implementation, not a gain attributed to our scheduler. It also increases peak memory and changes generated actions, so closed-loop validation is required.

### 6.3 Paired backend trade-off

The episode-level pairing clarifies the relationship between speed and task outcome. Across the same 40 initial states, native and DFlash2 both succeed on 20 episodes, native succeeds alone on 2, and DFlash2 succeeds alone on 3. The paired success difference is 2.5 percentage points with a 95% bootstrap interval of [−7.5, 12.5] points. DFlash2 reduces the episode-level median P95 action-ready latency by 49.2 s, and the paired mean P95 difference is −58.4 s with a 95% interval of [−72.0, −45.2] s. Its mean valid-action count is 0.48 lower per episode, with an interval spanning zero.

This panel supports a backend trade-off rather than a scheduler result. A fixed fast backend can remove a large amount of waiting while changing the action sequence and occasionally changing the terminal outcome. The observation motivates a policy that can use runtime-visible state to choose a backend while retaining action and freshness checks.

### 6.4 Support coverage and the CQL gate

Combining the PEAR behavior traces yields 861 transitions across 818 exact observation states, with 43 states containing both native and DFlash2 actions. On the test split, support-matched bandit evaluation covers 66/130 states. On those 66 states, mean action-ready latency is 13.280 s for the bandit and 13.255 s for the state-wise observed oracle. Native is observed on only 16 of the 66 states, so its 48.161 s mean is not a matched three-way comparison. These are supported single-step latency diagnostics. They do not measure episode return or prove that a learned policy can reach the oracle across a trajectory.

These numbers establish backend-dependent state variation, but they do not establish long-horizon offline RL value. The oracle is a per-state observed upper bound and cannot be stitched into an episode. The CQL main result remains pending matched-observation branch rollouts.

### 6.5 Active-history panel

The PEAR-40 active-history panel completed all 40 paired initial states with replay-valid traces. Active history reduced prompt tokens per request from 12,125 to 11,576 and peak memory from 91.35 to 90.83 GiB, while average GPU utilization remained 93.87% versus 93.73% for full history. It produced 24/40 successful episodes compared with 22/40 for full history, with 13 versus 14 invalid-action episodes and 1 versus 3 request failures. Action-ready P50/P95 were 10.08/96.15 s for active history and 9.61/94.64 s for full history.

The panel supports active history as a low-risk prompt-admission and memory ablation. It does not support a tail-latency speedup claim. Because the policy changes subsequent observations and episode lengths, the two active-only successes are reported as paired observations rather than as a causal success improvement. QCC's kernel-level compression and host-memory KV management remain outside the evaluated method.

## 7. Analyses and Falsification Tests

The active-history experiment is complete on the PEAR-40 development panel. It reduces prompt tokens per request and peak memory while leaving action-ready tail latency unchanged within this panel. It remains a mechanism ablation and a candidate scheduler action, while the main claim stays focused on freshness-aware backend routing.

The CQL claim has three gates. First, at least two reliable actions must be observed at the same observation version. Second, contextual bandit must leave a stable long-horizon gap on held-out states. Third, Rule+CQL must preserve native success within a predeclared tolerance while reducing tail latency or GPU cost. If any gate fails, the supported result is risk-aware state-conditioned routing, with CQL treated as an ablation.

## 8. Limitations

The current experiments use simulated LIBERO episodes and do not establish real-robot control-cycle guarantees. The 400-state TurboRUA motivation run also used four concurrent GPU shards, which differs from the current two-GPU project budget. The PEAR behavior panel has only 43 exact multi-action states, so it is suitable for feasibility and support analysis but not a final offline-RL claim. The active-history implementation currently selects prompt turns at the runtime boundary. It does not implement head-wise KV compression, host-memory page management, or a modified attention kernel. These systems extensions are outside the minimal contribution and require separate equivalence and memory experiments.

## 9. Conclusion

Long-reasoning Direct-Action agents expose a runtime trade-off that single-request throughput does not capture. In the current paired PEAR panel, official DFlash2-7 substantially reduces action-ready tail latency while producing a different action trace and a similar task success rate. The versioned trace and Rule Shield provide the interface needed to make that trade-off observable at the action boundary. The next decisive experiment is matched-observation branch rollout. It will determine whether backend selection has a long-horizon value beyond the fixed-fast baseline and whether an offline scheduler is warranted.

## References

- SGLang, NeurIPS 2024. https://papers.nips.cc/paper_files/paper/2024/hash/724be4472168f31ba1c9ac630f15dec8-Abstract-Conference.html
- Sarathi-Serve, OSDI 2024. https://www.usenix.org/conference/osdi24/presentation/agrawal
- AgenticCache, MLSys 2026. https://proceedings.mlsys.org/paper_files/paper/2026/hash/c66a9db149261435664284a20b6f1d42-Abstract-Conference.html
- Sutradhara, arXiv:2601.12967. https://arxiv.org/abs/2601.12967
- VLA-ATTC, ICML 2026. https://icml.cc/virtual/2026/poster/61157
- AdaNav, ICML 2026. https://icml.cc/virtual/2026/poster/61535
- SpecPrune-VLA, ICML 2026. https://icml.cc/virtual/2026/poster/64525
- SP-VLA, ICLR 2026. https://iclr.cc/virtual/2026/poster/10009455
- OneTwoVLA, ICLR 2026. https://iclr.cc/virtual/2026/poster/10006973
- QCC, public implementation. https://github.com/Marchematics/qcc-transformer
