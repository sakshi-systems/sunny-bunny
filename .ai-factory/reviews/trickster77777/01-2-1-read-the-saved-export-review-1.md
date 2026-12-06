## Code Review Summary

**Files Reviewed:** 9 code and test files, plus the run's `.ai-factory/` artifacts (plan, plan reviews, sidecar, implementer log and the heads' buffer edits)
**Risk Level:** 🟢 Low

I read every file at commit `1a795e0` in a separate worktree, which I have since removed. The run's HEAD was never moved. In that worktree, `uv run pyright` gives 0 errors, `uv run ruff check .` passes and `uv run pytest` passes all 39 tests.

### Context Gates
- **Architecture: OK.** The domain package imports only the standard library. The port imports only `analyst.domain.channel`. Telegram HTML stays in the adapter, which depends only on domain types. This matches ARCHITECTURE.md "Dependency Rules" and the "Source intake" axis.
- **Rules: OK.** RULES.md sets no project-specific rules. The `X as X` re-exports follow the existing `config/__init__.py`.
- **Roadmap: OK.** The commit implements the contract line for task 2.1 in `.ai-factory/roadmaps/trickster77777.md`. That line's spec is `0008-read-the-saved-export.md`, and the governing spec is `docs/workloads/telegram-signals.md` § Observations. I checked the code against all three.

### Critical Issues
None.

I checked these points specifically:
- **Page order.** Pages are sorted by their integer number, and `messages.html` counts as page 1. A synthetic test covers pages 9 and 10.
- **Void tags.** They never push or pop. The `<img/>` that closes itself no longer pops `a.photo_wrap`. After parsing, both sample pages end with only the document root left open, so block depth is never miscounted.
- **Time.** The time title must match the pattern exactly. The offset sign applies to hours and minutes together, so `UTC-03:30` gives -3.5 h. Any `ValueError` from `timezone` or `datetime` is re-raised as `UnrecognizedExportInputError`, which the test with 31.02 confirms.
- **Text framing.** Only a single leading `\n` and a single trailing `\n[ \t]*` are removed, and nothing is stripped. In the sample, no observation's text starts or ends with whitespace, and no text is made only of whitespace.
- **Poll answers.** The `span.details` vote count is skipped and the `- ` bullet is removed, which gives `Да` and `Нет`.
- **Service blocks.** A date separator needs a negative id and a body with no child elements. A pin notice needs a positive id and exactly one `a` whose `onclick` matches `return GoToMessage(N)`. Every other service block raises.
- **Error messages.** Every block-level `_Failure` is re-raised with the page name and the block id. An empty root names the root, and a page without a channel title names the page.
- **Tests.** The independent regex scan of ids is compared to the reader's output for exact equality. That also proves no service id appears, including the positive pin-notice ids 9279 and 9290.

### Positive Notes
- The parser only records a tree. All validation and building happens in small plain functions afterwards, as the plan asked. This keeps the code that recognizes markup easy to read and test.
- Failures inside a block use a private `_Failure`, and one `except` adds the page and block id. Every failure kind therefore reports where it happened in the same way, without repeating that code.
- `observations()` returns a tuple built from every page, so a failure on a late page means no partial result is ever returned.
- The failure tests are parameterized over one shared block helper. Each case checks both the page name and the block id in the message.
- A probe showed that one unclosed inline tag inside a `div.text` swallows the following blocks on that page into that message's text, with no error. The governing spec rules this out of scope: "The reader recognizes the export's structure and does not validate malformed HTML." Telegram also escapes message text when it writes the export. So this is conformance, not a defect.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0008-read-the-saved-export.md` / `docs/workloads/telegram-signals.md` § Observations — The spec defines a pin notice as a `div.body.details` holding one link whose `onclick` is `return GoToMessage(<N>)`, and the code follows that exactly. The sample's two pin notices both point to messages on the same page. For replies, the spec itself shows that a target on another page is written as `href="messages8.html#go_to_message…"` with no `onclick`. A pin notice whose target is on another page is likely written the same way. The reader would then reject it with a loud `UnrecognizedExportInputError` when reading a fuller real export. This fails loudly, not silently, and widening the pin-notice definition is the spec's decision, not this task's.

REVIEW_PASS