I fixed the one minor issue the review raised. The "no channel title" error is now built in one place, the `_source` helper in `saved_export.py`.

`observations()` still checks every later page for a title when no `channel_id` is set. It now does that by calling `_source` on each of those pages instead of building its own f-string. Page 1's title is looked up once, and a later untitled page still raises an error naming that page.

Ruff and pyright pass. I re-ran only `test_saved_export_reader.py` and `test_composition.py` (32 passed), not the full suite.

No deviations: the review's suggested code matched the file.