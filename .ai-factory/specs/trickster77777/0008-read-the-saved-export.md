# Read the saved export

## Now

`src/analyst` holds an empty `__init__.py`, `py.typed` and `config/`, whose `__init__.py` re-exports `AnalystSettings` (`channel_id: int | None`). No `domain/`, `ports/` or `adapters/` package exists. `pyproject.toml` declares `pydantic` and `pydantic-settings` as its only runtime dependencies; pyright is strict over `src/analyst` and `tests`, and ruff selects `E4 E7 E9 F I`. `tests/` holds `test_settings.py`. The wheel packages `src/analyst`, so new subpackages ship as they are. [Observations](../../../docs/workloads/telegram-signals.md#observations) governs what an observation is; [ARCHITECTURE](../../ARCHITECTURE.md) ("What varies", "Dependency Rules") names `SourceObservationProtocol` as the port the product core owns and keeps Telegram HTML out of the domain.

The sample export is `reference/telegram-signals/ChatExport_2026-11-02_sample/`: the pages `messages8.html` and `messages9.html`, and `photos/`. Its markup, where a class notation such as `div.media_wrap` matches an element whose class tokens contain the listed ones, as a CSS selector does:

- **Pages.** The channel title is the text of `.page_header .text.bold`, with a newline and a trailing space around it, and is the same on every page. `a.pagination` links the neighbouring pages.
- **Message block.** `div.message.default.clearfix`, plus `joined` on a continuation, with `id="message<N>"`. Blocks are pretty-printed and nest `div`s; `br` and `img` are void.
- **Service block.** `div.message.service`. A date separator has a negative id and a plain-text `div.body.details`. A pin notice has a positive id and a `div.body.details` holding one link whose `onclick` is `return GoToMessage(<N>)`.
- **Time.** The `title` of `div.pull_right.date.details`, in the form `05.01.2026 20:21:32 UTC+06:00`; its visible text is only `HH:MM`. Every message block has one, `joined` blocks included.
- **Known children of `div.body`.** `div.pull_right.date.details`, `div.from_name` (absent on `joined` blocks), `div.reply_to.details`, `div.media_wrap` and `div.text`. `div.pull_left.userpic_wrap` sits beside `div.body`.
- **Text.** `div.text` opens with a newline and closes with a newline and indent around the content. Line breaks are `<br>` only. `strong`, `em` and `u` wrap text. Anchors are `ShowHashtag` links (text `#tag`), `ShowNotLoadedEmoji` links (text is the emoji) and external `https` links.
- **Reply.** `div.reply_to.details` holds one of two links: `<a href="#go_to_message8714" onclick="return GoToMessage(8714)">this message</a>` for a target on the same page, and `<a href="messages8.html#go_to_message8898">this message</a>` for a target on another page. A target can be an id the export does not hold.
- **Photo.** `div.media_wrap > a.photo_wrap[href]` is the full image, relative to the export root; its `img` is a thumbnail whose name is not derived from the `href` (one is `photo_5877@11-04-2026_20-52-53_thumb (1).jpg`). Messages 8865 and 8866 share one `href`, and the file name carries the first message's time.
- **Voice message, video, file.** `div.media_wrap > div.media.clearfix.pull_left.media_voice_message`, `.media_video` or `.media_file`, with a `div.title.bold` (the file's name for a file), a `div.description` reading "Not included, change data exporting settings to download." and a `div.status.details`.
- **Poll.** `div.media_wrap > div.media_poll` with `div.question.bold`, `div.details`, one `div.answer` per answer (the answer text, then `<span class="details">` with the vote count) and `div.total.details`.

## After

**Domain types.** `src/analyst/domain/__init__.py`, `src/analyst/domain/channel/__init__.py` and `src/analyst/domain/channel/observations.py` hold frozen, slotted stdlib dataclasses, re-exported as `config/__init__.py` re-exports (`X as X`):

- `Photo(path: str)`; `AbsentMedia(kind)` with `kind` one of `"voice message"`, `"video"`, `"file"`; `Poll(question: str, answers: tuple[str, ...])`.
- `Content(text: str | None, media: Photo | AbsentMedia | Poll | None)`.
- `MessageObservation(source: str, message_id: int, time: datetime, content: Content, reply_to: int | None)`.
- `Observation` is `MessageObservation`. Its `time` must be timezone-aware, or the constructor raises `ValueError`.
- The domain imports only the standard library.

**Port.** `src/analyst/ports/__init__.py` and `src/analyst/ports/source.py` hold `SourceObservationProtocol`, a `Protocol` with `observations(self) -> Iterable[Observation]`. It imports only domain types.

**Reader.** `src/analyst/adapters/__init__.py`, `src/analyst/adapters/telegram/__init__.py` and `src/analyst/adapters/telegram/saved_export.py` hold `SavedExportReader(export_root: Path, channel_id: int | None = None)` and the `ValueError` subclass `UnrecognizedExportInputError`, both re-exported from `adapters/telegram/__init__.py`. The reader conforms to `SourceObservationProtocol`, parses with the standard library's `html.parser` (files read as UTF-8), adds no dependency and never reads settings or the environment; composition passes `channel_id`.

- **Pages.** The pages are the files in `export_root` named `messages.html` (page 1) or `messages<digits>.html`, read in numeric order of the page number. Other files are not pages. A root with no page raises `UnrecognizedExportInputError` naming the root.
- **Eager read.** `observations()` returns a tuple, parsed whole before the first observation is handed out. It yields `MessageObservation` only.
- **Order.** Observations come in page order, then block order.
- **Source.** `str(channel_id)` when `channel_id` is set, otherwise the channel title with surrounding whitespace removed.
- **Time.** An aware `datetime` from the block's `date details` title: day, month, year, hours, minutes and seconds, and the `UTC±HH:MM` offset, whose sign applies to its hours and minutes together.
- **Text.** The content of `div.text` as plain text: each `<br>` is `\n`, entities are decoded, tags are dropped and their text and anchor text are kept, inner spacing is kept as it is, and only the framing newline and indent around the content are removed. No `div.text`, or one that is empty after that, gives `None`.
- **Media.** `a.photo_wrap[href]` gives `Photo` with the `href` as written. A voice message, video or file whose description is the "Not included" line gives `AbsentMedia` with its kind, and nothing of its title or status is kept. A poll gives `Poll` with the question's text and each answer's text without its vote span, in order, and nothing is validated beyond that.
- **Reply.** The integer after `go_to_message` in the `href` of the link inside `div.reply_to`, in either form, as given; it is never resolved against the export.
- **Skipped.** Date separators and pin notices. The sender, the userpic and the pagination link are recognized and not carried.
- **Unrecognized input.** `UnrecognizedExportInputError` names the page file and the block's `id` attribute for each of these kinds and nothing else: a child of the page's `.history` that is neither a message block, a service block nor the pagination link; a service block that is neither a date separator nor a pin notice; a message block whose id is not `message<digits>` or whose time is missing or does not parse (a regular-expression `fullmatch` of the title and the building of the `datetime` and its offset, any failure re-raised as this error); a child of `div.body` of an unknown kind; media of none of the five kinds, or a voice message, video or file whose payload is included, that is whose description is not the "Not included" line; a reply link in neither form; a missing channel title when `channel_id` is not set. With no page in the root the error names the root.

**Tests.** `tests/test_saved_export_reader.py`, typed for strict pyright, reads through a variable typed `SourceObservationProtocol`. On the sample export:

- 8700: time `2026-01-05 20:21:32+06:00`; text `📌 1000PEPE / USDT - 1D`, a blank line, `Отложка`, a blank line, `#1000pepe_l_25`; photo path `photos/photo_5759@05-01-2026_20-21-32.jpg`; no reply.
- 8865 and 8866: the same photo path; 8865 at `20:52:53` and 8866 at `20:53:14`, both `+06:00` on 2026-04-11.
- 8906: reply target 8898 from the cross-page form; 8752: reply target 8714 from the same-page form; 8824: reply target 8823, which the export does not hold.
- 8752: the text begins `#chz_l_4  - поменял`, with its two spaces.
- 9278: the text contains `• НОВЫХ торговых`, the `<u>` gone; 9175: the text is `#link_l_11 - закрыл второй тейк`, a blank line, `Сделка закрыта ✔`, a blank line, `+1.5 СП (в сделке было 2СП)`, the emoji anchor's text kept and the `<strong>` gone.
- 8787: no text (`None`) and `AbsentMedia("voice message")`; 9281: `AbsentMedia("file")` with text; 9282: `AbsentMedia("video")` with text; 9285: a `Poll` whose question is `Нужны новые сделки по альте даже если BTC не выполнил условия выхода из боковика?` and whose answers are `Да` and `Нет`, with its text `Сначала прослушайте аудио-сообщение выше`.
- 9240: a `joined` block with its own time `2026-09-25 17:50:24+06:00`, reply target 9236 and photo path `photos/photo_6196@25-09-2026_17-50-24.jpg`.
- Every `message default` id found by an independent scan of the raw pages appears exactly once, in ascending order, and no service block's id appears; every observation is a `MessageObservation`.
- With `channel_id=-100123` the source is `-100123`; without it, the title without its trailing space.

On synthetic exports built in `tmp_path` by a small typed helper in the test module, which writes pages with the sample's block shape: pages 9 and 10 read in numeric order; a `UTC-03:30` title gives an offset of minus three and a half hours; `&lt;`, `&amp;` and a numeric character reference decode; an unknown service block, a `div.body` child of an unknown kind, media of an unknown kind, a voice message whose description is a link, an unparseable time and a reply link in neither form each raise `UnrecognizedExportInputError` naming the page and the block.

## Contact

- Sorting page names as strings puts `messages10.html` before `messages9.html`, so the number is parsed from the name.
- The visible `HH:MM` of `date details`, a date separator and a photo's file name each disagree with the block's own time somewhere in the export (message 8866 against the name of its photo); only the `title` carries seconds and the offset. `UTC-03:30` read as minus three hours plus thirty minutes is wrong by an hour.
- `HTMLParser.handle_data` delivers a text in several pieces, and collapsing or stripping inner whitespace changes a message's text without any error; the double space in 8752 is the sample's witness. `<br>` is a start tag with no end tag.
- Block boundaries come from tracking `div` depth; a miscount puts one message's reply, media or text into the next, and the output still parses.
- Only the link inside `div.reply_to` is a reply; the pin notice's `GoToMessage` link is not, and the page named in a cross-page link says where the target lies, not which id.
- The full image's path is the `a.photo_wrap` `href`; the thumbnail's name cannot be turned into it.
