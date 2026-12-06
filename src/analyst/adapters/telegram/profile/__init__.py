"""The first channel's text profile: this channel's tags, language and abbreviations into facts.

Source-specific grammar stays here (``tags``, ``vocabulary``, ``reading``); the common deal
engine consumes the facts without knowing the channel. Another channel would be another
profile package under ``adapters/``.
"""

from analyst.adapters.telegram.profile.profile import (
    TelegramTextProfile as TelegramTextProfile,
)
from analyst.adapters.telegram.profile.reading import Reader as Reader
from analyst.adapters.telegram.profile.reading import Recall as Recall
from analyst.adapters.telegram.profile.reading import zone_in as zone_in
from analyst.adapters.telegram.profile.reading import zone_word as zone_word
from analyst.adapters.telegram.profile.tags import Tag as Tag
from analyst.adapters.telegram.profile.tags import read_header as read_header
from analyst.adapters.telegram.profile.tags import tags_in as tags_in
