I renamed `_source`'s first parameter from `first` to `page` in `saved_export.py`. The error message already named whichever page had no title, so only the name changed. The error text and the callers are unchanged.

Ruff and pyright pass. I re-ran only `test_saved_export_reader.py` and `test_composition.py` (32 passed), not the full suite.

No deviations: the review's suggested code matched the file.