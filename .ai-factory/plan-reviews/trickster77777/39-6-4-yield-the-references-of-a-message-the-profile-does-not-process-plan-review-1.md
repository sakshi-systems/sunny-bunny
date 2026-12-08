## Code Review Summary

**Files Reviewed:** 13 (the plan; task spec 0046; the phase note for Phase 6; `docs/workloads/telegram-signals.md` § Interpreted facts and § Deal meaning; `reading.py`, `profile.py`, `facts.py`, `domain/channel/__init__.py`, `ports/profile.py`; `tests/profile_oracle.py` and the test files that call `interpret`)
**Risk Level:** 🟡 Medium

I built the plan's change in a scratch worktree, since removed, and ran it against the saved export, pytest and pyright.

### Context Gates
- **Architecture — OK.** `MissedMessage` goes in `domain/channel/facts.py` and reuses that file's one import of `analyst.domain.signals`. The profile still imports only the domain and the standard library. `ports/profile.py` imports a domain value, which the boundaries allow.
- **Rules — OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The plan matches the open line 6.4 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag leads to `0046-…`, and the phase note's `MissedMessage` paragraph agrees with that spec.

### Critical Issues

**1. The plan reads more tags than the task spec allows (`reading.py` `references`).**

The task spec says which tags count: they are read "by the reading helpers `reading.py` already uses for a fact's reference (`read_tag`, the pin line and its lone-tag line, the carried tag of a tag line, the tag of a line under a pin)". The governing doc limits it the same way: "the deal tags it carries, **read as the profile reads a fact's**".

In `_analyse`, a fact's tag can come from only three places:
- the opening tag of a line (`_TAG.match(line.lstrip())`, which is then carried to the lines below);
- the tags of a lone-tag line (`listed`);
- the pinned message's last lone-tag line (`message_tag`).

Any tag inside a line is removed by `strip_tags` and never becomes a fact's reference. `read_tag` is called only on lone-tag lines. So "read as a fact's" decides *which* tags count, not just how they are normalized. The plan's `_TAG.finditer` over every line is a reading the spec already ruled out. It is not an open point for the plan to settle.

On the saved export, I compared the plan's reading with the helper-based reading for the 164 messages that are not processed as outside the vocabulary. They differ on 7, and several of the differences are wrong in a way nothing would signal:

| msg | text (excerpt) | plan yields | helper reading yields |
|---|---|---|---|
| 8920 | «извиняюсь, это #vet_l_5, а не #neo_l_3» (reply to 8915) | `vet_l_5, neo_l_3` | `ReplyReference(8915)` |
| 9202 | «…(т.к. прошлый #ltc_l_7 выбил…)» / `#ltc_l_8` | `ltc_l_7, ltc_l_8` | `ltc_l_8` |
| 8921 | «по #neo_l_3 сделка открыта…» (reply to 8915) | `neo_l_3` | `ReplyReference(8915)` |
| 8940 | «Из хэдж-шортов оставляю только #btc_s_6» | `btc_s_6` | none |
| 8789, 9092, 9173 | second tag inside a line | adds `trx_l_8` / `near_l_6` / `xaut_l_2, xag_l_3` | opening and lone-line tags only |

- **8920** says in so many words that it is *not* about `neo_l_3`. The plan would still put a hole in that deal's chain, and every later result of that deal would carry a false uncertainty mark.
- **9202** would put a hole in the earlier deal `ltc_l_7`.
- **8920 and 8921** would lose their reply reference, which is what the spec's reading yields.

**Fix.** Replace the "Assumption about which tags are read" paragraph and the **Read a message's references** step. `references(observation)` should walk the raw lines the same way `_analyse` does:
- for a line where `_is_lone_tag_line(line)` holds, every `_TAG.finditer` match. This also covers the pin's last line, the `message_tag`.
- for any other line, only `_TAG.match(line.lstrip())`, the opening tag that gets carried. Skip the pin line, which has no tag.
- normalize each with `_tag_reference`, keep each tag the first time it appears, and fall back to `ReplyReference(observation.reply_to)` only when no tag was read.

The "Consequence: 9202 yields `(ltc_l_7, ltc_l_8)`" bullet becomes `(ltc_l_8,)`. In **Pin the references of a missed message**:
- the "second, different tag later in the message" case must put that tag at the start of a later line, or on a lone-tag line;
- add one test that a tag inside a line is not a reference. Use a hand-built line, or 8920 asserting `(ReplyReference(8915),)`. Without it, the scope stays unpinned and could widen again with no test failing.

### Positive Notes
- **The list of affected tests is complete.** I put the plan's union return in a scratch worktree before changing any test. pytest failed 26 tests and pyright reported 101 errors. Every one sits in a file and helper the plan names: `outcome_of`, the case-oracle loop, 8723/8712/9202, the pinned `#vet_l_5` vetoes, 9165, the `only_fact`/`take_change`/`_suppression` helpers, the inline checks in `test_profile_entries.py` and `test_profile_chart_changes.py`, `test_chart_cases.py`, and `test_profile_oracle.py`. The `ChannelProfileProtocol` assignments in `test_profile_palette.py` and `test_profile_outcomes.py` type-check once the port is widened. `test_profile_stops/exits/takes.py` already narrow with `isinstance(..., tuple)`.
- **The scope of the wrapping is right.** Only the three `"outside the vocabulary"` returns go through `_not_processed`. Voice, commentary and companion-label outcomes stay bare, as the spec requires.
- **The oracle change is right.** Unwrapping to `.outcome` before the `Outcome` branch matches the spec ("an outcome compared by its `outcome` for a `MissedMessage`"). It also lets the case loop pass on 8918, 9077 and 9165 without weakening any kind or reason assert.
- **The domain value is placed correctly.** `MissedMessage` reuses the single `analyst.domain.signals` import and is exported in the existing `X as X` style, as the spec's Contact asks.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0046-yield-the-references-of-a-message-the-profile-does-not-process.md` — The Contact section measures, at ca3741e, "112 of them name a deal reference and 52 name none". Re-deriving the spec's own helper-based reading on the current saved export gives 164 not-processed messages, of which 129 name a reference (113 by tag, 16 by reply) and 35 name none. I could not tell whether the gap comes from a different counting rule or from code changes since ca3741e. The planner should re-measure or explain the figure so it does not mislead later readers, such as the hole-limit measurement in § A hole in a deal's chain.