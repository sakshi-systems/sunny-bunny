I'm finishing the review: the sample's tag inventory shows one parser trap that the plan should pin down. Here is the full review.

## Plan Review Summary

**Plan:** 2.1 — Read the saved export
**Risk Level:** 🟡 Medium. The plan is sound, but one detail of the parser can silently mix up message blocks.

### Context Gates
- **Roadmap:** OK. The plan's heading matches task 2.1 in `.ai-factory/roadmaps/trickster77777.md`, whose `Spec:` tag names `.ai-factory/specs/trickster77777/0008-read-the-saved-export.md`. I read that spec and the governing section `docs/workloads/telegram-signals.md` § Observations. The plan covers every point in the spec's "After" and "Contact" sections.
- **Architecture:** OK. The domain uses only the standard library. The port imports only domain types. Telegram HTML stays in `adapters/telegram/`, and the reader reads no settings, as "Dependency Rules" and "What varies" in `ARCHITECTURE.md` require.
- **Rules:** OK. `RULES.md` sets no project-specific rules.

### Checks against the codebase
- The `X as X` re-export style matches `src/analyst/config/__init__.py`. The new packages ship through `packages = ["src/analyst"]` in `pyproject.toml`. Pyright strict already covers `src/analyst` and `tests`.
- The sample is tracked in git: 1022 files under `reference/`. `Path(__file__).parents[1] / "reference/…"` resolves to it.
- The plan's three assumptions all hold against the sample:
  - Poll answers have the form `- Да <span class="details">83 votes</span>`.
  - Voice, video and file blocks have a nested `div.body`. The tags `body` appear 580 times: 576 message blocks plus 4 media blocks.
  - The class `total details&#x09;` occurs once.
- Every `div.text` opens with `\n` and closes with `\n` plus 7 spaces. Its only inner tags are `strong`, `em`, `u`, `a` and `br`.
- Reply hrefs come only in the two forms the plan accepts (`#go_to_messageN` 302 times, `messages8.html#go_to_messageN` 30 times). The two pin notices (9279, 9290) match the plan's pin-notice rule.
- The independent id scan finds 576 ids, ascending and unique. The `a.pagination` link sits directly under `.history`, as the plan assumes.

### Issues

1. **A self-closing `<img .../>` can pop the wrong element off the parser stack (silent block miscount).** Running `HTMLParser` over the sample shows that `img` (470 times) and `meta`/`link` always arrive through `handle_startendtag`. Only `br` arrives as a bare start tag.
   - By default, `handle_startendtag` calls `handle_starttag` and then `handle_endtag`.
   - The plan says void tags "never push", and also that the parser tracks "every open element". If `handle_endtag` pops on any end tag, `<img .../>` will pop the enclosing `a.photo_wrap`. Every later close then pops one level too high.
   - This is exactly the hazard the spec's Contact section warns about: a miscount puts one message's reply, media or text into the next, and the output still parses.
   - **Fix in the plan:** state that `handle_endtag` ignores void tags (`br`, `img`, and also `meta`/`link`), or that `handle_startendtag` is overridden so that void tags neither push nor pop.

2. **The plan doesn't say what the missing-title error names.** The plan says the error names "the page file and the block's `id` attribute, or the root when there is no page". A missing `.page_header .text.bold` has no block, so add one line saying the error names the page. The plan also doesn't say which page's title is used when pages differ. The spec says the title is the same on every page, so "the first page's title, and any page without one raises" is enough.

3. **The text rule lists specific tags, which could add an error the spec rules out.** The plan says to drop "the tags of `strong`, `em`, `u` and `a`". The spec says *all* tags inside `div.text` are dropped and their text kept, and its list of loud failures ends with "and nothing else". Say that any tag inside `div.text` is dropped and its text kept. Otherwise an implementer may raise on `code` or `span`, which the spec doesn't allow.

4. **Framing removal could also strip real content (minor).** The plan says to remove "one leading `\n` and the trailing `\n` plus indentation". Keep this to a single match of the `\n` plus spaces at the very end, for example with `re.sub(r"\n[ \t]*\Z", "", s)`. A plain `rstrip("\n ")` would also remove a final `<br>` newline, and a trailing space that belongs to the message.

### Positive Notes
- Parsing pages by number, applying the offset sign to hours and minutes together, and re-raising `datetime`/`timezone` failures as the reader's error all match the spec's Contact section exactly.
- Recording raw facts in the parser and validating them in plain functions afterwards keeps the parser simple and the validation easy to test.
- Checking the ids against an independent regex scan of the raw pages is a strong test that the depth tracking is right.
- The plain module-level `Observation = MessageObservation` alias is the right choice here. A `type` statement would create a `TypeAliasType`, not a usable class.