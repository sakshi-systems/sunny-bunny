"""The thin CLI over the application (architecture: ``adapters/cli/``).

``observations`` reads a saved export through the intake port and prints structured observations; ``run``
composes the pipeline through the application's composition root and prints the engine's results — one
JSON object per line, or a summary of the run; with ``--live`` it runs the live loop over the channel
instead (``live``) and prints each result as it comes. The commands are composition points over the
composition root and the live loop and nothing else. They hold no engine logic and are no durable
serializer: what they print is recomputed on every run.
"""
