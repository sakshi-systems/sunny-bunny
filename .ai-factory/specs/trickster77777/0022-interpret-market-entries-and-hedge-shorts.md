# Interpret market entries and hedge-shorts

## Now

*Interpret deferred entries* has landed ([0021](0021-interpret-deferred-entries.md), **Shared pins**). `rows/announcements.py` holds the deferred rows and the qualifier rows «на ⟨N⟩ СП», «без тейка», «по голубым линиям» and «по желтым линиям». `read` resolves a row with reference `"tag"` and `"reply"` and yields `deferred entry` facts and nothing else: a message with «С текущих», «Хэдж-шорт» or a hedge-short list yields none, no row has reference `"listed tags"`, and no code reads the tags of lone tag lines.

[Announcements](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows, the list row and its list line, and [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the gaps, the ticker's form and one fact per deal reference.

## After

**Rows.** `rows/announcements.py` gains action rows with reference `"tag"` and `requires_pin`.

- «С текущих» builds `market entry`, execution kind `market`, no levels, no size, no stop, and gaps on `levels` (`LEVELS_ON_CHART`) and `stop` (`STOP_ON_CHART`).
- «Хэдж-шорт» builds `entry`, execution kind `not stated`, and gaps on `action class` (`ACTION_CLASS_NOT_STATED`), `execution kind` (`EXECUTION_KIND_NOT_STATED`), `levels` (`LEVELS_ON_CHART`) and `stop` (`STOP_ON_CHART`).

«С текущих» in a message with no pin or no deal tag takes no part: the row's reference or its pin is absent.

**Listed tags.** A row with reference `"listed tags"` takes the deal tags of the message's lone tag lines ([0021](0021-interpret-deferred-entries.md), **Shared pins**, Tag), a line holding one tag or several separated by «|», in the order the message lists them, and yields one fact per tag. A row with this reference needs at least one such tag.

**List rows.** `rows/announcements.py` gains the action row «Открыл хэдж-шорты на ⟨TF⟩-ТФ:», with reference `"listed tags"`, whose own 📌 line is its wording and needs no other pin, and the qualifier row «⟨k⟩) ⟨TICKER⟩ - на ⟨N⟩ СП».

- The action row builds, per tag, an `entry` as «Хэдж-шорт» does (execution kind `not stated`, gaps on `action class`, `execution kind`, `levels` and `stop`), with `timeframe` the slot ⟨TF⟩.
- The qualifier row is a list line: the ticker of the list line is joined to the tag whose ticker it names, and that tag's fact takes the size `Decimal(N)`. A tag whose ticker no list line names has no size.
- The ⟨TICKER⟩ slot of the list line names which tag takes the size; it states no ticker of its own.

**Tests.** `tests/test_profile_entries.py`, each citing the ruling it pins. The cases:

- 8720, 8722, 8753 and 8884 yield through `interpret` one `market entry` fact each, with its remarks ignored; 8720 is the message of the ticker `H`, whose fact carries ticker `H`;
- 8808 yields one `entry` fact with its gaps on `action class`, `execution kind`, `levels` and `stop`;
- 9202 yields from `read` one `market entry` for the last tag of the message and not for the tag inside its bracket, and `outside the vocabulary` from `interpret`;
- 9286, whose prose says «с текущих» with no pin and no tag, yields no fact from `read`;
- a hand-built commodity pin gives the timeframe to a `market entry`;
- 8833 yields through `interpret` three `entry` facts in the order of its tags row, with tags `btc_s_6`, `eth_s_5` and `xrp_s_2`, tickers `BTC`, `ETH` and `XRP`, direction `short`, timeframe `1D`, and sizes 3, 3 and 1 asserted by hand;
- a hand-built list whose tags are on separate lines yields the same facts in their line order;
- a hand-built tag whose ticker no list line names yields an `entry` with no size.

**Rulings.**

- `### O1 — Tickers`
- `### O4 — Vocabulary absent from the sample`
- `### O5 — Hedge semantics`
- `### O12 — «на всю малину» (2026-11-29, Q12)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The engine opens a `market entry` with no levels as a deal with no entries and no takes, and its stop is `none` with an uncertainty; the gaps keep the image's part explicit.
- A single-letter ticker is a ticker: a ticker form that needs two letters reads «#h_l_1» as no tag.
- «с текущих» occurs in prose that no row owns; a row matched without its pin and tag yields a fact for a sentence.
- The list's 📌 line is no pin of the table's other rows: it is the wording of its row, and the tags row ends the message the way a pin message's tag does.
- A fact per tag under a short direction opens one deal per tag; the order of facts is the order of the tags row, and a different order changes which message-order result belongs to which deal.
- The sizes of the list line are per ticker, and a size read from the wrong line gives a deal 3 СП where the list says 1.
