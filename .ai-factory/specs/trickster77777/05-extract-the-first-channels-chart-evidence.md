# Phase 5 — Extract the first channel's chart evidence

## Gate

Phase 4's profile and fact contract, which carry the unresolved image evidence; Phase 1's chart grammar, widened with the cyan and yellow conventions, which Phase 1 writes into [Telegram signals](../../../docs/workloads/telegram-signals.md) ("First channel chart grammar").

## Problem today

- No extraction code exists, and no OCR dependency is in `pyproject.toml`. The docs leave the provider open: "Product boundary" says an OCR provider and an extraction prompt/model are not selected.
- The ports are `ImageTextProtocol` and `SignalExtractionProtocol` ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies"); the composition root selects their implementations. `adapters/ocr/` and `adapters/llm/` are separate modules in the template.
- The owner's constraint on OCR (below) covers OCR. Whether an extraction model may sit behind `SignalExtractionProtocol` is not answered; the team decides and records it in the docs.
- Charts in the export hold noise a reader must expect: hand-drawn arrows and boxes (messages 8779 and 8776), a current-price tag in the same green as a take, cancelled levels left drawn (`### O24`, Hermes's measurement of 8776), timer text leaking in as candidate levels. In 8779 the cyan tags are two, the purple one is 950.80 and the red one 715.10.

## Contracts the phase rests on

- Image evidence feeds the same profile and the same fact contract as text; it creates no second lifecycle.
- A level the chart does not settle stays explicit uncertainty; color identifies a candidate, not a price or an execution rule ([Telegram signals](../../../docs/workloads/telegram-signals.md) "First channel chart grammar").
- Per `### O18` the screenshot outranks the message for the number of lines when the text says «по голубым линиям»; per `### O24` the text outweighs the picture when it says which levels are cancelled.
- This phase's docs step settles in [Observations](../../../docs/workloads/telegram-signals.md#observations) who holds the export root a `Photo` path is relative to, and what a live photo's reference is, before an image provider adapter learns the export layout.
- The docs step settles where extraction evidence becomes a fact, and the architecture head reads that place as the profile; `signals` cannot import `channel`, so nothing extraction puts in `signals` can know `Fact`.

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
