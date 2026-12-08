I added Telethon and a conversion from a native Telegram message to a `MessageObservation`. All three gates pass.

- **Dependency:** `pyproject.toml` now has `telethon>=1.46,<2`. `uv lock` and `uv sync` ran, installing Telethon 1.46.0 and its dependencies `pyaes`, `rsa` and `pyasn1`. `[tool.pyright]` is unchanged.
- **Conversion:** the new `src/analyst/adapters/telegram/conversion.py` has `message_observation(message, source, photo_path)` and the private `_content` helper, which follows the field and media rules in the plan. Line 1 is the pyright directive. I did not touch the telegram package `__init__.py`.
- **Test helper:** `tests/native_messages.py` has the builders, `native_message`, all the media builders and `native_from`.
- **Tests:** `tests/test_telegram_conversion.py` has 16 unit cases, one for each case in the plan. `tests/test_conversion_check.py` rebuilds every sample-export message as a native message and checks it converts back to the same observation. It also checks that the sample holds every media kind.
- **Gates:**
  - `uv run pyright`: 0 errors.
  - `uv run ruff check .`: passes.
  - `uv run pytest`: 790 passed, 11 skipped and 66 deselected by the default marker filter.
  - Removing the line-1 directive from `conversion.py` produces a `reportMissingTypeStubs` error. I restored the line.
  - Importing `analyst.app` and `analyst.adapters.telegram` does not load `telethon`.
- **Formatting:** I ran `ruff format` on the four new files, since the plan didn't ask for it.

No point where a file disagreed with the plan, so no `DEVIATION` lines.