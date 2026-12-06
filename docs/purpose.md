# Purpose

## What testlab measures

Testlab evaluates Sakshi's authoring skills and orchestrator on repeatable, useful product work. The same reference prompt supports planning comparisons between Claude Code and Codex; the same prepared roadmap supports execution comparisons. Combining those axes shows how authoring and execution choices interact. [Experiments](experiments.md) governs the comparison and evidence.

Correctness and improvement are judged under [Outcome interpretation](experiments.md#outcome-interpretation); the experiment evidence supports comparison across attempts and tool choices.

## Product work and lab work

The first product workload is [Telegram signal extraction](workloads/telegram-signals.md): captured text and images pass through real OCR/extraction into broker-compatible output or no signal. It exercises actual product logic while keeping live platform rollout outside the slice. Trading-history analysis remains later scope.

Testlab owns reference prompts, reference planning, frozen input definitions, independently curated expectations, controlled faults and experiment evidence. The product code and its tests/configuration are the channel's engine; connecting it to tradeoxy or any trading engine is a [later adapter](experiments.md#later-adapter) outside the lab, and nothing is transferred into the Analyst. [Architecture](../.ai-factory/ARCHITECTURE.md) governs that separation.

## Controlled inputs and expected results

[Reference inputs and expectations](experiments.md#reference-inputs-and-expectations) govern the independent oracle; [Isolated execution and provenance](experiments.md#isolated-execution-and-provenance) govern the controlled start and recorded choices. Controlled negative scenarios follow [Outcome interpretation](experiments.md#outcome-interpretation).
