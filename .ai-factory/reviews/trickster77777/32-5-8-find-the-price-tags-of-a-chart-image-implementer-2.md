I fixed both review points in `src/analyst/adapters/ocr/tags.py`. `pyright` reports 0 errors, `ruff check .` passes, and all 550 tests pass.

1. **cv2 conversions:** `labels` and `stats` from the first `connectedComponentsWithStats` call, and `sub_labels` and `sub_stats` from the second, are now converted with `np.asarray(..., dtype=np.int32)` right after each call. Every later comparison, slice and `NDArray` annotation therefore runs on a real numpy array, including `labels == index`, `sub_labels == sub` and `sub_stats[sub]`.
2. **Dead guard:** I removed the unreachable `fill.shape[0] == 0` branch. A comment now notes that the flat-share check above guarantees at least one fill pixel.

No `DEVIATION` points: the files matched the review.