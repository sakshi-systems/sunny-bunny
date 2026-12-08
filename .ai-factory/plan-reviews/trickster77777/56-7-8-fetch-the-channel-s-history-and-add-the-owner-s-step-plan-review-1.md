## Plan Review Summary

**Plan:** 7.8 — Fetch the channel's history and add the owner's step
**Files Reviewed:** the task spec 0064; contract line 7.8 in `.ai-factory/roadmaps/trickster77777.md`; `.ai-factory/ARCHITECTURE.md`; `.ai-factory/RULES.md`; the "Checking live receipt" paragraph in `docs/workloads/telegram-signals.md`; `adapters/telegram/{client,relay,comparison,conversion,saved_export,__init__}.py`; `app/{composition,__init__}.py`; `adapters/cli/{main,__init__,__main__}.py`; `config/{relay,settings}.py`; `pyproject.toml`; `README.md`; `tests/{test_import_boundary,test_cli,native_messages,test_telegram_relay}.py`; and Telethon 1.46's `start`, `get_dialogs` and `iter_messages` in `.venv`.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture: OK.** "Dependency Rules" covers this layout. The command imports `analyst.app` and the standard library only. Composition imports the history module by its module path, inside `check_live`. `comparison.py` imports only the standard library and the domain, so importing it at the top of `composition.py` loads no Telethon. "Composition root" and the module map already describe `adapters/cli` as two commands and the owner's check as building `RelaySettings`. No change to ARCHITECTURE.md is needed.
- **Architecture: WARN (non-blocking).** The plan has composition read photo sizes with Pillow directly. The dependency rule says only that composition depends on "the adapters, the profiles and `config`". However, the governing spec's Assembly section explicitly puts the Pillow size read on the export side of `check_live`, and Pillow is already loaded through `adapters/ocr/reader.py`. So this is conformance to the spec, not a defect.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan matches contract line 7.8 and its `Spec:` tag (0064). It also matches the Phase 7 note and the governing doc's "Checking live receipt" paragraph: a separate command, a fixed photo reference with pixel-size comparison, an edited count, and nothing downloaded.

### Critical Issues
None.

I checked these points against the code:
- **`start`.** Telethon's `start()` returns the coroutine when `self.loop.is_running()` (auth.py). `Awaitable[object]`, called inside the loop, is the right facade type.
- **`get_dialogs`.** It is `async def get_dialogs(self, *args, **kwargs)`, so `async def get_dialogs(self) -> object` matches.
- **`iter_messages`.** It takes `min_id: int = 0`, `max_id: int = 0` and `reverse: bool = False`, and returns an async iterator. `types.TypeMessage` exists as `Union[MessageEmpty, Message, MessageService]`. Skipping on `isinstance(item, types.Message)` therefore drops both `MessageService` and `MessageEmpty`.
- **Photo reference.** Passing `"photo"` only for `MessageMediaPhoto` gives the same result as the spec's unconditional `"photo"`. `_content` reads `photo_path` only in the photo branch.
- **Export side.** `SavedExportReader.observations()` returns `tuple[MessageObservation, ...]`, so mapping every item to `Seen` needs no filter. With a channel id, every observation's `source` is `str(channel_id)`, the same as the live side, so the comparison's `source` field matches.
- **Missing settings.** `_relay_settings` already maps a `ValidationError` to `MissingRelaySettingsError` with the `ANALYST_TELEGRAM_*` names. Reusing it gives the naming the spec asks for.
- **Relay test fake.** `tests/test_telegram_relay.py` passes its `FakeClient` only through `monkeypatch.setattr(client_module, "new_client", factory)`. Nothing assigns it to `ClientProtocol`, so widening the protocol will not break pyright there. The plan's fallback (add stub members if needed) is harmless.
- **Import boundary.** `tests/test_cli.py`'s `ast` scan globs `adapters/cli/*.py`, so it covers `live_check.py`. `test_import_boundary` will still pass because the history import stays inside the function.
- **Sample export and README.** The sample export holds real photo files under `photos/`, with hrefs relative to the export root, so `Image.open(export_root / photo.path)` resolves. The README sentence the plan replaces exists word for word in "Repository setup", and the `#observations` link is kept.

### Positive Notes
- The facade follows the library's real call shapes, including the coroutine-or-value behaviour of `start`. It does not invent async signatures.
- `fetch_history` mirrors the relay's lifecycle: a private loop, the client built inside the loop through the module attribute so tests can patch it, `SourceFailedError` wrapping with `from exc`, disconnect errors swallowed, pending tasks cancelled, and the loop closed. A `SourceFailedError` passes through unchanged.
- Test case 4 includes a `PhotoStrippedSize` and a size that is wide but short, so the test pins "largest area" rather than largest width or largest height. That is a real silent-failure surface.
- Both choices the spec leaves open are written down as assumptions: the channel id is checked before the relay settings, and a missing photo file raises as is. Neither contradicts the spec.
- The `uv sync` / `uv lock --check` step for the new script entry point is a careful touch.

PLAN_REVIEW_PASS