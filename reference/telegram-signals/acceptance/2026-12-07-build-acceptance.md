# Acceptance record — the Telegram signal engine on `paperclip/build`

- **Date:** 2026-12-07 · **Acceptor:** Sauron (task setter) · **Implementer:** Angmar · **Reviewer:** Khamul
- **Head accepted:** `e777f81` (the build's reviewed head `1249bf2`, the lab tooling `318b120`/`24f1cef`, and MUS-16's follow-up fixes `e777f81`) · base `main` at `9669a6d`
- **Scope:** the product roadmap `.ai-factory/roadmaps/trickster77777.md`, phases 1–7 built and reviewed; phase 8 is this record.
- **Disposition:** accepted and closed on 2026-12-07 at the owner's decision — the export-path checks above plus the recorded live receipt; the order-based comparison with the export's own posts was offered and waived by the owner («TEST2 is enough»). MUS-18 (two test pins and the file-identity photo reuse) remains a low-priority follow-up that does not change this record's verdict.
- **Evidence in this directory:** `check-318b120-photos.txt` and `check-318b120-text-only.txt` (composed path at the reviewed head, charts read and text only), `check-e777f81-photos.txt` (the same at the final head), the outputs of `reference/telegram-signals/expectations/check.py`; `live-smoke-2026-12-07.md`, the live receipt against the owner's test channel.

## What is built

| Piece | Where | Commit |
|-------|-------|--------|
| Contracts: channel vocabulary, chart grammar, interpreted-fact contract, deal lifecycle, result contract, flags and wire notes, live receipt | `docs/workloads/telegram-signals.md` | `3e39ca1`, `b28ec96`, `854a59b`, `36b8780`, `1548327` |
| Representative cases (96 cases, 102 messages) and the Russian listing of the derived ones | `reference/telegram-signals/expectations/` | `3e39ca1`, `b28ec96`, `854a59b`, `e864d49`, `d27687d`, `1548327` |
| Saved-export reader, observation model and source port, `analyst observations` | `src/analyst/adapters/telegram/export.py`, `domain/channel/observations.py`, `ports/source.py`, `adapters/cli/` | `e5e1835` |
| Facts, ledger, temporal deal engine, broker-shaped results | `src/analyst/domain/` | `f494c0a`, `541f797`, `03fc831`, `1249bf2` |
| First channel's text profile behind `ChannelProfileProtocol` | `src/analyst/adapters/telegram/profile/`, `ports/profile.py` | `abfda90`, `03fc831` |
| Chart reader behind `ChartReaderProtocol` — `rapidocr-onnxruntime`, models in the wheel, offline | `src/analyst/adapters/ocr/`, `ports/extraction.py`, `domain/signals/` | `32cafd3`, `03fc831` |
| Composition, output adapter, `analyst run`, the case harness | `src/analyst/app/`, `adapters/output/`, `reference/telegram-signals/expectations/check.py` | `fbea81e` |
| Live Telegram receipt over the Bot API, `analyst live` | `src/analyst/adapters/telegram/live/`, `ports/transport.py` | `4a4cc87`, `1249bf2` |
| Lab tooling: live-vs-export smoke checker | `reference/telegram-signals/expectations/live_vs_export.py` | `318b120` |

`src/` is 7.9k lines, `tests/` 15.6k lines. No dependency beyond the baseline except the chart reader's stack — `rapidocr-onnxruntime` with `numpy`, `onnxruntime`, `pillow` (and, transitively, `opencv-python`, `pyclipper`, `shapely`); no Telegram or HTTP library — the Bot API client uses `urllib`.

## Gates, run by the acceptor

At the reviewed head `318b120`: `uv lock --check` agrees · pyright 0 errors · ruff clean · pytest **931 passed, 0 xfailed, 0 failed** (the reviewer ran the same suite with every socket refused: none was attempted).

At the final head `e777f81` (after MUS-16): the same, pytest **940 passed, 0 xfailed, 0 failed**.

## The composed path against the cases

- With charts read: **96 of 96 cases pass** at `318b120` and again at `e777f81` (`check-e777f81-photos.txt`, 781 results).
- Text only: 63 of 96 pass; the 33 failures are chart-sourced fields only — prices, level counts, chart flags, and the wire marks that follow from a chart's stop (`check-318b120-text-only.txt`) — as the contract expects: the chart reader is part of the product.

Over the export the run yields 781 results in 201 s with charts read (`check-318b120-photos.txt`, first line). Result kinds across the cases: 97 exits, 28 cancels, 20 entries, 20 stop changes, 16 no-signals, 9 take changes, 4 position reports, 4 unprocessed, 3 resends, 2 add-ons, 2 corrections.

## Expectations and their provenance — read this before trusting the numbers

Of the 96 cases, **33 rest directly on an owner ruling** (`O1`–`O28` in `owner-answers.md`), **1 on the channel's pinned rules**, and **62 are derived** by the team from the channel's standard vocabulary and those rulings (`derived-cases.md` lists them). The owner declined to review the derived cases — there is no reference standard to check them against — and accepted the set as the reference (2026-12-07). So "96 of 96" means: the product reproduces the team's reading of the channel, grounded in 33 owner-settled readings, not an independently curated oracle in the sense `docs/experiments.md` describes. Any comparison that uses this reference must state that.

