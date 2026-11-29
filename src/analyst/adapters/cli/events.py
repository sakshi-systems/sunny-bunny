"""CLI: the composed local path — export → events on stdout (007 Part E).

``analyst events <export_dir> [--limit N]`` runs the whole Phase-6
composition: ``read_export`` → ``TradersTeamTextProfile().parse_all`` →
``DealLedger.build`` → ``project`` → ``serialize``, printing one JSON
line per ``MessageResult``. Exit code 0.

``--limit`` caps the PRINTED lines, never the input: the projection is
a function of the whole stream — a truncated input would emit wrong
events (deals left open, bulk closures lost, continuation times
uninterpolated), and the first N lines of the full run are the honest
N-line answer.
"""

from __future__ import annotations

import json
from pathlib import Path

from analyst.adapters.output import serialize
from analyst.adapters.telegram.export_html import read_export
from analyst.domain.engine import DealLedger
from analyst.domain.signals import project
from analyst.profiles.traders_team import TradersTeamTextProfile


def run_events(export_dir: Path, limit: int | None) -> int:
    """Print at most ``limit`` result lines; 0 on success."""
    observations = list(read_export(export_dir))
    facts = list(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    printed = 0
    for result in results:
        if limit is not None and printed >= limit:
            break
        print(json.dumps(serialize(result), ensure_ascii=False))
        printed += 1
    return 0
