"""CLI entry point: stream export observations as JSON lines."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.observation import SourceObservation


def _to_json_line(observation: SourceObservation) -> str:
    """Render one observation as a single JSON line."""
    record = asdict(observation)
    time = observation.time
    record["time"] = time.isoformat() if time is not None else None
    return json.dumps(record, ensure_ascii=False)


def run_observations(export_dir: Path, limit: int | None) -> int:
    """Print at most ``limit`` observations as JSON lines."""
    printed = 0
    for observation in read_export(export_dir):
        if limit is not None and printed >= limit:
            break
        print(_to_json_line(observation))
        printed += 1
    return 0
