I fixed the one finding. `uv run ruff check .` and `uv run pyright` are clean, and the 13 tests in `tests/test_telegram_history.py` pass. I did not re-run the full `uv run pytest` suite, since only this test file changed.

- **Fix:** in `test_a_photo_takes_the_largest_area_and_downloads_nothing` I added a tall, small-area size, `PhotoSize` 100×1000. The tallest size (100×1000), the widest (1200×100) and the largest-area size (700×900) are now three different entries, so only selection by area gives `(700, 900)`.
- **Mutation check:** I temporarily changed `_photo_size` to pick by height alone, and that test failed. I then restored `history.py` from a backup copy, and all 13 tests pass again.
- **Deferred observations:** I changed nothing for them. They are outside this task's files and need a spec decision, as the review says.

I also ran a stray `git checkout -p` by accident. It got no input and discarded nothing. `git diff --stat` shows the tracked change under `.ai-factory/plans/` is the orchestrator's own status file (`step` and `elapsed`). I did not touch it.

No point where a file disagreed with the plan, so there are no `DEVIATION` lines.