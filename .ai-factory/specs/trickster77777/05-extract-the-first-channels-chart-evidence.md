# Phase 5 — Extract the first channel's chart evidence

## Gate

Phase 4's profile and fact contract, which carry the unresolved image evidence; Phase 1's chart grammar, widened with the cyan and yellow conventions, which Phase 1 writes into [Telegram signals](../../../docs/workloads/telegram-signals.md) ("First channel chart grammar").

## Problem today

- No extraction code exists, no OCR dependency is in `pyproject.toml`, and no chart evidence type exists in `domain/signals/`. `TradersTeamProfile.interpret` takes the observation alone, so no gap the text leaves can be filled.
- The provider needs a Python range the project does not declare: `requires-python = ">=3.12,<3.15"` and `.python-version` 3.12. Both are the first task's code change.
- Charts in the export hold noise a reader must expect: hand-drawn arrows and boxes (messages 8779 and 8776), a current-price tag with a timer, cancelled levels left drawn (`### O24`, Hermes's measurement of 8776), stale lines of earlier deals. In 8779 the cyan tags are two, the purple one is 950.80 and the red one 715.10.
- The profile oracle (`tests/profile_oracle.py`) compares a level's price only where the fact states one and skips an element on which the fact lists a gap, so it cannot check a chart fill.

## Settled in the docs step

Each point has its one home in the docs; this note points there.

- The provider, an in-process library with a bundled model, and the reading of `### N1`: [Product boundary](../../../docs/workloads/telegram-signals.md#product-boundary).
- The photo reference is opaque to the flow and the profile, and the image adapter resolves it against a root composition supplies: [Observations](../../../docs/workloads/telegram-signals.md#observations) (Media).
- Which elements the chart supplies, that levels come from the message or its chart, and the one gap reason: [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts).
- What the evidence holds and how absence is spelled, with a photo that cannot be read giving none; the detection limit with its measured size; colour classes mapped on saturation and value; class and role, with the colour the text names; the price axis rule, the tick-fit confirmation, its tolerance and its last-digit limit; the count rule and the all-or-nothing clearing of a levels gap; takes ordered from the entry outward; the farthest green for the last take; the loss-side stop rule; several charts; the stale-line limit with its measured size: [First channel chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar).
- The execution kind of a close that only a fill drawn on the chart settles (8936) stays a gap, because the evidence carries no fill: [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts).
- A take-level change fills by the count rule, so the engine's split of unstated shares never meets a partial restatement of a deal's takes.
- The port is `ChartEvidenceProtocol` ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies"). This phase lands the evidence types in `domain/signals/`, which cannot know `Fact`, and the concrete adapter in `adapters/ocr/`; the Protocol is declared in Phase 6 with the flow that consumes it ([06](06-complete-the-local-message-to-result-path.md)).
- Case 9111's take is the image's, a reference correction under [Experiments](../../../docs/experiments.md#reference-inputs-and-expectations).

## Contracts the phase rests on

- Image evidence feeds the same profile and the same fact contract as text; it creates no second lifecycle.
- The profile receives the evidence beside the observation and fills its own gaps from it; the flow never reads a gap's reason text. `interpret` takes the evidence as a second parameter that defaults to none, so a call with the observation alone stays valid.
- `read` and the accounting predicate are called only inside `profiles/traders_team/` and by its tests; if a later phase needs them, they become a declared port.

## Tests

Two layers, and no recordings, replay fake or drift test: the spike showed the provider's output byte-identical across runs, so determinism needs no recorded output, and the case set stays the oracle.

- Profile fill tests on hand-built evidence, each rule of the chart grammar.
- The real adapter and the profile over every case image that cites a chart reading, under the oracle's fill check, marked slow. The fill check compares the elements the profile filled and skips an element it leaves a gap, so a gap the grammar's rules leave is not a failure ([First channel chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar), Confirming a tag and Levels from the chart).

## Owner's words that are the reason

OCR runs in Python inside the service:

Owner, `### N1 — the OCR provider`:

> ocr - должен полностью на питоне работать внутри сервиса, который мы сделаем.

Prices live on the chart:

Owner, `### O8 — Prices`:

> да, вся информация про цены - на чарте.

The screenshot is the more reliable source:

Owner, `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`:

> да, согласен. И можно даже проще сделать - если есть скрин, он является более надёжным источником истины. Если там две голубых линии - это две отложки и вход делится по ровну. Размер из сообщения 2сп или 1сп по дефолту, если ничего не указано

The text against the picture, in the owner's answer that breaks off (the file ends it as printed here):

Owner, `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)`:

> ты вроде говоришь правильные вещи, но тут смешаны разные истины.
> Когда текст говорит "эти уровни отменил" значит как минимум блюпринт уже есть, или позиция. К тому же текст обычно говорит - что конкретно отменяется. Тут текст имеет больший вес, чем картинка. Следует найти, о каких уровнях говорится и отменить их.
>
> Другое дело - когда чарт не парсится нормально. Если мы можем этот шум поймать -

`### O10 — «среднесрочные лонги»` (Phase 4 note) adds that the engine needs the ticker and the prices from the attached screenshot. `### O20 — chart-doubt notes, per event or per fact (2026-11-30, point 8)` and the section "A question put to the owner that he did not answer (the count reading)" concern how chart doubt is carried; Phase 1 settles the form.
