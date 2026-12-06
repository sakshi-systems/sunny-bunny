All four tasks are built: the observation domain types, the `SourceObservationProtocol` port, `SavedExportReader` with `UnrecognizedExportInputError`, and `tests/test_saved_export_reader.py`. `uv run pyright`, `uv run ruff check .` and `uv run pytest` are all clean (39 tests pass). I wrote no docs and made no commits.

**What was built**
- **Domain types:** frozen, slotted stdlib dataclasses. `MessageObservation` raises `ValueError` for a naive `time`, and `Observation` is a plain alias. `domain/channel` re-exports every name in the `X as X` form.
- **Port:** `ports/source.py` holds `SourceObservationProtocol` and `ports/__init__.py` re-exports it.
- **Reader:**
  - `saved_export.py` builds each page into a small tree with an `HTMLParser` subclass (`convert_charrefs=True`). The void tags `br`, `img`, `meta`, `link`, `input` and `hr` never push or pop. A closing tag pops only when it matches the top of the stack.
  - Plain functions then validate the tree and build the observations, so the parser only records.
  - `observations()` returns a tuple, parsed whole before it is returned.
  - Pages are sorted by the integer page number.
- **Tests:**
  - The sample test file checks every case the spec lists, the independent id scan, and both source modes (`-100123` and `Traders team by Mozart`).
  - A synthetic helper writes pages in `tmp_path` for the numeric page order, the `UTC-03:30` offset, entity decoding and a self-closing `<img/>` that must not shift blocks.
  - Seven failure blocks (unknown service block, unknown `div.body` child, unknown media, voice message with a link as description, two bad times, and a bad reply link) each raise an error naming the page and block id.
  - Two root-level failure tests check that an empty root names the root and that a missing title names the page.

**Where I read the plan or spec in a way you may want to check**
- Tags inside `div.text` never raise, and framing is removed exactly as the plan states.
- A message block's direct children other than `div.body` and the userpic are ignored, because the spec's list of failures is closed.
- A page with no `.history` yields no observations.
- A poll with no `div.question` gets the question `""`, because the spec validates nothing beyond the question and answers.
- A `media_wrap` that holds zero or several elements raises as unknown media, since `Content` holds one medium.
- A voice message, video or file description that holds any child element raises, even when its text matches.

I found no disagreement between the files and the plan, so there are no `DEVIATION:` lines.