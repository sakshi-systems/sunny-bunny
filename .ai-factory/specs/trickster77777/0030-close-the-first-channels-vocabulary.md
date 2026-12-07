# Close the first channel's vocabulary

## Now

*Interpret listed-tag and bulk exits* has landed ([0029](0029-interpret-listed-tag-and-bulk-exits.md)). Every row of the docs table is in `rows/`, the listed remarks are in `rows/remarks.py`, and `interpret` yields facts or an outcome for any message ([0021](0021-interpret-deferred-entries.md), **Shared pins**). The family tests assert whole messages only where the rows landed at their time accounted for them, and `tests/profile_expectations.py` holds the literals of the rows that cite export messages.

[First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) states the table, the listed remarks and the wordings decided outside the vocabulary, and [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks) what an unaccounted clause makes of a message. [The case set](../../../docs/workloads/telegram-signals-case-set.md) states the compared fields.

## After

**Tests.** `tests/test_profile_vocabulary.py`, on the export read through `SavedExportReader`, each citing the rule it pins. The cases:

- each case message through `interpret` against the oracle: an outcome case yields its `Outcome` with the case's kind and reason, and a signal case yields a tuple of as many facts as the case has results, each compared with its result;
- the wordings of the code's rows of roles `action`, `qualifier` and `outcome` equal the wordings of the docs table, and the wordings of the rows of role `remark` equal the listed remarks of the docs;
- the wordings of `EXPECTED` equal the wordings of the docs table whose cell cites export messages;
- 8908, 8918, 8926, 8943, 8950, 8999, 9000, 9143 and 8971, the family of «убрал отложку», each yield `not processed` with `outside the vocabulary`;
- 9085 and 9238, which carry «у финального тейка», and 8856, 8885, 8891 and 8951, which carry «готово», each yield `not processed` with `outside the vocabulary`;
- 8712 and 9202, the multi-tag layouts, each yield `not processed` with `outside the vocabulary`, and 8803 yields its two `pending cancel` facts;
- 9281, 9282 and 9285, the file, the video and the poll of the export, each yield `not processed` with `outside the vocabulary`.

**Rulings.**

- `### O4 — Vocabulary absent from the sample`
- `### O7 — Bulk exits`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The run over the case set is the first place where the rows of all families meet in one message; a row that overlaps another's wording shows there as a clause the longer wording leaves unaccounted.
- The wording is the identity of a row in the docs and in the code, and a wording changed in one and not the other leaves messages `outside the vocabulary` with no signal.
- A row added for part of the wordings decided outside the vocabulary drops the rest of its message unseen, and the cases above fail it.
- A case result whose message the profile reads into fewer facts than the case holds results fails the count, and one read into more fails the pairing.
