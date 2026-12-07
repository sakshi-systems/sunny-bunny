I applied the review's one finding. I deleted the `# type: ignore[arg-type]` from `return replace(base, **kwargs)` in `partial_take`, in `tests/test_profile_oracle.py`. `uv run pyright` shows 0 errors, `uv run ruff check .` is clean, and `uv run pytest` passes (188 tests).

No point where the files disagreed with the plan, so there are no `DEVIATION:` lines.