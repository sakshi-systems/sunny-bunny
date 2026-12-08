I added `compare`, `statement` and the three types in `src/analyst/adapters/telegram/comparison.py`, with cases in `tests/test_telegram_comparison.py`. `uv run pyright` and `uv run ruff check .` are clean. `uv run pytest` gave 855 passed, 11 skipped and 66 deselected, and that run includes the import-boundary test.

- **Module:** it imports only the standard library and `analyst.domain.channel`. It isn't re-exported from `adapters/telegram/__init__.py`.
- **Pairing:** `compare` pairs the two sides by message id. A photo message is compared by pixel size only, so the file path is never read.
- **Statement:** `statement` copies the spec's literal lines. The photo collapse needs `photo_messages > 0`, a photo-difference count equal to `photo_messages`, and every one of those differences being `photo size` alone.
- **Tests:** I wrote them to your case list, including the `unknown` size and the three collapse cases. Every case goes through `compare`, and none builds a `Comparison` by hand.

DEVIATION: the spec's Types section pins `Comparison(messages, differences, edited)` / the statement's collapse rule needs the number of paired photo messages, which those fields don't carry / I added a public required field `photo_messages` to `Comparison`, set only by `compare`. The spec's Types section should gain this field.