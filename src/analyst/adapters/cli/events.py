"""CLI: the composed local path — export → events on stdout (007 Part E).

``analyst events <export_dir> [--limit N] [--charts]`` runs the whole
Phase-6 composition: ``read_export`` → ``TradersTeamTextProfile().parse_all``
→ ``DealLedger.build`` → ``project`` → ``serialize``, printing one JSON
line per ``MessageResult``. Exit code 0.

``--limit`` caps the PRINTED lines, never the input: the projection is
a function of the whole stream — a truncated input would emit wrong
events (deals left open, bulk closures lost, continuation times
uninterpolated), and the first N lines of the full run are the honest
N-line answer.

``--charts`` (011) wires the real OCR chart reader (010) into the
composition so the profile's on-chart levels get their prices read
from the message photos. The reader the profile receives is the
path-resolving wrapper below: an export's photo hrefs are
EXPORT-RELATIVE, while the profile is path-agnostic by the 009 seam
(it hands the reader whatever the observation carries and memoizes by
that same path) — resolution belongs to this composition boundary,
the measured finding of hermes/NOTES-ocr-composition.md (through the
CLI every unresolved read fails silently with an empty reading).
Without ``--charts`` no reader is ever constructed and the default
path is byte-identical.
"""

from __future__ import annotations

import json
from pathlib import Path

from analyst.adapters.output import serialize
from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.chart import ChartReader, ChartReading
from analyst.domain.engine import DealLedger
from analyst.domain.signals import project
from analyst.profiles.traders_team import TradersTeamTextProfile


class PathResolvingChartReader:
    """A ChartReader resolving export-relative photo hrefs (011 B1).

    Placement — the CLI module, not the 010 provider module: the
    resolution is a composition-boundary concern (the export directory
    is known here, and only here), the profile stays path-agnostic per
    the 009 seam, and the 010 reader is consumed as-is. Rule: a
    relative ``image_path`` joins ``base_dir`` (the export directory);
    an absolute one passes through unchanged. A resolved path that
    does not exist is delegated as-is — the ORIGINAL path goes to the
    inner reader, whose graceful empty-reading behavior stands (the
    wrapper itself never raises and never invents a path).
    """

    def __init__(self, inner: ChartReader, base_dir: Path) -> None:
        self._inner = inner
        self._base_dir = base_dir

    def read_chart(self, image_path: Path) -> ChartReading:
        if image_path.is_absolute():
            return self._inner.read_chart(image_path)
        resolved = self._base_dir / image_path
        if not resolved.exists():
            return self._inner.read_chart(image_path)
        return self._inner.read_chart(resolved)


def run_events(
    export_dir: Path, limit: int | None, charts: bool = False
) -> int:
    """Print at most ``limit`` result lines; 0 on success.

    ``charts`` wires the OCR chart reader behind the path-resolving
    wrapper (the class above); without it no reader is ever
    constructed — the default path is byte-identical.
    """
    observations = list(read_export(export_dir))
    chart_reader: ChartReader | None = None
    if charts:
        # Imported at call time: without --charts the OCR stack never
        # loads and the reader is never constructed.
        from analyst.adapters.chart_ocr import RapidOcrChartReader

        chart_reader = PathResolvingChartReader(
            RapidOcrChartReader(), export_dir
        )
    facts = list(
        TradersTeamTextProfile().parse_all(observations, chart_reader=chart_reader)
    )
    ledger = DealLedger.build(facts)
    results = project(observations, facts, ledger)
    printed = 0
    for result in results:
        if limit is not None and printed >= limit:
            break
        print(json.dumps(serialize(result), ensure_ascii=False))
        printed += 1
    return 0
