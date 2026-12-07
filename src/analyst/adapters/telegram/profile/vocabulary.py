"""The first channel's wording: the regular expressions of every message class.

Each pattern is named by the message class it reads (the vocabulary table of
``docs/workloads/telegram-signals.md``). The channel's prose is free: a pattern matches only
the standard wording, so a sentence that says something else is left alone and the message
falls to commentary or to the unprocessed mark (O4). Standard library only.

Word forms: the channel writes ``е`` and ``ё`` interchangeably (``еще``/``ещё``), so every
pattern accepts both. A negated verb (``не закрываю``, ``Стоп в БУ пока что НЕ перевожу``) is
never the action; the withhold wording is one of the standard forms below.
"""

import re

# -- pre-checks -------------------------------------------------------------------------------------------------

PINNED_RULES = re.compile(r"^🔶\s*Вся важная информация")
RISK_MARK = re.compile(r"⚠️\s*РИСК")
STATUS_STATEMENT = re.compile(
    r"\bсделка открыта\b|\bбез фиксаций\b|средня\w+\s+(?:ТВХ|входа)|\bактуальны\b", re.IGNORECASE
)
TAKES_REAFFIRMED = re.compile(r"\b(?:ТП|тейк\w*)\s+актуальны\b", re.IGNORECASE)
READY_ACK = re.compile(r"\bГотово\b|\bГотов\s*[✔✅]", re.IGNORECASE)
UNPROCESSED_WORDING = re.compile(r"\bзацепило\b|\bМДС\b|#crypto_invest\b|#stock_invest\b|#table\b")
RETARGET = re.compile(r"извиняюсь,\s*это\s+#([A-Za-z0-9]+_[ls]_\d+),\s*а не\s+#([A-Za-z0-9]+_[ls]_\d+)", re.IGNORECASE)
AMEND = re.compile(r"^\s*БУ на (\d+(?:\.\d+)?) имеется ввиду")
APOLOGY = re.compile(r"\bизвиняюсь\b", re.IGNORECASE)

# -- structure --------------------------------------------------------------------------------------------------

SEPARATOR_LINE = re.compile(r"^[\s—–|-]*$")
TAG_LINE = re.compile(r"^(?:\s*(?:/|\||,|и)\s*|#\w+\s*)+$")

# -- announcements ----------------------------------------------------------------------------------------------

DEFERRED = re.compile(r"\bотложк\w*\b|\bпоставил новую отложку\b", re.IGNORECASE)
MARKET = re.compile(r"\bс текущих\b", re.IGNORECASE)
HEDGE = re.compile(r"\bхэдж-шорт\w*\b", re.IGNORECASE)
HEDGE_OPENED = re.compile(r"\bоткрыл\w*\s+(?:(?:ещ[её]|один|нов\w*|повторн\w*)\s+){0,3}хэдж-шорт\w*\b", re.IGNORECASE)
"""«Открыл хэдж-шорт»: a short opened at market, which the export closes as a position; a bare «Хэдж-шорт» leaves the kind to the chart."""
SIZE = re.compile(r"\bна\s+(\d+(?:[.,]\d+)?)\s*СП\b", re.IGNORECASE)
ZONES = re.compile(r"\bпо\s+(голуб|син|жёлт|желт|фиолетов)\w*\s+лини\w+", re.IGNORECASE)
ZONE_PLURAL = re.compile(r"\bлиниям\b", re.IGNORECASE)
TAKE_DEFERRED = re.compile(r"\b(?:без|пока без)\s+тейка\b", re.IGNORECASE)
TIMEFRAME_CHANGE = re.compile(r"\bТФ\s+на\s+(\d+[HDWM])\b", re.IGNORECASE)
TIMEFRAME_DAILY = re.compile(r"\bпо дневке\b|\bна дневном\b")
ITEM = re.compile(r"^\s*(\d)\)\s*([A-Z0-9]{2,10})\s*-\s*на\s+(\d+(?:\.\d+)?)\s*СП\b")
HEDGE_ONE = re.compile(r"\bхэдж-шорт\w*\s+по\s+([A-Z0-9]{2,10})\s+на\s+(\d+(?:\.\d+)?)\s*СП\b", re.IGNORECASE)
LISTED_LIMITS = re.compile(r"\bлимитк\w*\s+снял\b", re.IGNORECASE)

# -- pending operations -----------------------------------------------------------------------------------------

