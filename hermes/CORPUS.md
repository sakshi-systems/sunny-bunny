# Corpus — "Traders team by Mozart" HTML export (2026-11-02 sample)

Source: `ChatExport_2026-11-02_sample.zip` delivered by the owner via scp to
`~/inbox/` on 2026-11-29. Unpacked to `~/inbox/corpus/ChatExport_2026-11-02_sample/`.

## Inventory (parsed from the HTML pages)

- Channel: **Traders team by Mozart** (Telegram)
- Format: **HTML export** (pages `messages8.html`, `messages9.html`), not JSON
- Messages: **578** (ids 8700 → 9299; id span 600 ⇒ ~22 messages absent —
  deleted messages never appear in a Telegram export, by design)
- With photo: **470** (charts; `photos/` holds 936 files = 470 photos + thumbs)
- With text: 574
- Edited markers: **0** in this sample
- Period: 2026-01-05 20:21:32 UTC+06 → 2026-10-30 19:09:21 UTC+06
- Message shape (sample id 8700): `📌 1000PEPE / USDT - 1D`, «Отложка»
  (pending/limit entry), hashtags, chart photo with entry/TP/SL lines

## Gaps against the workload's needs

- **No edits in the sample** — the workload needs edit examples (edited-price
  resend semantics). Live receipt or a curated example must cover this later.
- **Deletes are structurally invisible** in any export; absence in the id span
  is the only trace. Edit/delete behavior will be exercised by synthetic
  observations in tests until live receipt exists.
- HTML export is the de-facto input format; the saved-export reader (product
  Phase 2) must parse it. A JSON export would be more robust — owner to decide
  whether re-export is possible; the reader contract follows his call.

## Digest

- zip sha256 below.
- zip sha256: `c743928629f40da0afe88efc8df5771aaf54cafc0fbf2b0dbac0907cd8fd413c` (size 35261495 bytes)
