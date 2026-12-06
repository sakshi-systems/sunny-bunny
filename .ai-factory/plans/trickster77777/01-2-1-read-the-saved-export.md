# Plan: 2.1 — Read the saved export

## Context
Add the first observation code: stdlib domain types for a message observation, the `SourceObservationProtocol` port, and a `SavedExportReader` adapter. The adapter reads the sample Telegram HTML export through stdlib `html.parser` and returns `MessageObservation`s in page and block order, raising a loud `UnrecognizedExportInputError` for any input of a kind it does not know. Every behavior and test value is pinned in the task spec `.ai-factory/specs/trickster77777/0008-read-the-saved-export.md` ("After" and "Contact"). The meaning of an observation is pinned in `docs/workloads/telegram-signals.md` § Observations. This plan orders the work and notes facts from the sample's markup that the spec only implies.

Assumptions from reading the sample:
- A poll answer's raw text is `\n- Да <span class="details">83 votes</span>\n`. The spec's test expects `Да`, so after dropping the span the reader strips the surrounding whitespace and the leading `- ` bullet.
- A voice, video or file block nests its own `div.body` inside `div.media`. The rule "child of `div.body` of an unknown kind" applies only to the message block's top-level `div.body`.
- One class attribute in the sample is `total details&#x09;`. Class tokens are split on any whitespace after `html.parser` decodes the entity.
- `HTMLParser` delivers `img`, `meta` and `link` through `handle_startendtag`, which by default calls `handle_starttag` and then `handle_endtag`. `br` arrives as a bare start tag with no end tag.

## Settings
- Testing: yes (the task spec requires `tests/test_saved_export_reader.py`)
- Logging: none
- Docs: no

## Tasks

### Domain and port

- [ ] **Observation domain types**
  Files: `src/analyst/domain/__init__.py`, `src/analyst/domain/channel/__init__.py`, `src/analyst/domain/channel/observations.py`
  Create the empty `domain/__init__.py`. In `observations.py`, use only the standard library and `@dataclass(frozen=True, slots=True)`:
  - `Photo(path: str)`.
  - `AbsentMedia(kind: Literal["voice message", "video", "file"])`.
  - `Poll(question: str, answers: tuple[str, ...])`.
  - `Content(text: str | None, media: Photo | AbsentMedia | Poll | None)`.
  - `MessageObservation(source: str, message_id: int, time: datetime, content: Content, reply_to: int | None)`. Its `__post_init__` raises `ValueError` when `time.tzinfo is None` or `time.utcoffset() is None`.
  - The plain module-level alias `Observation = MessageObservation`. Do not use a `type` statement.

  `domain/channel/__init__.py` re-exports every name in the `X as X` form, following `src/analyst/config/__init__.py`.

- [ ] **Source observation port** (depends on Observation domain types)
  Files: `src/analyst/ports/__init__.py`, `src/analyst/ports/source.py`
  `SourceObservationProtocol(Protocol)` has the single method `observations(self) -> Iterable[Observation]`. It imports only `analyst.domain.channel` and `typing` or `collections.abc`. `ports/__init__.py` re-exports it in the `X as X` form.

### Saved-export adapter