REPLACED_WITH_MARKET = re.compile(
    r"\b(?:убрал|снял)\s+отложку\b[^.\n]*?\b(?:вошел|вошёл|зашел|зашёл|захожу)\s+по текущим"
    r"|\bпоменял\s+ТФ\b[^.\n]*?\b(?:вошел|вошёл|зашел|зашёл)\s+по текущим"
)
EQUAL_TAKES = re.compile(r"\bна равных\s+(\d+)\s+тейка\b", re.IGNORECASE)
CANCEL = re.compile(r"\b(?:снял|убрал)\s+(?:эту\s+)?отложку\b|\bэту отложку(?:\s+тоже)?\s+снял\b", re.IGNORECASE)
REPLACED_AGAIN = re.compile(r"\bвернул отложку\b", re.IGNORECASE)
ADDON_CHANGED = re.compile(r"\bпоменял параметры добора\b", re.IGNORECASE)
ADDON_SIZE = re.compile(r"\bдо\s+(\d+(?:\.\d+)?)\s*СП\b", re.IGNORECASE)
CHANGED = re.compile(r"\bпоменял отложку\b", re.IGNORECASE)
MANUAL_ACTIVATION = re.compile(r"\bактивировал вручную\b[^.\n]*?\bпо\s+(\d+(?:\.\d+)?)", re.IGNORECASE)
FILLED = re.compile(r"\bоткупился\b|\bоткупилось\b|\bоткупилась\b", re.IGNORECASE)
FILLED_ON = re.compile(
    r"\b[Оо]ткупилось\s+(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b"
)
ADDED = re.compile(
    r"\b(?:добавлюсь|добавиться|добер\w*|добр\w*)\b[^.\n]*?\bна\s+(\d+(?:[.,]\d+)?)\s*СП\b"
    r"|\bпо\s+(?:голуб|син|жёлт|желт|фиолетов)\w*\s+лини\w+[^.\n]*?\b(?:добавлюсь|добер\w*)\b"
)
HYPOTHETICAL_CHANGE = re.compile(r"\bпоменяю отложку\b", re.IGNORECASE)

# -- exits ------------------------------------------------------------------------------------------------------

EXIT_VERB = re.compile(r"\b(?:закрыл|закрыла|закрыло|закрылся|закрылась|закрылось|закрыт|зафиксировал|прошил|закрываю|вышел|вышли|выхожу|ударил|зацепил)\b", re.IGNORECASE)
TAKE_VERB = re.compile(r"\b(?:закрыл|закрылся|закрылась|закрылось|закрыт|зафиксировал|прошил|зацепил|ударил)\b", re.IGNORECASE)
NEAR_ZERO = re.compile(
    r"\b(?:около нол\w+|около нуля|в ноль|микро-профит\w*|микро-убыток\w*|мини-профит\w*|мини-убыток\w*"
    r"|небольшой минус|небольшой убыток|остаточн\w+ профит|оставш\w+ профит|текущ\w+ профит|в убытком?)\b"
)
MANUAL_WORDING = re.compile(r"\b(?:вручную|по текущим|по текущей цене|по тк[уе]щим|руками|закрываю)\b")
PRICE_AFTER = re.compile(r"\bпо\s+(~)?(\d+(?:\.\d+)?)\s*\$?(?!\s*СП)(?![\d.])")
PRICE_APPROXIMATE = re.compile(r"\(~\s*(\d+(?:\.\d+)?)\s*\$\s*\)")
TAKE_LAST = re.compile(r"\b(?:последн\w+|финальн\w+)\s+(?:тейк\w*|ТП)\b", re.IGNORECASE)
TAKE_INDEX = re.compile(r"\b(перв\w+|втор\w+|трет\w+|единственн\w+)\s+(?:тейк\w*|ТП)\b", re.IGNORECASE)
TAKE_BARE = re.compile(r"\b(?:тейк\w*|ТП)\b", re.IGNORECASE)
TAKE_RIGHT_AFTER = re.compile(r"^\s*,?\s*(?:же\s+)?(?:ещ[её]\s+)?(?:прямо\s+)?(?:в\s+)?(?:тейк\w*|ТП)\b", re.IGNORECASE)
"""The take right after the verb: «закрыл тейк», «ударил в тейк» (the take is named by no index)."""
TAKE_CANCELLED = re.compile(r"\b(перв\w+|втор\w+|трет\w+)\s+(?:тейк\w*|ТП)\s+закрыл вручную\b", re.IGNORECASE)
SHARE_AFTER = re.compile(
    r"^\s*,?\s*(?:ещ[её]\s+)?(?:же\s+)?"
    r"(?P<share>"
    r"половин[уы]\s+(?:остатка|оставш\w+)"
    r"|(?:(?:оставш\w+|вторую|последн\w+)\s+)?(?:\d+\s*/\s*\d+|треть|третью|половину|четверть|\d+\s*%)"
    r"|остаток|остатка|остатки|остатков|весь|всю|все|всё)"
    r"(?:\s+(?:позы|позиции|позицию|часть|лонга|шорта|объем|объёма))?",
    re.IGNORECASE,
)
SHARE_BEFORE = re.compile(r"(остаток|остатки|вторую половину|всю|все|всё)\s+$", re.IGNORECASE)
STATED_REMAINDER = re.compile(
    r"\bна руках\s+(?:осталась|осталось|остались)\s+(половин\w+|\d+\s*/\s*\d+|\d+\s*%)", re.IGNORECASE
)
SIZE_RESTATED = re.compile(r"^(?:.*,\s*)?на (\d+(?:\.\d+)?) СП$|^В сделке (\d+(?:\.\d+)?) СП$", re.IGNORECASE)
CLOSE_CONFIRMED = re.compile(
    r"(?P<guard>часть\s+|почти\s+)?(?:вся\s+|это\s+)?сделка(?:\s+на\s+\d+(?:\.\d+)?\s*СП)?(?:\s+полностью)?\s+закрыта\b",
    re.IGNORECASE,
)
SWEEP = re.compile(r"\bодним махом\b", re.IGNORECASE)
"""``закрыл тейк … одним махом``: the single take took the whole position, which is a confirmed close."""

