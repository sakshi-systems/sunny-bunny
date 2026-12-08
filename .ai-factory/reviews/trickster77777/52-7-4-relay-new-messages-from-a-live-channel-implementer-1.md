`TelegramRelay` now yields new channel messages as observations in arrival order, and the relay tests pass. The gates are clean:

- `uv run pyright` reports 0 errors.
- `uv run ruff check .` passes.
- The 11 relay tests pass.
- The rest of the suite gave 790 passed and 11 skipped. I ran it with the relay file deselected, so the full suite hasn't run in one go. The 77 tests it reported as deselected are more than the relay file's 11, so I can't tell which others were excluded.

What changed:
- **Port error:** `src/analyst/ports/source.py` declares `SourceFailedError`, and `ports/__init__.py` re-exports it.
- **Client facade:** `src/analyst/adapters/telegram/client.py` holds the two Protocols and `new_client`.
- **Relay:** `src/analyst/adapters/telegram/relay.py` holds `TelegramRelay`. It follows the spec's steps, including the order rule that a message already taken off the queue is yielded before a disconnection is raised.
- **Tests:** `tests/test_telegram_relay.py` runs the relay on a fake client. It covers every case in the plan. I added one the plan didn't name: messages delivered before a disconnection are yielded first. The plan's bounded cases (disconnection and the `None` download) run on a daemon thread with a joined timeout.

I didn't add any logging, and the relay's `finally` swallows cleanup errors silently. `ruff check` is clean, but `ruff format` would reformat 12 files, so I didn't treat it as a gate and ran no formatter pass.

No DEVIATION lines: the files matched the plan.