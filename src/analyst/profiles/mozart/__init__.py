"""The profile of «Traders team by Mozart»: the first channel's tags, announcements and entry lifecycle.

The grammar lives in tables — one module per message family — and the profile composes them
(``profile.py``): every observation yields at least one fact, nothing is guessed, and what the text
leaves to the chart is carried unresolved for the image phase (Phase 4a).
"""

from .profile import MozartProfile as MozartProfile

__all__ = ["MozartProfile"]
