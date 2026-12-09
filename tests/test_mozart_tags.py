"""The tag grammar of «Traders team by Mozart» (O1, O5, FACT-13): ``#<ticker>_<l|s>_<n>``."""

from __future__ import annotations

import pytest
from mozart_support import read

from analyst.domain.channel import EntryCancel, EntryChange
from analyst.profiles.mozart.tags import find_tags, parse_tag, symbol_of, tag_token


def tag(text: str):  # noqa: ANN201 — test helper
    parsed = parse_tag(text)
    assert parsed is not None, text
    return parsed


def test_single_and_double_letter_tickers_are_valid_symbols_o1() -> None:
    assert tag("#h_l_1").symbol == "H"
    assert tag("#at_l_1").symbol == "AT"
    assert tag("#h_l_1").side == "long" and tag("#at_l_1").side == "long"


@pytest.mark.parametrize(
    ("tag", "token", "side", "number", "symbol"),
    [
        ("#btc_l_23", "btc", "long", 23, "BTC"),
        ("#btc_s_6", "btc", "short", 6, "BTC"),
        ("#1000pepe_l_25", "1000pepe", "long", 25, "1000PEPE"),
        ("#1inch_l_4", "1inch", "long", 4, "1INCH"),
        ("#xmr_l_3", "xmr", "long", 3, "XMR"),
        ("#hype_s_1", "hype", "short", 1, "HYPE"),
    ],
)
def test_tag_reads_token_side_number_and_symbol(tag: str, token: str, side: str, number: int, symbol: str) -> None:
    parsed = parse_tag(tag)
    assert parsed is not None
    assert (parsed.token, parsed.side, parsed.number, parsed.symbol, parsed.deal) == (token, side, number, symbol, tag.removeprefix("#"))


def test_the_side_is_the_tags_letter_o5() -> None:
    assert tag("#zen_l_1").side == "long"
    assert tag("#xrp_s_2").side == "short"


@pytest.mark.parametrize(
    "text",
    ["#info", "#btc_long_23", "#btc_l_", "btc_l_23", "#btc_l_23a", "#btc_x_23", "#_l_1"],
)
def test_what_is_not_a_deal_tag(text: str) -> None:
    assert parse_tag(text) is None
    assert find_tags(text) == ()


@pytest.mark.parametrize("text", ["#btc_l_23", "#BTC_L_23", "#btc_L_23", "#Btc_l_23", "#XRP_s_2", "#xrp_S_2"])
def test_the_deal_id_is_the_normalized_tag_o1(text: str) -> None:
    """The export writes lower-case tags; should the channel write mixed case, the deal id is still the
    normalized tag — one ledger deal per tag, as the symbol is one upper-case symbol (O1)."""
    parsed = tag(text)
    assert parsed.deal == text.lower().removeprefix("#") and parsed.text == text


def test_an_update_under_a_mixed_case_tag_reaches_the_normalized_deal() -> None:
    assert read("#BTC_L_23 - поменял отложку")[0].deal == "btc_l_23"
    assert read("#btc_L_23 - поменял отложку")[0].deal == "btc_l_23"


def test_the_rules_tag_info_is_not_a_deal_tag() -> None:
    assert find_tags("Вся важная информация\n#info") == ()


@pytest.mark.parametrize(
    ("symbol", "token"),
    [("1000PEPE", "1000pepe"), ("H", "h"), ("AT", "at"), ("BTC", "btc"), ("XAUT", "xaut"), ("XCUUSD", "xcu"), ("UKO", "uko")],
)
def test_the_tag_is_the_lower_case_symbol_minus_a_quote_suffix(symbol: str, token: str) -> None:
    assert tag_token(symbol) == token


@pytest.mark.parametrize(
    ("token", "symbol"),
    [("btc", "BTC"), ("1000pepe", "1000PEPE"), ("h", "H"), ("xcu", "XCUUSD"), ("xaut", "XAUT"), ("uko", "UKO")],
)
def test_the_symbol_of_a_tag_token_without_an_announce_is_the_token_upper_cased(token: str, symbol: str) -> None:
    """FACT-13: when no announce is in the window the symbol is the tag's own token — the commodity that
    writes its quote into the symbol keeps it (8893: «Медь (XCUUSD)» → #xcu_l_1)."""
    assert symbol_of(token) == symbol


def test_several_tags_in_one_message_pipe_and_list_separators() -> None:
    assert [tag.deal for tag in find_tags("#btc_s_6 | #eth_s_5 | #xrp_s_2")] == ["btc_s_6", "eth_s_5", "xrp_s_2"]
    assert [tag.deal for tag in find_tags("#zen_l_1\n#dash_l_5\n#h_l_1\n#at_l_1")] == ["zen_l_1", "dash_l_5", "h_l_1", "at_l_1"]
    assert [tag.deal for tag in find_tags("#vvv_l_2 и #trx_l_8")] == ["vvv_l_2", "trx_l_8"]


def test_an_update_under_a_tag_carries_the_tags_side_and_symbol_and_no_quote_fact13() -> None:
    """The text of an update states no symbol: the tag's token is the symbol, the quote stays unknown
    and the ledger keeps the announce's own values (the engine fills what the deal lacks)."""
    (fact,) = read("#wlfi_l_1 - снял эту отложку")
    assert isinstance(fact, EntryCancel)
    assert (fact.side, fact.symbol, fact.quote, fact.timeframe) == ("long", "WLFI", None, None)


def test_an_update_under_a_commodity_tag_names_the_commodity_symbol() -> None:
    (fact,) = read("#xcu_l_1 - поменял отложку")
    assert isinstance(fact, EntryChange)
    assert (fact.symbol, fact.quote) == ("XCUUSD", None)
