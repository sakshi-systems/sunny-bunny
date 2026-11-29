# The foreign system's finished code is compared with Sakshi's

## Gate

The comparison needs the retained builds of the same product roadmap: the foreign system's, one for each Hermes variant, from its own branch and Sakshi's from the isolated execution, each against the same frozen code starting state.

## Problem today

[Outcome interpretation](../../docs/experiments.md#outcome-interpretation) reports correctness alongside attempts and resource evidence, for Sakshi's own authoring and execution choices. Two things the user wants compared are not measures there: how the code is built, and how often the user had to touch each run. Result retention keeps stage and attempt history and test results, and says nothing of either.

## What the phase carries

The same independent expectations judge every build, and the checks keep their meaning as under Outcome interpretation.

Beyond correctness the measure is how the code is built. The product's [architecture](../ARCHITECTURE.md) declares its variation: source intake, channel interpretation and image extraction are parts with their own invariants behind ports, chosen once at composition, with no channel or provider branch inside the temporal deal engine. The comparison reads each build for parts of that kind against branches on a kind.

The time, the cost and the user's touches each build took are compared beside it, as retained run evidence.

The two Hermes variants, the dedicated profile and the shared instance, are also read against each other by the same measures.

## The user's words

On the stand running another system (2026-11-08): «на нашем стенде можно гонять чужие системы!»

On what is compared: «надо будет сравнивать уже готовый код на столько по другому думающей системы, с тем как мы его решим.»

On the doubt the comparison answers: «возможно агенту оно только мешает и сам бы он писал идеальный код».

## What the docs do not yet say

`docs/experiments.md` names correctness, attempts and resource evidence as the comparison's measures. How the code is built and the user's touches are not among them, and the comparison of a foreign system's build with Sakshi's is not among its experiments.
