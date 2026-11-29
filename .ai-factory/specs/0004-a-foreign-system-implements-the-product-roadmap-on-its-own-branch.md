# A foreign system implements the product roadmap on its own branch

## Gate

The run waits on the frozen code starting state and the independent expectations of the earlier phases, and on a Sakshi run of the same roadmap to compare with, so it sits after the isolated execution of Sakshi's own build. Its go, and Hermes's access to the repository, are the user's alone: Hermes takes decisions and access only from him directly, so no head starts it or grants it access.

## Problem today

[Experiments](../../docs/experiments.md) compares authoring and execution choices that are all Sakshi's: the variable is a runtime, a model or effort, a skill revision or an orchestrator revision, and tool sessions and role stages stay with Sakshi's skills and orchestrator. A system that is not Sakshi's has no place in that comparison, and nothing says what such a system takes as input or what is kept of its run.

The [named product roadmap](../roadmaps/trickster77777.md) holds phases only, with no tasks and no prepared plan; that is the state a foreign system receives it in.

## What the phase carries

Hermes is the user's Hermes Agent (Nous Research), running on his external server. It is reached today through the signed webhook route of the iOS project's head 01 and keeps its journal in the private repository `github.com/mNizhurin/agent-mail`.

It takes the named product roadmap as the roadmap stands now, phases only and no tasks, together with the documents that roadmap names and the frozen code starting state, and implements it on a separate branch of its own, in its own way, without Sakshi's skills, in two variants (below). A later change to the roadmap or to its documents is a different reference input, as a changed input is under [Reference inputs and expectations](../../docs/experiments.md#reference-inputs-and-expectations), and the run records which one it took. Each branch and its checkout are isolated from every other run and from the reference, per [Isolated execution and provenance](../../docs/experiments.md#isolated-execution-and-provenance).

The run happens in two variants on the same input and the same frozen start, each on its own branch: Hermes on a dedicated profile, with memory and skills isolated for this project (`hermes profile create`), and Hermes on the shared instance as it is, whose single memory serves all its projects and correspondents. The profile or instance is recorded in each run's provenance. Hermes's own account of itself, unverified, is that each mail letter is a fresh run seeing only that memory and the letter, and that quality falls from the shared memory budget and a human router, not from the number of tasks; that is a reason to run the case and not evidence of it, and the two variants are how it is measured.

Its results are retained as the run of Sakshi's own build is, under [Result retention](../../docs/experiments.md#result-retention): the resulting product changes, the history of its attempts, and the independent correctness evidence; an interrupted or failed attempt stays in that history.

## The user's words

On where it belongs, in the main station's roadmap and as phases (2026-11-08): «я бы это прямо в роадмап основной станции записал, что ей надо на гермесе это прогнать. в отдельной ветке… В роадмап закинь фазами. Немного пошевели фазами в роадмапе.»

On asking Hermes to redesign itself: «переделывать архитектуру его просить опасно. Но это конеш тестировать надо».

## What the docs do not yet say

`docs/experiments.md` and `docs/purpose.md` do not cover a foreign system as an executor. The comparison axes vary Sakshi's own runtime, model, skill revision and orchestrator revision, the provenance records skill and orchestrator revisions, and the purpose is the evaluation of Sakshi's authoring skills and orchestrator. A foreign executor, its input, its isolation and its retained provenance, down to the profile or instance it ran as, are stated nowhere there; the docs step at the deepening carries them.
