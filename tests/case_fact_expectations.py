"""The representative cases' expected facts, copied verbatim from the reference expectations.

Each value is the JSON of one case's ``facts`` as the reference records them, kept as text so the copy
stays byte-faithful; the profile tests load it and compare the profile's facts field by field on the
fields each case lists. The reference directory itself is never read from the tests. The messages
beside them live in :mod:`tests.profile_messages`. This copy is rewritten from
``reference/telegram-signals/expectations/cases.json`` by ``scripts/regenerate_case_fixtures.py``.
"""

FACTS: dict[str, str] = {
    'A01': """[
 {
  "kind": "entry_announced",
  "deal": "1000pepe_l_25",
  "side": "long",
  "ticker": "1000PEPE",
  "timeframe": "1D",
  "entry_kind": "deferred",
  "size": "1",
  "takes": [
   "0.008815"
  ],
  "stop": "0.003720"
 }
]""",
    'A02': """[
 {
  "kind": "entry_announced",
  "deal": "zen_l_1",
  "side": "long",
  "ticker": "ZEN",
  "timeframe": "1D",
  "entry_kind": "market",
  "size": "1"
 }
]""",
    'A03': """[
 {
  "kind": "entry_announced",
  "deal": "h_l_1",
  "side": "long",
  "ticker": "H",
  "timeframe": "4H",
  "entry_kind": "market",
  "size": "1"
 }
]""",
    'A04': """[
 {
  "kind": "entry_announced",
  "deal": "btc_l_23",
  "side": "long",
  "ticker": "BTC",
  "timeframe": "1D",
  "entry_kind": "deferred",
  "size": "3",
  "zones": "cyan",
  "takes": [],
  "take_deferred": true
 }
]""",
    'A05': """[
 {
  "kind": "entry_announced",
  "deal": "sol_l_24",
  "side": "long",
  "ticker": "SOL",
  "timeframe": "1D",
  "entry_kind": "deferred",
  "size": "2",
  "takes": [],
  "take_deferred": true
 }
]""",
    'A06': """[
 {
  "kind": "entry_announced",
  "deal": "btc_s_6",
  "side": "short",
  "ticker": "BTC",
  "timeframe": "1D",
  "entry_kind": "market",
  "size": "3"
 },
 {
  "kind": "entry_announced",
  "deal": "eth_s_5",
  "side": "short",
  "ticker": "ETH",
  "timeframe": "1D",
  "entry_kind": "market",
  "size": "3"
 },
 {
  "kind": "entry_announced",
  "deal": "xrp_s_2",
  "side": "short",
  "ticker": "XRP",
  "timeframe": "1D",
  "entry_kind": "market",
  "size": "1"
 }
]""",
    'A07': """[
 {
  "kind": "entry_announced",
  "deal": "bnb_s_6",
  "side": "short",
  "ticker": "BNB",
  "timeframe": "1D",
  "entry_kind": "market",
  "size": "1.5"
 }
]""",
    'A08': """[
 {
  "kind": "entry_announced",
  "deal": "op_l_7",
  "side": "long",
  "ticker": "OP",
  "timeframe": "1D",
  "entry_kind": "market",
  "size": "1",
  "risk_mark": true
 }
]""",
    'A09': """[
 {
  "kind": "entry_announced",
  "deal": "nvtk_l_1",
  "side": "long",
  "ticker": "NVTK",
  "display": "НОВАТЭК",
  "timeframe": "1D",
  "entry_kind": "market",
  "size": "1",
  "asset_class": "stock"
 }
]""",
    'A10': """[
 {
  "kind": "entry_announced",
  "deal": "uko_l_1",
  "side": "long",
  "ticker": "UKO",
  "display": "Нефть",
  "timeframe": "24H",
  "entry_kind": "deferred",
  "size": "1",
  "asset_class": "commodity"
 }
]""",
    'B01': """[
 {
  "kind": "entry_changed",
  "deal": "1000pepe_l_25"
 }
]""",
    'B02': """[
 {
  "kind": "entry_cancelled",
  "deal": "wlfi_l_1"
 }
]""",
    'B03': """[
 {
  "kind": "entry_cancelled",
  "deal": "dusk_l_4"
 }
]""",
    'B04': """[
 {
  "kind": "entry_announced",
  "deal": "dusk_l_4",
  "entry_kind": "deferred",
  "replaced": true
 }
]""",
    'B05': """[
 {
  "kind": "entry_cancelled",
  "deal": "chz_l_4"
 },
 {
  "kind": "entry_announced",
  "deal": "chz_l_4",
  "timeframe": "4H",
  "entry_kind": "market",
  "takes_count": 2,
  "replaced": true
 }
]""",
    'B06': """[
 {
  "kind": "entry_activated",
  "deal": "jto_l_3",
  "price": "0.4515",
  "manual": true
 }
]""",
    'B07': """[
 {
  "kind": "entry_changed",
  "deal": "vvv_l_1",
  "timeframe": "4H"
 }
]""",
    'B08': """[
 {
  "kind": "entry_cancelled",
  "deal": "icp_l_2"
 },
 {
  "kind": "entry_replaced_with_market",
  "deal": "icp_l_2"
 }
]""",
    'B09': """[
 {
  "kind": "entry_changed",
  "deal": "eth_l_19",
  "zones": "cyan",
  "size": "3",
  "size_basis": "added"
 }
]""",
    'B10': """[
 {
  "kind": "size_added",
  "deal": "btc_l_22",
  "zones": "yellow",
  "size": "3"
 }
]""",
    'B11': """[
 {
  "kind": "size_added",
  "deal": "bnb_l_19",
  "zones": "cyan",
  "size": "2"
 },
 {
  "kind": "no_signal",
  "deal": "bnb_l_19",
  "reason": "take_deferred"
 }
]""",
    'B12': """[
 {
  "kind": "entry_announced",
  "deal": "trx_l_9",
  "side": "long",
  "ticker": "TRX",
  "timeframe": "1D",
  "entry_kind": "deferred",
  "size": "1",
  "takes": [
   "0.30450"
  ],
  "stop": "0.23930"
 }
]""",
    'B13': """[
 {
  "kind": "entry_activated",
  "deal": "link_l_11"
 },
 {
  "kind": "entry_cancelled",
  "deal": "zec_l_10"
 },
 {
  "kind": "entry_cancelled",
  "deal": "trx_l_9"
 }
]""",
    'B14': """[
 {
  "kind": "bulk_cancel",
  "deal": null,
  "scope": "all_unfilled_pendings",
  "except_asset_classes": [
   "commodity"
  ]
 }
]""",
    'B15': """[
 {
  "kind": "bulk_cancel",
  "deal": null,
  "scope": "all_unfilled_pendings"
 }
]""",
    'E01': """[
 {
  "kind": "exit",
  "deal": "btc_l_22",
  "share": "2/3",
  "price": "97000"
 },
 {
  "kind": "take_levels_set",
  "deal": "btc_l_22",
  "on": "remainder",
  "price": "103890"
 },
 {
  "kind": "stop_moved",
  "deal": "btc_l_22",
  "action": "to_breakeven"
 }
]""",
    'E02': """[
 {
  "kind": "correction",
  "deal": "btc_l_22",
  "amends": 8702,
  "price": "86230"
 }
]""",
    'E03': """[
 {
  "kind": "exit",
  "deal": "btc_l_22",
  "share": "remainder"
 }
]""",
    'E04': """[
 {
  "kind": "exit",
  "deal": "rose_l_7",
  "share": "2/3",
  "price": "0.0197"
 },
 {
  "kind": "stop_moved",
  "deal": "rose_l_7",
  "action": "to_breakeven"
 }
]""",
    'E05': """[
 {
  "kind": "exit",
  "deal": "pippin_l_1",
  "share": "remainder"
 }
]""",
    'E06': """[
 {
  "kind": "take_level_cancelled",
  "deal": "cc_l_1",
  "take_index": 1
 },
 {
  "kind": "exit",
  "deal": "cc_l_1",
  "take_index": 1,
  "execution": "manual"
 },
 {
  "kind": "stop_moved",
  "deal": "cc_l_1",
  "action": "to_breakeven"
 }
]""",
    'E07': """[
 {
  "kind": "exit",
  "deal": "xaut_l_1",
  "share": "1/2",
  "price": "4540"
 },
 {
  "kind": "stop_moved",
  "deal": "xaut_l_1",
  "action": "to_breakeven"
 }
]""",
    'E08': """[
 {
  "kind": "exit",
  "deal": "xaut_l_1",
  "share": "remainder",
  "price": "4700"
 },
 {
  "kind": "close_confirmed",
  "deal": "xaut_l_1"
 }
]""",
    'E09': """[
 {
  "kind": "exit",
  "deal": "xag_l_1",
  "share": "2/3",
  "price": "73"
 },
 {
  "kind": "stop_moved",
  "deal": "xag_l_1",
  "action": "to_breakeven"
 }
]""",
    'E10': """[
 {
  "kind": "exit",
  "deal": "xag_l_1",
  "share": "half_of_remainder"
 }
]""",
    'E11': """[
 {
  "kind": "exit",
  "deal": "aave_l_17",
  "share": "1/3"
 },
 {
  "kind": "stop_moved",
  "deal": "aave_l_17",
  "action": "to_breakeven"
 }
]""",
    'E12': """[
 {
  "kind": "exit",
  "deal": "aave_l_17",
  "share": "half_of_remainder"
 },
 {
  "kind": "take_levels_set",
  "deal": "aave_l_17",
  "on": "remainder",
  "change": "raise"
 }
]""",
    'E13': """[
 {
  "kind": "exit",
  "deal": "ton_l_9",
  "share": "1/3"
 },
 {
  "kind": "auto_bu_withheld",
  "deal": "ton_l_9"
 }
]""",
    'E14': """[
 {
  "kind": "exit",
  "deal": "btc_l_22",
  "share": "80/100",
  "of": "accumulated",
  "execution": "market"
 },
 {
  "kind": "take_levels_set",
  "deal": "btc_l_22",
  "on": "remainder",
  "price": "77690"
 },
 {
  "kind": "stop_moved",
  "deal": "btc_l_22",
  "action": "to_breakeven",
  "price": "64330"
 }
]""",
    'E15': """[
 {
  "kind": "no_signal",
  "deal": "btc_l_22",
  "reason": "exit_acknowledged"
 }
]""",
    'E16': """[
 {
  "kind": "exit",
  "deal": "aero_l_1",
  "share": "1/2"
 },
 {
  "kind": "stop_moved",
  "deal": "aero_l_1",
  "action": "to_breakeven"
 }
]""",
    'E17': """[
 {
  "kind": "exit",
  "deal": "aero_l_1",
  "share": "half_of_remainder"
 },
 {
  "kind": "take_levels_set",
  "deal": "aero_l_1",
  "on": "remainder",
  "change": "raise"
 }
]""",
    'E18': """[
 {
  "kind": "exit",
  "deal": "ordi_l_4",
  "share": "1/2"
 },
 {
  "kind": "take_levels_set",
  "deal": "ordi_l_4",
  "on": "remainder",
  "takes_count": 2
 },
 {
  "kind": "stop_moved",
  "deal": "ordi_l_4",
  "action": "to_breakeven"
 }
]""",
    'E19': """[
 {
  "kind": "exit",
  "deal": "inj_l_5",
  "share": "1/3"
 },
 {
  "kind": "auto_bu_withheld",
  "deal": "inj_l_5"
 }
]""",
    'E20': """[
 {
  "kind": "stop_moved",
  "deal": "inj_l_5",
  "action": "to_breakeven"
 }
]""",
    'E21': """[
 {
  "kind": "exit",
  "deal": "inj_l_5",
  "share": "17/100"
 },
 {
  "kind": "no_signal",
  "deal": "inj_l_5",
  "reason": "stated_remainder"
 }
]""",
    'E36': """[
 {
  "kind": "exit",
  "deal": "dusk_l_7",
  "share": "1/3",
  "price": "0.145"
 },
 {
  "kind": "auto_bu_withheld",
  "deal": "dusk_l_7"
 }
]""",
    'E22': """[
 {
  "kind": "exit",
  "deal": "dusk_l_7",
  "share": "1/3"
 },
 {
  "kind": "stop_moved",
  "deal": "dusk_l_7",
  "action": "to_breakeven"
 }
]""",
    'E23': """[
 {
  "kind": "stop_hit",
  "deal": "dusk_l_7",
  "stop_kind": "breakeven",
  "subject": "position"
 }
]""",
    'E24': """[
 {
  "kind": "stop_hit",
  "deal": "ada_l_18",
  "stop_kind": "breakeven",
  "subject": "position"
 },
 {
  "kind": "no_signal",
  "deal": "ada_l_18",
  "reason": "takes_reaffirmed"
 }
]""",
    'E25': """[
 {
  "kind": "exit",
  "deal": "xrp_l_16",
  "share": "remainder",
  "subject": "trader",
  "outcome": "breakeven"
 }
]""",
    'E26': """[
 {
  "kind": "exit",
  "deal": "near_l_4",
  "share": "remainder",
  "outcome": "near_breakeven"
 }
]""",
    'E27': """[
 {
  "kind": "exit",
  "deal": "ordi_l_5",
  "share": "remainder",
  "outcome": "near_breakeven"
 }
]""",
    'E28': """[
 {
  "kind": "exit",
  "deal": "zec_l_12",
  "share": "remainder",
  "outcome": "small_loss"
 }
]""",
    'E29': """[
 {
  "kind": "entry_activated",
  "deal": "xcu_l_1",
  "reported_late": true,
  "filled_on": "2026-05-04"
 },
 {
  "kind": "exit",
  "deal": "xcu_l_1",
  "take_index": 1,
  "trigger": "take"
 },
 {
  "kind": "close_confirmed",
  "deal": "xcu_l_1"
 }
]""",
    'E30': """[
 {
  "kind": "exit",
  "deal": "xmr_l_2",
  "share": "75/100"
 },
 {
  "kind": "stop_moved",
  "deal": "xmr_l_2",
  "action": "to_breakeven"
 }
]""",
    'E31': """[
 {
  "kind": "stop_hit",
  "deal": "xmr_l_2",
  "stop_kind": "breakeven",
  "subject": "position"
 },
 {
  "kind": "entry_announced",
  "deal": "xmr_l_3",
  "side": "long",
  "ticker": "XMR",
  "timeframe": "1D",
  "entry_kind": "deferred",
  "size": "1"
 }
]""",
    'E32': """[
 {
  "kind": "exit",
  "deal": "bnb_l_19",
  "share": "1/3"
 },
 {
  "kind": "auto_bu_withheld",
  "deal": "bnb_l_19"
 },
 {
  "kind": "no_signal",
  "deal": "bnb_l_19",
  "reason": "size_restated"
 }
]""",
    'E33': """[
 {
  "kind": "exit",
  "deal": "xaut_l_2",
  "share": "1/3",
  "price": "4733"
 },
 {
  "kind": "auto_bu_withheld",
  "deal": "xaut_l_2"
 }
]""",
    'E34': """[
 {
  "kind": "exit",
  "deal": "link_l_11",
  "take_index": 2
 },
 {
  "kind": "close_confirmed",
  "deal": "link_l_11"
 }
]""",
    'E35': """[
 {
  "kind": "exit",
  "deal": "inj_l_8",
  "share": "remainder",
  "final": true
 },
 {
  "kind": "close_confirmed",
  "deal": "inj_l_8"
 }
]""",
    'T01': """[
 {
  "kind": "take_split",
  "deal": "hype_l_8",
  "parts": 2,
  "basis": "that_take"
 }
]""",
    'T02': """[
 {
  "kind": "take_split",
  "deal": "rose_l_8",
  "parts": 2,
  "basis": "that_take"
 }
]""",
    'T03': """[
 {
  "kind": "take_levels_set",
  "deal": "sol_l_24",
  "takes_count": 2,
  "equal": true,
  "basis": "position"
 }
]""",
    'K01': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "scope": "all_open_positions",
  "side": "long",
  "except_deals": [
   "bnb_l_19",
   "btc_l_22",
   "eth_l_19",
   "sol_l_23",
   "zen_l_1",
   "dash_l_5",
   "xmr_l_2"
  ]
 }
]""",
    'K02': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "deals": [
   "zen_l_1",
   "dash_l_5",
   "h_l_1",
   "at_l_1"
  ]
 }
]""",
    'K03': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "deals": [
   "vvv_l_2",
   "trx_l_8"
  ]
 }
]""",
    'K04': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "deals": [
   "hype_s_1",
   "xrp_s_1"
  ]
 }
]""",
    'K05': """[
 {
  "kind": "exit",
  "deal": "xrp_s_2",
  "share": "remainder"
 },
 {
  "kind": "exit",
  "deal": "bnb_s_6",
  "share": "remainder"
 },
 {
  "kind": "exit",
  "deal": "eth_s_5",
  "share": "remainder"
 }
]""",
    'K06': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "scope": "all_open_positions",
  "side": "short",
  "except_deals": [
   "btc_s_6"
  ]
 }
]""",
    'K07': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "deals": [
   "sei_l_12",
   "tia_l_3",
   "near_l_5"
  ]
 }
]""",
    'K08': """[
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "bulk_scope_unresolved"
 },
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "commentary"
 }
]""",
    'K09': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "deals": [
   "icp_l_4",
   "fil_l_4",
   "op_l_5",
   "atom_l_5",
   "dusk_l_8",
   "zec_l_14",
   "dash_l_9",
   "aero_l_4",
   "tia_l_5",
   "comp_l_4",
   "ondo_l_11",
   "sei_l_14"
  ]
 }
]""",
    'K10': """[
 {
  "kind": "unprocessed",
  "deal": null,
  "reason": "not_in_standard_dictionary"
 },
 {
  "kind": "unprocessed",
  "deal": null,
  "reason": "not_in_standard_dictionary"
 }
]""",
    'K11': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "deals": [
   "icp_l_4",
   "fil_l_4",
   "op_l_5",
   "atom_l_5",
   "dusk_l_8",
   "zec_l_14",
   "dash_l_9",
   "aero_l_4",
   "tia_l_5",
   "comp_l_4",
   "ondo_l_11",
   "sei_l_14"
  ]
 }
]""",
    'K12': """[
 {
  "kind": "bulk_exit",
  "deal": null,
  "scope": "all_open_positions",
  "side": "long",
  "except_tickers": [
   "BTC",
   "ETH",
   "BNB",
   "XMR",
   "SOL",
   "ADA",
   "TRX",
   "AVAX"
  ]
 }
]""",
    'E37': """[
 {
  "kind": "entry_activated",
  "deal": "xag_l_3"
 },
 {
  "kind": "exit",
  "deal": "xag_l_3",
  "share": "1/3"
 },
 {
  "kind": "auto_bu_withheld",
  "deal": "xag_l_3"
 }
]""",
    'X01': """[
 {
  "kind": "exit",
  "deal": "neo_l_3",
  "share": "1/2"
 },
 {
  "kind": "stop_moved",
  "deal": "neo_l_3",
  "action": "to_breakeven"
 },
 {
  "kind": "correction",
  "deal": "vet_l_5",
  "retargets": 8915,
  "from_deal": "neo_l_3"
 },
 {
  "kind": "no_signal",
  "deal": "neo_l_3",
  "reason": "status_statement"
 }
]""",
    'X02': """[
 {
  "kind": "entry_activated",
  "deal": "dusk_l_4"
 },
 {
  "kind": "exit",
  "deal": "dusk_l_4",
  "take_index": 1,
  "trigger": "take"
 },
 {
  "kind": "close_confirmed",
  "deal": "dusk_l_4"
 }
]""",
    'X03': """[
 {
  "kind": "entry_activated",
  "deal": "zec_l_11"
 },
 {
  "kind": "exit",
  "deal": "zec_l_11",
  "take_index": 1,
  "trigger": "take"
 },
 {
  "kind": "close_confirmed",
  "deal": "zec_l_11"
 }
]""",
    'X04': """[
 {
  "kind": "unprocessed",
  "deal": "xag_l_2",
  "reason": "not_in_standard_dictionary"
 }
]""",
    'X05': """[
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "voice_message"
 }
]""",
    'X06': """[
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "voice_message"
 }
]""",
    'X07': """[
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "pinned_rules"
 }
]""",
    'X08': """[
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "commentary"
 }
]""",
    'X09': """[
 {
  "kind": "unprocessed",
  "deal": null,
  "reason": "target_not_in_window"
 }
]""",
    'X10': """[
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "commentary"
 }
]""",
    'X11': """[
 {
  "kind": "no_signal",
  "deal": null,
  "reason": "commentary"
 }
]""",
    'X12': """[
 {
  "kind": "no_signal",
  "deal": "btc_l_22",
  "reason": "status_statement"
 }
]""",
    'X13': """[
 {
  "kind": "no_signal",
  "deal": "sol_l_24",
  "reason": "status_statement"
 },
 {
  "kind": "no_signal",
  "deal": "ada_l_18",
  "reason": "status_statement"
 },
 {
  "kind": "no_signal",
  "deal": "eth_l_20",
  "reason": "status_statement"
 }
]""",
    'X14': """[
 {
  "kind": "no_signal",
  "deal": "sol_l_24",
  "reason": "status_statement"
 }
]""",
    'X15': """[
 {
  "kind": "no_signal",
  "deal": "xmr_l_3",
  "reason": "commentary"
 }
]""",
    'X16': """[
 {
  "kind": "duplicate_announcement",
  "deal": "ton_l_9"
 }
]""",
    'X17': """[
 {
  "kind": "exit",
  "deal": "eth_l_19",
  "share": "remainder",
  "price": "2375",
  "outcome": "near_breakeven"
 },
 {
  "kind": "no_signal",
  "deal": "eth_l_19",
  "reason": "hypothetical"
 }
]""",
    'X18': """[
 {
  "kind": "no_signal",
  "deal": "scrt_l_3",
  "reason": "commentary"
 }
]""",
    'X19': """[
 {
  "kind": "exit",
  "deal": "sber_l_10",
  "share": "1/3"
 },
 {
  "kind": "auto_bu_withheld",
  "deal": "sber_l_10"
 }
]""",
}
