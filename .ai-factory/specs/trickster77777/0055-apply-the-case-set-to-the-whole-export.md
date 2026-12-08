# Apply the case set to the whole export

## Now

The slice test of the previous task ([0054](0054-apply-the-case-set-to-each-case-through-the-composition.md)) feeds each case alone. Nothing runs the whole saved export through one engine. [Applying the set](../../../docs/workloads/telegram-signals-case-set.md) states the second mode: the whole saved export goes through one engine in original order, and the results of the case messages are compared in the same way; this mode shows what the export's own context does to a case message and reads every chart of the export. `pyproject.toml` registers one marker, `slow`, with `addopts = "--strict-markers"`.

## After

`pyproject.toml` registers `export: runs the whole saved export through the real OCR reader` in `markers` and sets `addopts = "--strict-markers -m 'not export'"`. In `tests/test_case_acceptance.py` a test marked `export` calls `compose(SavedExportReader(SAMPLE), TRADERS_TEAM_IDENTITY, RapidOcrChartReader(SAMPLE), default_registry())`, parses every printed line, groups them by `message_id`, and compares each case message with `compare_printed` under the same `DECLARED_FIELDS` and unchecked rules as the slice test (an unchecked message is reported as skipped and never counted as passed), asserting also that every case message appears among the lines.

## Contact

- Probed on this repo's pytest: with that `addopts` a bare `pytest` deselects the `export` test, `pytest -m export` runs it alone (the last `-m` wins), and `pytest -m "slow or export"` runs both. The acceptance task's verification and the phase closure run `-m export`.
- Measured at ca3741e by a scratch subclass of the landed engine on the landed reader's evidence for the whole export: of the 66 case messages 11 are unchecked and reported, 55 are compared and 50 pass, and the five declared differ; without the hole rule 48 of the 55 pass (8948 and 9090 differ); the whole run raises nothing once the repeated announcements are refused.
- That measurement holds once [0056](0056-read-a-missed-messages-references-through-its-rows.md) lands: measured at c65b73e on the whole export through the landed composition with the cached chart evidence and the reading of 0056, of the 55 compared case messages 50 pass and only the five declared differ; on the landed reading 8741 and 9274 differ as well, in their uncertainty, by marks that a list of tags under no row leaves on deals its message does not mean.
- The test reads every chart of the export, which took minutes at ca3741e (466 images); that is why it is out of the default gate.