# -- stop events and changes ------------------------------------------------------------------------------------

STOP_HIT = re.compile(
    r"\b(?:выбил|выбили|выбило|вылетела|вылетел)\b[^.\n]{0,60}?\bв БУ\b|\b(?:вышла|вышли)\b[^.\n]{0,60}?\bв ноль\b"
)
WITHHOLD = re.compile(r"\b(?:[Бб]ез БУ(?:\s+пока(?:\s+что)?)?|[Пп]ока что без БУ|Стоп в БУ пока что НЕ перевожу)\b")
STOP_MOVED = re.compile(r"\b[Сс]топ\s+(?:перевел\s+|сразу\s+)?в БУ\b(?:\s*,?\s*на\s+(\d+(?:\.\d+)?)\s*\$?)?")

# -- take structure ---------------------------------------------------------------------------------------------

TAKE_SPLIT = re.compile(r"\b(?:разделил|разбил|поделил)\s+(?:(?:это|его|её|ее)\s+)?(?:тейк\s+)?(?:пополам|на\s+(\d+)\s+тейка)\b", re.IGNORECASE)
EQUAL_TAKES_SET = re.compile(r"\bвыставил\s+(\d+)\s+равных\s+тейка\b", re.IGNORECASE)
TAKE_LINE = re.compile(
    r"\b(?:[Нн]а\s+(?:остаток|оставшееся)\b[^\n]*?(?:тейк\w*|ТП)|[Пп]оследн\w+\s+(?:ТП|тейк)\s+поднял"
    r"|поднял тейк|поставил ТП|поставил тейк|ставлю тейк)\b"
)
TAKE_COUNT = re.compile(r"\b(?:сделал|выставил|поставил)\s+(\d+)\s+тейка\b")
TAKE_PRICE = re.compile(r"\b(?:тейк\w*|ТП)\s*(?:на|-|—|:)?\s*(\d+(?:\.\d+)?)\s*\$")
RAISED = re.compile(r"\b(?:поднял|повыше)\b")
ON_REMAINDER = re.compile(r"остат|оставш|последн", re.IGNORECASE)

# -- bulk -------------------------------------------------------------------------------------------------------

BULK_EXIT_EXCEPT_DEALS = re.compile(r"\bвышел из всех (лонгов|шортов),\s*кроме:", re.IGNORECASE)
BULK_EXIT_EXCEPT_TICKERS = re.compile(r"\bзакрыл все оставшиеся (лонги|шорты),\s*кроме:\s*(?P<tickers>[^\n]+)", re.IGNORECASE)
KEEP_ONLY = re.compile(
    r"\bиз\s+(?:(?P<qualifier>последних)\s+)?(?:(?P<scope>хэдж-шортов|шортов|лонгов|позиций)\s+)?"
    r"остав(?:ил|ляю|лю|лял)\s+только\s+(?P<kept>#?[A-Za-z0-9]+(?:_[ls]_\d+)?)",
    re.IGNORECASE,
)
BULK_CANCEL = re.compile(r"\bвсе оставшиеся отложки\b[^.\n]*?\bснял\b|\bснял все оставшимся отложки\b", re.IGNORECASE)
EXCEPT_COMMODITY = re.compile(r"\bКроме товарки\b", re.IGNORECASE)
BULK_CLOSE_VERB = re.compile(r"\b(?:закрыл|закрыла|закрыли|вышел|вышли)\b", re.IGNORECASE)
STATUS_LIST = re.compile(r"\b(?:остались|держим|без изменений)\b", re.IGNORECASE)
TICKER_LIST_SPLIT = re.compile(r"\s*(?:,\s*|\s+и\s+|\s+)")
BUY_BACK = re.compile(r"\bоткупаю\b|\bоткуплю\b", re.IGNORECASE)
BARE_CANCEL_EMOJI = re.compile(r"^\s*Отмена\s*[^\w\s]*\s*$")

MONTHS = {
    "января": 1,
    "февраля": 2,
    "марта": 3,
    "апреля": 4,
    "мая": 5,
    "июня": 6,
    "июля": 7,
    "августа": 8,
    "сентября": 9,
    "октября": 10,
    "ноября": 11,
    "декабря": 12,
}
"""The channel's month names in the genitive, as a date is written (``4 мая``)."""
