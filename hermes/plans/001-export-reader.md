# Plan 001 — HTML export reader + observation model + thin CLI

Product roadmap Phase 2, first slice: read the saved Telegram HTML export
faithfully and expose structured observations for import-fidelity checks.
No engine, no interpretation — observations only, per the architecture's
"source observation" boundary. Executor: musafir (fed task by task);
integration, gates and push: this agent.

## Files (repo-relative)

- `src/analyst/domain/channel/__init__.py` — empty
- `src/analyst/domain/channel/observation.py` — `SourceObservation`, frozen
  dataclass, stdlib only:
  - `message_id: int`
  - `time: datetime | None` — timezone-aware, offset kept as exported; `None`
    only for joined messages whose timestamp the export does not carry
  - `from_name: str | None` — `None` on joined messages
  - `text: str | None` — plain text (tags stripped, `<br>` → newline, entities
    unescaped); `None` when no text div
  - `photo_paths: tuple[str, ...]` — full-res hrefs, page-relative
  - `thumb_paths: tuple[str, ...]`
  - `edited: bool` — any `edited` marker in the message block
  - `reply_to_message_id: int | None` — from `#go_to_messageNNN` href
  - `source_page: str` — html filename the record came from
- `src/analyst/ports/__init__.py`, `src/analyst/ports/source.py` —
  `SourceReader` `typing.Protocol` with `read() -> Iterator[SourceObservation]`
- `src/analyst/adapters/__init__.py`, `src/analyst/adapters/telegram/__init__.py`,
  `src/analyst/adapters/telegram/export_html.py` —
  `read_export(export_dir: Path) -> Iterator[SourceObservation]`:
  pages `messages*.html` in name order; per message div (classes
  `message default clearfix` and `... joined`): id from `id="messageNNN"`,
  time from `div.pull_right date details` `title="DD.MM.YYYY HH:MM:SS UTC±HH:MM"`
  parsed aware (no tz conversion), text from `div.text` inner HTML,
  photos from `a.photo_wrap` href + `img.photo` src, reply target id from
  `div.reply_to` anchor, edited marker search within the block.
- `src/analyst/adapters/cli/__init__.py`, `src/analyst/adapters/cli/observations.py`
  — `main()`: argparse `observations <export_dir> [--limit N]`, prints one JSON
  object per line (isoformat time or null), returns 0.
- `pyproject.toml` — add `[project.scripts] analyst = "analyst.adapters.cli.observations:main"`
- `tests/test_export_reader.py` — synthetic mini-HTML fixtures under
  `tmp_path` (never the real corpus): text message; photo + thumb; edited
  marker; reply_to; joined message (no date/from → None); UTC+06 and
  UTC−05 parsing; two-page ordering; empty text → None; id parsed as int.
  ~10 tests, stdlib + pytest only.

## Constraints

- No new dependencies; domain/ports stdlib-only; pyright strict and ruff
  clean (run by the integrator if unavailable in the executor's sandbox).
- Reader stays faithful: no invented fields, no carry-forward of time onto
  joined messages (that is interpretation, not reading).
- The real corpus (`~/inbox/corpus/...`) is NOT a test fixture; corpus checks
  run by the integrator through the CLI (expect 578 observations, first id
  8700, last id 9299).

## Handoff

Delivered under `/tmp/musafir-out/task-001/` mirroring repo-relative paths,
plus `SUMMARY.md` (decisions, test list, anything unclear). Integration:
copy into a worktree, run `uv run pyright && uv run ruff check . &&
uv run pytest`, then commit on `hermes/build` and push.
