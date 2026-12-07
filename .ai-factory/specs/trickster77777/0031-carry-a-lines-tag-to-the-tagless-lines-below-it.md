# Carry a line's tag to the tagless lines below it

## Now

*Interpret partial takes* has landed ([0025](0025-interpret-partial-takes.md)) on top of [0021](0021-interpret-deferred-entries.md) (**Shared pins**, Tag). `_analyse` in `src/analyst/profiles/traders_team/reading.py` gives a line the tag that opens it and, in a message that opens with a pin, the tag of the message's last non-empty line when that line is a lone tag line; every other line has no tag, and a row with reference `"tag"` on it takes no part. A wording under a tagged first line, as the take wording of 8947 and 9113 stands, yields no fact from `read`.

[Reading the table](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the references, the tag among them.

## After

**Carried tag.** `_analyse` reads the lines of a message in order and keeps the carried tag of [0021](0021-interpret-deferred-entries.md) (**Shared pins**, Tag).

- A line that opens with a tag and is not a lone tag line sets the carried tag to its own tag.
- A lone tag line never sets it and never takes it.
- In a message that opens with no pin, a line that opens with no tag takes the carried tag, blank lines between the two included.
- In a message that opens with a pin, a line that opens with no tag takes the tag of the message's last non-empty line, as before, and the carried tag is not read.
- A line above every line that sets the carried tag has none, and a row with reference `"tag"` on it takes no part.

The tag of a line that opens with its own tag, the listed tags and the other references are read as before.

**Tests.** `tests/test_profile_carried_tag.py`, at the `read` layer, on the landed rows, each citing the ruling it pins. The cases:

- 8947 reads one `partial take` for `chr_l_5` and 9113 one for `xag_l_3`, each from the line below its tagged first line;
- 8803 reads exactly two `pending cancel` facts, for `zec_l_10` and `trx_l_9` in that order, and none for `link_l_11`;
- a hand-built message whose first line is the wording «закрыл половину» and whose second line opens with a deal tag and carries text no row matches reads no fact, and the same wording above a lone tag line reads none;
- 9119 reads no fact, and a hand-built message of three lone tag lines followed by the line «закрыл половину» reads none.

**Rulings.**

- `### O2 — Shares`
- `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A lone tag line that set the carried tag would tie a line that speaks of several deals to one of them: 9119 holds «Эти 3 сделки закрыл по текущим» under three lone tag lines, and 8803 holds its closing paragraph under two.
- A row with reference `"tag"` on the line «А вот эти ⟨N⟩ лимитки снял:» of 8803 takes the tag of `link_l_11`, and a cancel wording of that reference there cancels a deal the message does not name; the row of that line has reference `"listed tags"` and takes the lone tags.
- A wording of a later paragraph takes the tag of the line above it, so a tagless line that speaks of another deal than the line above it is read under that line's deal.
- Every landed test stays green, and the verdict of `interpret` on each export message is unchanged at the landed rows: 8947 and 9113 gain their fact in `read` and stay `outside the vocabulary` because the first line of each is unaccounted.
