I fixed the one minor issue in the review. In `relay.py`, I reflowed the `TelegramRelay` class docstring. The long 130-character line is gone, and the paragraph now wraps at about 80 characters like the rest of the docstring. The wording is unchanged.

Ruff and pyright are clean, and the 16 relay tests pass. I did not re-run the full suite, since only a docstring changed.

DEVIATION: none. The files matched the review's description.