- [ ] **SavedExportReader and its error** (depends on Source observation port)
  Files: `src/analyst/adapters/__init__.py`, `src/analyst/adapters/telegram/__init__.py`, `src/analyst/adapters/telegram/saved_export.py`
  Create the empty `adapters/__init__.py`. `telegram/__init__.py` re-exports `SavedExportReader` and `UnrecognizedExportInputError` in the `X as X` form. In `saved_export.py`:
  - **Error.** `class UnrecognizedExportInputError(ValueError)`. Its message names:
    - the page file and the block's `id` attribute, for any block-level failure;
    - the page file alone, for a missing channel title;
    - the export root, when the root has no page.
  - **Constructor.** `SavedExportReader(export_root: Path, channel_id: int | None = None)` only stores its arguments. It never reads settings or the environment.
  - **`observations()`.** Returns `tuple[MessageObservation, ...]`, parsed whole before returning. The reader satisfies the protocol structurally.
  - **Pages.** Select files in `export_root` whose names fullmatch `messages(\d*)\.html`; `messages.html` is page 1. Sort by `int` of the page number, never by name, because `messages10` must come after `messages9`. With no page, raise naming the root. Read each page as UTF-8.
  - **Parsing.** Use a subclass of `html.parser.HTMLParser` with `convert_charrefs=True`, which decodes `&lt;`, `&amp;` and numeric references. It keeps a stack of open elements, recording the class tokens and role of each.
    - **Void tags.** Define `VOID = {"br", "img", "meta", "link", "input", "hr"}`. These tags never push and never pop. Override `handle_startendtag` so that a void tag is handled as an event only (`br` gives a newline; `img` gives nothing) and does not call `handle_endtag`. `handle_endtag` ignores every tag in `VOID`. Otherwise `<img .../>` would pop the enclosing `a.photo_wrap`, and every later close would pop one level too high: a silent miscount between blocks (spec "Contact").
    - **Pops.** `handle_endtag` pops only when the closing tag matches the top of the stack.
    - **Text.** Accumulate `handle_data` pieces without stripping them.
    - **Validation.** Collect raw facts per block, then validate and build the observations in plain functions after each page is fed, so the parser stays a recorder.
  - **Recognition.**
    - **Channel title.** The title is the text of `.page_header .text.bold`, stripped. It is required only when `channel_id` is None, and then every page must have one: a page without it raises, naming the page. The source is the first page's title. The spec says the title is the same on every page, so other pages are not compared. When `channel_id` is set, `source = str(channel_id)`.
    - **Children of `.history`.** A `div.message.default` (optionally `joined`) is a message block. A `div.message.service` is a service block. An `a.pagination` is the pagination link, which is ignored. Any other element raises.
    - **Service blocks.** A negative id with a plain-text body is a date separator. A positive id whose `div.body.details` holds one `GoToMessage` link is a pin notice. Both are skipped; any other service block raises. A pin notice's link is never a reply.
    - **Message block ids.** The id must fullmatch `message(\d+)`.
    - **Children of the message's `div.body`.** The known kinds are `pull_right.date.details`, `from_name`, `reply_to.details`, `media_wrap` and `text`. Any other kind raises. `pull_left.userpic_wrap` beside the body is allowed and dropped.
    - **Time.** The `title` must fullmatch `(\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2}):(\d{2}) UTC([+-])(\d{2}):(\d{2})`. Build `timezone(sign * timedelta(hours=hh, minutes=mm))` so the sign applies to hours and minutes together. Re-raise any `ValueError` from building the `datetime` or the timezone as `UnrecognizedExportInputError`. A missing time raises.
    - **Text.**
      - Inside `div.text`, every tag is dropped and its text kept, whatever the tag: `strong`, `em`, `u`, `a`, `code`, `span` or any other. Tags inside `div.text` never raise; the spec's list of failures is closed.
      - `<br>` becomes `\n`.
      - Inner spacing is kept, including a trailing space or a final `<br>` newline that belongs to the message.
      - Only the framing is removed: a single leading `\n` if present (`s[1:]` when `s.startswith("\n")`), then a single trailing match of `re.sub(r"\n[ \t]*\Z", "", s)`. Never use `strip`/`rstrip` on the text.
      - An empty result gives `None`.
      - The double space in 8752 is the witness.
    - **Media children of `media_wrap`.**
      - `a.photo_wrap[href]` gives `Photo(href)` exactly as written; the thumbnail `img` is ignored.
      - `div.media` with `media_voice_message`, `media_video` or `media_file` gives `AbsentMedia` with the kind `"voice message"`, `"video"` or `"file"`. Its `div.description` stripped text must equal `Not included, change data exporting settings to download.`, and a description holding a link or any other text raises. The title and status are dropped.
      - `div.media_poll` gives `Poll`. The question is the stripped text of `div.question`. Each answer is the text of a `div.answer` without its `span.details`, stripped of whitespace and of the leading `- `, in order. `div.details` and `div.total` are ignored.
      - Anything else under `media_wrap` raises.
    - **Reply.** Use only the `a` inside `div.reply_to`. Its `href` must fullmatch `#go_to_message(\d+)` or `messages\d*\.html#go_to_message(\d+)`; any other form raises. The target is never resolved against the export.
  - **Order.** Observations come in page order, then block order.

### Tests

- [ ] **Saved-export reader tests** (depends on SavedExportReader and its error)
  Files: `tests/test_saved_export_reader.py`
  Write the module for strict pyright and read through a variable annotated `SourceObservationProtocol`. Locate the sample as `Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"`, and index observations by `message_id`.
  - **Sample assertions.** Assert every case the spec's "After → Tests" lists: 8700, 8865/8866, 8906/8752/8824 replies, 8752's double space, 9278, 9175, 8787, 9281, 9282, 9285, and the joined block 9240. Also assert that the ids match an independent regex scan of the raw pages for `class="message default[^"]*" id="message(\d+)"`, ascending and unique. Assert that no service id appears and that every item is a `MessageObservation`. Assert the source with `channel_id=-100123` and without it (`Traders team by Mozart`).
  - **Synthetic helper.** A small typed helper writes pages into `tmp_path` with the sample's block shape: page header, `.history`, and message blocks with a time, an optional reply, media (a photo written as a self-closing `<img .../>`) and text.
  - **Synthetic cases.**
    - Pages 9 and 10 are read in numeric order.
    - `UTC-03:30` gives `utcoffset() == -timedelta(hours=3, minutes=30)`.
    - `&lt;`, `&amp;` and a numeric reference decode.
    - A naive `datetime` passed to `MessageObservation` raises `ValueError`.
  - **Failure cases.** Each of these raises `UnrecognizedExportInputError`, and the message contains both the page name and the block id:
    - an unknown service block
    - an unknown `div.body` child
    - unknown media
    - a voice message whose description is a link
    - an unparseable time
    - a reply link in neither form

  Finish by running `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All three must be clean.