"""The thin CLI over the saved-export observation path (architecture: ``adapters/cli/``).

It reads a saved export through the intake port and prints structured observations — a composition
point for the export reader and nothing else. It holds no engine logic and is no durable serializer:
the observations it prints are the source's, recomputed on every run.
"""