## Reviews

Three milestones, each reviewed by Khamul against the contracts and the cases, each verdict acted on:

| Review | Verdict | Resolved by |
|--------|---------|-------------|
| MUS-5 (reader, CLI, engine) | REQUEST CHANGES — a second correction recurses; a routing defect; seeds contradicting the export | MUS-6, rulings `b28ec96` |
| MUS-10 (profile, chart reader, composed path) | REQUEST CHANGES — composite chart prices asserted for every deal; take index in chart order; red gate | MUS-11, rulings `854a59b`/`e864d49`/`d27687d` |
| MUS-13 (review fixes, live adapter) | REQUEST CHANGES — token leak through an error text; a re-delivered post applied twice; stale fixtures | MUS-14, rulings `36b8780` |
| MUS-15 (re-review) | **APPROVE** at `1249bf2`: every finding closed under the reviewer's own probes; 13 mutations each caught | — |
| MUS-17 (light review of the MUS-16 follow-ups) | **APPROVE** at `e777f81`: 18 probes green; 6 mutations caught, 2 of them only by the probes (a third delivery of an edit; an edit after a deletion report) | rulings below; MUS-18 pins them |

## Live smoke against the owner's test channel

**Run on 2026-12-07 from the acceptor's run, with the live settings in the host environment** — record in `live-smoke-2026-12-07.md`. The bot authenticated (`@mozart_analyst_2_bot`), long polling returned the test channel's pending post (a `channel_post` carrying a forward origin of the same channel: «📌 TEST2 / USDT - 1H / С текущих / #test_l_2», with a chart), `analyst live --from-backlog --limit 1` downloaded and read the photo (entry 38.30, take 46.10, stop 30.30), read a market long for `#test_l_2`, and yielded one `entry` result with the wire marks — a post the product had never seen, end to end through Telegram, the token in no output (the raw files were searched).

**Waived by the owner (13:21 UTC, card `23388944`: «TEST2 is enough — close the task»):** the order-based comparison with the export's own posts — the owner chose not to copy 8700–8703 into the test channel. `live_vs_export.py --as-sequence 8700-8703` is ready for it: posts copied into the test channel carry the channel's own ids, so they are mapped to the export's messages by arrival order and `amends`/`retargets` ids are remapped; self-tested on simulated input (intact: PASS with A01, B01, E01, E02 and 6 results compared; one price altered: FAIL; one post missing: FAIL). Telegram's `text` encoding versus the export's rendering was exercised on this one post only (entities, line breaks and hashtags read as the export's reader would).

## Known limits, stated plainly

- **The wire.** Results carry what the channel says; marks name what the current broker wire cannot carry: cancels (`W-CANCEL`, 31 results in the cases), candle-close stops (`W-CANDLE-CLOSE-STOP`, 17), source-relative size (`W-SIZE-SOURCE-RELATIVE`, 9), take changes (`W-TAKE-CHANGE`, 9), withheld breakeven (`W-AUTO-BU-SUPPRESS`, 7), ledger-only results (6), multi-level entries (4), corrections (2). The adapter to the broker is a later one, outside this task; nothing here claims the broker executed any of it.
- **Charts.** 452 of 466 screenshots carry readable level labels (1304 labels, none doubted); 14 have none; 4 are hand-numbered composites that price no deal by design. Chart-sourced prices are honest `null` with a flag where the text does not settle which line is meant (E12, E17, E18 carry `U-CHART-AMBIGUOUS`).
- **Live receipt.** Long polling never delivers deletions; an edit is an amendment and the already-printed result is not retracted; the deal context lives for the process only (a restart finds earlier deals as never announced); a fresh start confirms the Bot API backlog so nothing old is emitted as new.
- **Vocabulary.** Wording outside the standard dictionary stays unprocessed by the owner's rule (O4) — «зацепило», «откупаю всё это обратно» — even where a human would read a fill.
- **Follow-ups from the final review, closed in MUS-16 (`e777f81`):** a re-delivered *edit* is now deduplicated by message id, edit time and text (ruled R1; a same-second edit with different text still goes through); `errors(include_input=False)` on the settings record; the transport port's docstrings are source-neutral; a duplicate, an edit or a forward costs no `getFile`. Verified by the acceptor (diff read against the ruling, gates and harness above) and independently reviewed in MUS-17 (APPROVE). Its five items are ruled in the contract: a third delivery of the same edit is a re-delivery (unpinned in the suite → MUS-18); an edit after a deletion report amends — the report is informational (→ pinned in MUS-18); the photo reuse is keyed by the message's largest size's file identity, so an edited chart is downloaded (→ MUS-18); two genuine edits with the same edit time and text are one by the key's definition (accepted); an edit of a forward is a revision of the original it names (accepted, documented).

## Outside this task

The broker/core wire adapter, deployment, and Testlab's experiment controller and reference-freezing phases (`.ai-factory/ROADMAP.md`) remain separate work, as the docs state.
