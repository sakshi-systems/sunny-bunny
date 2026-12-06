"""The output adapter: the shared result form printed as JSON, and a run's summary.

One adapter consumes the shared result form across profiles. It prints a result exactly as
``to_dict()`` gives it — flags, ``wire`` marks and the deal's state ``after`` included — as JSON
lines or as one JSON array (:mod:`~analyst.adapters.output.json_output`), and summarizes a run
from the engine's snapshot and its results (:mod:`~analyst.adapters.output.summary`). It marks
nothing itself: the wire support a result carries was decided in the domain and is only printed.
"""

from analyst.adapters.output.json_output import result_to_json as result_to_json
from analyst.adapters.output.json_output import write_json_array as write_json_array
from analyst.adapters.output.json_output import write_json_lines as write_json_lines
from analyst.adapters.output.summary import RunSummary as RunSummary
from analyst.adapters.output.summary import format_summary as format_summary
from analyst.adapters.output.summary import summarize as summarize
