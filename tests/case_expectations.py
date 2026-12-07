"""The representative cases' expected results, copied verbatim from the reference expectations.

Each value is the JSON of one case's ``results`` as the reference records them, kept as text so the copy
stays byte-faithful; the case tests load it and compare the engine's ``to_dict()`` output field by field
(unspecified fields are not compared, no field is exempt). The reference directory itself is never read
from the tests. The facts beside them live in :mod:`tests.case_facts`. Both copies are rewritten from
``reference/telegram-signals/expectations/cases.json`` by ``scripts/regenerate_case_fixtures.py``.

The cases are copied as the reference states them, so a case the export-built ledger disagrees with
fails on it rather than on a reading of our own.
"""

EXPECTED: dict[str, str] = {
    "A01": """[
  {
    "kind": "entry",
    "deal": "1000pepe_l_25",
    "side": "long",
    "ticker": "1000PEPE",
    "timeframe": "1D",
    "execution": "limit",
    "levels": [
      {
        "price": "0.006244",
        "source": "chart"
      }
    ],
    "size": "1",
    "takes": [
      {
        "price": "0.008815",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "0.003720",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "A02": """[
  {
    "kind": "entry",
    "deal": "zen_l_1",
    "side": "long",
    "ticker": "ZEN",
    "timeframe": "1D",
    "execution": "market",
    "levels": [
      {
        "price": "12.160",
        "source": "chart"
      }
    ],
    "size": "1",
    "takes": [
      {
        "price": "16.380",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "7.930",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "A03": """[
  {
    "kind": "entry",
    "deal": "h_l_1",
    "side": "long",
    "ticker": "H",
    "timeframe": "4H",
    "execution": "market",
    "levels": [
      {
        "price": "0.20220",
        "source": "chart"
      }
    ],
    "size": "1",
    "risk_mark": false,
    "takes": [
      {
        "price": "0.27730",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "0.12699",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "A04": """[
  {
    "kind": "entry",
    "deal": "btc_l_23",
    "side": "long",
    "ticker": "BTC",
    "timeframe": "1D",
    "execution": "limit",
    "levels": [
      {
        "price": "84090.0",
        "source": "chart",
        "share_of_size": "3/2"
      },
      {
        "price": "71560.0",
        "source": "chart",
        "share_of_size": "3/2"
      }
    ],
    "size": "3",
    "takes": [],
    "stop": {
      "kind": "candle_close",
      "price": null,
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART",
      "U-CHART-UNREAD"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-MULTI-LEVEL",
        "W-SIZE-SOURCE-RELATIVE",
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "3"
    }
  }
]""",
    "A05": """[
  {
    "kind": "entry",
    "deal": "sol_l_24",
    "side": "long",
    "ticker": "SOL",
    "timeframe": "1D",
    "execution": "limit",
    "levels": [
      {
        "price": "106.80",
        "source": "chart"
      }
    ],
    "size": "2",
    "takes": [],
    "stop": {
      "kind": "candle_close",
      "price": "72.80",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-SIZE-SOURCE-RELATIVE",
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "2"
    }
  }
]""",
    "A06": """[
  {
    "kind": "entry",
    "deal": "btc_s_6",
    "side": "short",
    "ticker": "BTC",
    "timeframe": "1D",
    "execution": "market",
    "levels": [
      {
        "price": null,
        "source": "chart"
      }
    ],
    "size": "3",
    "takes": [
      {
        "price": null,
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": null,
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART",
      "U-CHART-UNREAD"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-SIZE-SOURCE-RELATIVE",
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "3"
    }
  },
  {
    "kind": "entry",
    "deal": "eth_s_5",
    "side": "short",
    "ticker": "ETH",
    "timeframe": "1D",
    "execution": "market",
    "levels": [
      {
        "price": null,
        "source": "chart"
      }
    ],
    "size": "3",
    "takes": [
      {
        "price": null,
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": null,
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART",
      "U-CHART-UNREAD"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-SIZE-SOURCE-RELATIVE",
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "3"
    }
  },
  {
    "kind": "entry",
    "deal": "xrp_s_2",
    "side": "short",
    "ticker": "XRP",
    "timeframe": "1D",
    "execution": "market",
    "levels": [
      {
        "price": null,
        "source": "chart"
      }
    ],
    "size": "1",
    "takes": [
      {
        "price": null,
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": null,
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART",
      "U-CHART-UNREAD"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "A07": """[
  {
    "kind": "entry",
    "deal": "bnb_s_6",
    "side": "short",
    "ticker": "BNB",
    "timeframe": "1D",
    "execution": "market",
    "levels": [
      {
        "price": "588.0",
        "source": "chart"
      }
    ],
    "size": "1.5",
    "takes": [
      {
        "price": "457.0",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "721.0",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-SIZE-SOURCE-RELATIVE",
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1.5"
    }
  }
]""",
    "A08": """[
  {
    "kind": "entry",
    "deal": "op_l_7",
    "side": "long",
    "ticker": "OP",
    "timeframe": "1D",
    "execution": "market",
    "levels": [
      {
        "price": "0.13540",
        "source": "chart"
      }
    ],
    "size": "1",
    "risk_mark": true,
    "takes": [
      {
        "price": "0.17690",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "0.09370",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "A09": """[
  {
    "kind": "entry",
    "deal": "nvtk_l_1",
    "side": "long",
    "ticker": "NVTK",
    "timeframe": "1D",
    "execution": "market",
    "levels": [
      {
        "price": "1133.5",
        "source": "chart"
      }
    ],
    "size": "1",
    "asset_class": "stock",
    "takes": [
      {
        "price": "1301.9",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "965.0",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "A10": """[
  {
    "kind": "entry",
    "deal": "uko_l_1",
    "side": "long",
    "ticker": "UKO",
    "timeframe": "24H",
    "execution": "limit",
    "levels": [
      {
        "price": "81.840",
        "source": "chart"
      }
    ],
    "size": "1",
    "asset_class": "commodity",
    "takes": [
      {
        "price": "96.079",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "67.649",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B01": """[
  {
    "kind": "entry_resend",
    "deal": "1000pepe_l_25",
    "side": "long",
    "levels": [
      {
        "price": "0.005999",
        "source": "chart"
      }
    ],
    "size": "1",
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B02": """[
  {
    "kind": "entry_cancel",
    "deal": "wlfi_l_1",
    "side": "long",
    "cancelled_levels": [
      null
    ],
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  }
]""",
    "B03": """[
  {
    "kind": "entry_cancel",
    "deal": "dusk_l_4",
    "side": "long",
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  }
]""",
    "B04": """[
  {
    "kind": "entry",
    "deal": "dusk_l_4",
    "side": "long",
    "execution": "limit",
    "levels": [
      {
        "price": "0.14489",
        "source": "chart"
      }
    ],
    "size": "1",
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B05": """[
  {
    "kind": "entry_cancel",
    "deal": "chz_l_4",
    "side": "long",
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    }
  },
  {
    "kind": "entry",
    "deal": "chz_l_4",
    "side": "long",
    "ticker": "CHZ",
    "timeframe": "4H",
    "execution": "market",
    "levels": [
      {
        "price": "0.05640",
        "source": "chart"
      }
    ],
    "size": "1",
    "takes": [
      {
        "price": "0.06790",
        "share_of_original": "1/2",
        "source": "chart"
      },
      {
        "price": "0.07280",
        "share_of_original": "1/2",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "0.03980",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B06": """[
  {
    "kind": "entry",
    "deal": "jto_l_3",
    "side": "long",
    "ticker": "JTO",
    "timeframe": "4H",
    "execution": "manual",
    "activation": "manual",
    "levels": [
      {
        "price": "0.4515",
        "source": "text"
      }
    ],
    "size": "1",
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B07": """[
  {
    "kind": "entry_resend",
    "deal": "vvv_l_1",
    "side": "long",
    "ticker": "VVV",
    "timeframe": "4H",
    "levels": [
      {
        "price": "2.841",
        "source": "chart"
      }
    ],
    "size": "1",
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B08": """[
  {
    "kind": "entry_cancel",
    "deal": "icp_l_2",
    "side": "long",
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    }
  },
  {
    "kind": "entry",
    "deal": "icp_l_2",
    "side": "long",
    "ticker": "ICP",
    "timeframe": "4H",
    "execution": "market",
    "levels": [
      {
        "price": "2.592",
        "source": "chart"
      }
    ],
    "size": "1",
    "takes": [
      {
        "price": "2.977",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "2.202",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B09": """[
  {
    "kind": "entry_resend",
    "deal": "eth_l_19",
    "side": "long",
    "ticker": "ETH",
    "zones": "cyan",
    "levels": [
      {
        "price": "2385.00",
        "source": "chart",
        "share_of_size": "3/2"
      },
      {
        "price": "1771.00",
        "source": "chart",
        "share_of_size": "3/2"
      }
    ],
    "size": "3",
    "size_basis": "added",
    "flags": [
      "U-NEVER-ANNOUNCED",
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANCEL",
        "W-SIZE-SOURCE-RELATIVE",
        "W-MULTI-LEVEL"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "4"
    }
  }
]""",
    "B10": """[
  {
    "kind": "add_on",
    "deal": "btc_l_23",
    "side": "long",
    "ticker": "BTC",
    "zones": "yellow",
    "levels": [
      {
        "price": "64330.0",
        "source": "chart",
        "share_of_size": "3/2"
      },
      {
        "price": "50890.0",
        "source": "chart",
        "share_of_size": "3/2"
      }
    ],
    "size": "3",
    "flags": [
      "U-TAG-REUSE",
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-MULTI-LEVEL",
        "W-SIZE-SOURCE-RELATIVE"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "6"
    }
  }
]""",
    "B11": """[
  {
    "kind": "add_on",
    "deal": "bnb_l_19",
    "side": "long",
    "ticker": "BNB",
    "zones": "cyan",
    "levels": [
      {
        "price": "706.70",
        "source": "chart",
        "share_of_size": "1"
      },
      {
        "price": "510.80",
        "source": "chart",
        "share_of_size": "1"
      }
    ],
    "size": "2",
    "takes": [],
    "flags": [
      "U-NEVER-ANNOUNCED",
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-MULTI-LEVEL",
        "W-SIZE-SOURCE-RELATIVE"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "3"
    }
  }
]""",
    "B12": """[
  {
    "kind": "entry",
    "deal": "trx_l_9",
    "side": "long",
    "ticker": "TRX",
    "timeframe": "1D",
    "execution": "limit",
    "levels": [
      {
        "price": "0.27221",
        "source": "chart"
      }
    ],
    "size": "1",
    "takes": [
      {
        "price": "0.30450",
        "share_of_original": "1",
        "source": "chart"
      }
    ],
    "stop": {
      "kind": "candle_close",
      "price": "0.23930",
      "source": "chart"
    },
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "B13": """[
  {
    "kind": "entry",
    "deal": "link_l_11",
    "side": "long",
    "ticker": "LINK",
    "execution": "limit",
    "activation": "reported",
    "levels": [
      {
        "price": "8.526",
        "source": "chart"
      }
    ],
    "size": "2",
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-SIZE-SOURCE-RELATIVE"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "2"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "zec_l_10",
    "side": "long",
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "trx_l_9",
    "side": "long",
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  }
]""",
    "B14": """[
  {
    "kind": "entry_cancel",
    "deal": "1000pepe_l_25",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "xmr_l_3",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "sol_l_24",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "ada_l_18",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "eth_l_20",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "enj_l_3",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "dusk_l_6",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "ont_l_3",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "theta_l_5",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "comp_l_3",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "arb_l_8",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "ar_l_6",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "trb_l_4",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  }
]""",
    "B15": """[
  {
    "kind": "entry_cancel",
    "deal": "xag_l_2",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "xcu_l_1",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "xaut_l_2",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "uko_l_1",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "sushi_l_4",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "zec_l_13",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "dash_l_8",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "rsr_l_8",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  },
  {
    "kind": "entry_cancel",
    "deal": "ordi_l_5",
    "side": "long",
    "bulk": true,
    "cancelled_levels": [
      null
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CANCEL"
      ]
    },
    "after": {
      "status": "withdrawn"
    }
  }
]""",
    "E01": """[
  {
    "kind": "exit",
    "deal": "btc_l_22",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "0.6667",
    "price": "97000",
    "execution": "limit",
    "trigger": "take",
    "finality": "partial",
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.3333"
    }
  },
  {
    "kind": "take_change",
    "deal": "btc_l_22",
    "side": "long",
    "change": "set",
    "takes": [
      {
        "price": "103890",
        "share_of_original": "1/3",
        "source": "text",
        "on": "remainder"
      }
    ],
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    },
    "after": {
      "remaining": "0.3333"
    }
  },
  {
    "kind": "stop_change",
    "deal": "btc_l_22",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.3333"
    }
  }
]""",
    "E02": """[
  {
    "kind": "correction",
    "deal": "btc_l_22",
    "side": "long",
    "amends": 8702,
    "stop": {
      "action": "to_breakeven",
      "price": "86230",
      "source": "text"
    },
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CORRECTION"
      ]
    },
    "after": {
      "remaining": "0.3333"
    }
  }
]""",
    "E03": """[
  {
    "kind": "exit",
    "deal": "btc_l_22",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "1",
    "price": "87900",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-NEVER-ANNOUNCED",
      "U-PRICE-APPROXIMATE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E04": """[
  {
    "kind": "exit",
    "deal": "rose_l_7",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "0.6667",
    "price": "0.0197",
    "execution": "limit",
    "trigger": "take",
    "finality": "partial",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.3333"
    }
  },
  {
    "kind": "stop_change",
    "deal": "rose_l_7",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E05": """[
  {
    "kind": "exit",
    "deal": "pippin_l_1",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E06": """[
  {
    "kind": "take_change",
    "deal": "cc_l_1",
    "side": "long",
    "change": "cancel",
    "takes": [
      {
        "index": 1,
        "price": "0.19780"
      }
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  },
  {
    "kind": "exit",
    "deal": "cc_l_1",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/2",
      "take_index": 1
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "manual",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.5"
    }
  },
  {
    "kind": "stop_change",
    "deal": "cc_l_1",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E07": """[
  {
    "kind": "exit",
    "deal": "xaut_l_1",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "0.5",
    "price": "4540",
    "execution": "limit",
    "trigger": "take",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.5"
    }
  },
  {
    "kind": "stop_change",
    "deal": "xaut_l_1",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E08": """[
  {
    "kind": "exit",
    "deal": "xaut_l_1",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "1",
    "price": "4700",
    "execution": "limit",
    "trigger": "take",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E09": """[
  {
    "kind": "exit",
    "deal": "xag_l_1",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "0.6667",
    "price": "73",
    "execution": "limit",
    "trigger": "take",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.3333"
    }
  },
  {
    "kind": "stop_change",
    "deal": "xag_l_1",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E10": """[
  {
    "kind": "exit",
    "deal": "xag_l_1",
    "side": "long",
    "share": {
      "basis": "half_of_remainder",
      "fraction": "1/6"
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.1667"
    }
  }
]""",
    "E11": """[
  {
    "kind": "exit",
    "deal": "aave_l_17",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "aave_l_17",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E12": """[
  {
    "kind": "exit",
    "deal": "aave_l_17",
    "side": "long",
    "share": {
      "basis": "half_of_remainder",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.3333"
    }
  },
  {
    "kind": "take_change",
    "deal": "aave_l_17",
    "side": "long",
    "change": "raise",
    "takes": [
      {
        "price": null,
        "share_of_original": "1/3",
        "source": "chart",
        "on": "remainder"
      }
    ],
    "flags": [
      "U-LEVEL-ON-CHART",
      "U-CHART-AMBIGUOUS"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  }
]""",
    "E13": """[
  {
    "kind": "exit",
    "deal": "ton_l_9",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "ton_l_9",
    "side": "long",
    "stop": {
      "action": "withhold_auto_bu",
      "price": null
    },
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-AUTO-BU-SUPPRESS"
      ]
    }
  }
]""",
    "E14": """[
  {
    "kind": "position_reported",
    "deal": "btc_l_23",
    "side": "long",
    "ticker": "BTC",
    "flags": [
      "U-TAG-REUSE",
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-LEDGER-ONLY"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "6"
    }
  },
  {
    "kind": "exit",
    "deal": "btc_l_23",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "4/5"
    },
    "exit_percent_of_remaining": "0.8",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [
      "U-TAG-REUSE",
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.2"
    }
  },
  {
    "kind": "take_change",
    "deal": "btc_l_23",
    "side": "long",
    "change": "set",
    "takes": [
      {
        "price": "77690",
        "share_of_original": "1/5",
        "source": "text",
        "on": "remainder"
      }
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  },
  {
    "kind": "stop_change",
    "deal": "btc_l_23",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": "64330",
      "source": "text"
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E15": """[
  {
    "kind": "no_signal",
    "deal": "btc_l_23",
    "reason": "exit_acknowledged",
    "flags": [
      "U-TAG-REUSE"
    ],
    "after": {
      "status": "open",
      "remaining": "0.2",
      "accumulated_size": "6"
    }
  }
]""",
    "E16": """[
  {
    "kind": "exit",
    "deal": "aero_l_1",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.5"
    }
  },
  {
    "kind": "stop_change",
    "deal": "aero_l_1",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E17": """[
  {
    "kind": "exit",
    "deal": "aero_l_1",
    "side": "long",
    "share": {
      "basis": "half_of_remainder",
      "fraction": "1/4"
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.25"
    }
  },
  {
    "kind": "take_change",
    "deal": "aero_l_1",
    "side": "long",
    "change": "raise",
    "takes": [
      {
        "price": null,
        "share_of_original": "1/4",
        "source": "chart",
        "on": "remainder"
      }
    ],
    "flags": [
      "U-LEVEL-ON-CHART",
      "U-CHART-AMBIGUOUS"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  }
]""",
    "E18": """[
  {
    "kind": "exit",
    "deal": "ordi_l_4",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.5"
    }
  },
  {
    "kind": "take_change",
    "deal": "ordi_l_4",
    "side": "long",
    "change": "set",
    "takes": [
      {
        "price": null,
        "share_of_original": "1/4",
        "source": "chart",
        "on": "remainder"
      },
      {
        "price": null,
        "share_of_original": "1/4",
        "source": "chart",
        "on": "remainder"
      }
    ],
    "flags": [
      "U-LEVEL-ON-CHART",
      "U-CHART-AMBIGUOUS"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  },
  {
    "kind": "stop_change",
    "deal": "ordi_l_4",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E19": """[
  {
    "kind": "exit",
    "deal": "inj_l_5",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "price": "3.89",
    "execution": "limit",
    "trigger": "take",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "inj_l_5",
    "side": "long",
    "stop": {
      "action": "withhold_auto_bu",
      "price": null
    },
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-AUTO-BU-SUPPRESS"
      ]
    }
  }
]""",
    "E20": """[
  {
    "kind": "stop_change",
    "deal": "inj_l_5",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E21": """[
  {
    "kind": "exit",
    "deal": "inj_l_5",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "17/100"
    },
    "exit_percent_of_remaining": "0.255",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.4967"
    }
  }
]""",
    "E36": """[
  {
    "kind": "exit",
    "deal": "dusk_l_7",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "price": "0.145",
    "execution": "limit",
    "trigger": "take",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "dusk_l_7",
    "side": "long",
    "stop": {
      "action": "withhold_auto_bu",
      "price": null
    },
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-AUTO-BU-SUPPRESS"
      ]
    }
  }
]""",
    "E22": """[
  {
    "kind": "exit",
    "deal": "dusk_l_7",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.3333"
    }
  },
  {
    "kind": "stop_change",
    "deal": "dusk_l_7",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E23": """[
  {
    "kind": "exit",
    "deal": "dusk_l_7",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "stop",
    "trigger": "stop",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E24": """[
  {
    "kind": "exit",
    "deal": "ada_l_18",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "stop",
    "trigger": "stop",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E25": """[
  {
    "kind": "exit",
    "deal": "xrp_l_16",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E26": """[
  {
    "kind": "exit",
    "deal": "near_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E27": """[
  {
    "kind": "exit",
    "deal": "ordi_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E28": """[
  {
    "kind": "exit",
    "deal": "zec_l_12",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E29": """[
  {
    "kind": "exit",
    "deal": "xcu_l_1",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1",
      "take_index": 1
    },
    "exit_percent_of_remaining": "1",
    "execution": "limit",
    "trigger": "take",
    "finality": "final",
    "flags": [
      "U-LATE-REPORT",
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E30": """[
  {
    "kind": "exit",
    "deal": "xmr_l_2",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "3/4"
    },
    "exit_percent_of_remaining": "0.75",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.25"
    }
  },
  {
    "kind": "stop_change",
    "deal": "xmr_l_2",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  }
]""",
    "E31": """[
  {
    "kind": "exit",
    "deal": "xmr_l_2",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/4"
    },
    "exit_percent_of_remaining": "1",
    "execution": "stop",
    "trigger": "stop",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "entry",
    "deal": "xmr_l_3",
    "side": "long",
    "ticker": "XMR",
    "timeframe": "1D",
    "execution": "limit",
    "levels": [
      {
        "price": "511.40",
        "source": "chart"
      }
    ],
    "size": "1",
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-CANDLE-CLOSE-STOP"
      ]
    },
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "1"
    }
  }
]""",
    "E32": """[
  {
    "kind": "exit",
    "deal": "bnb_l_19",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "bnb_l_19",
    "side": "long",
    "stop": {
      "action": "withhold_auto_bu",
      "price": null
    },
    "flags": [
      "U-NEVER-ANNOUNCED",
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-AUTO-BU-SUPPRESS"
      ]
    }
  }
]""",
    "E33": """[
  {
    "kind": "exit",
    "deal": "xaut_l_2",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "price": "4733",
    "execution": "limit",
    "trigger": "take",
    "finality": "partial",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "xaut_l_2",
    "side": "long",
    "stop": {
      "action": "withhold_auto_bu",
      "price": null
    },
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-AUTO-BU-SUPPRESS"
      ]
    }
  }
]""",
    "E34": """[
  {
    "kind": "exit",
    "deal": "link_l_11",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/2",
      "take_index": 2
    },
    "exit_percent_of_remaining": "1",
    "execution": "limit",
    "trigger": "take",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E35": """[
  {
    "kind": "exit",
    "deal": "inj_l_8",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "T01": """[
  {
    "kind": "take_change",
    "deal": "hype_l_8",
    "side": "long",
    "ticker": "HYPE",
    "timeframe": "4H",
    "change": "split",
    "takes": [
      {
        "price": "36.685",
        "share_of_original": "1/2",
        "source": "chart"
      },
      {
        "price": "39.590",
        "share_of_original": "1/2",
        "source": "chart"
      }
    ],
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  }
]""",
    "T02": """[
  {
    "kind": "take_change",
    "deal": "rose_l_8",
    "side": "long",
    "ticker": "ROSE",
    "timeframe": "1D",
    "change": "split",
    "takes": [
      {
        "price": "0.02287",
        "share_of_original": "1/2",
        "source": "chart"
      },
      {
        "price": "0.02449",
        "share_of_original": "1/2",
        "source": "chart"
      }
    ],
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  }
]""",
    "T03": """[
  {
    "kind": "take_change",
    "deal": "sol_l_24",
    "side": "long",
    "ticker": "SOL",
    "timeframe": "1D",
    "change": "set",
    "takes": [
      {
        "price": "121.49",
        "share_of_original": "1/2",
        "source": "chart"
      },
      {
        "price": "140.30",
        "share_of_original": "1/2",
        "source": "chart"
      }
    ],
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "partial",
      "notes": [
        "W-TAKE-CHANGE"
      ]
    }
  }
]""",
    "K01": """[
  {
    "kind": "exit",
    "deal": null,
    "side": "long",
    "bulk": true,
    "targets": [],
    "flags": [
      "U-BULK-NO-TARGETS"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-LEDGER-ONLY"
      ]
    }
  }
]""",
    "K02": """[
  {
    "kind": "exit",
    "deal": "zen_l_1",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "dash_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "h_l_1",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "at_l_1",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "K03": """[
  {
    "kind": "exit",
    "deal": "vvv_l_2",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "trx_l_8",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "K04": """[
  {
    "kind": "exit",
    "deal": "hype_s_1",
    "side": "short",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "xrp_s_1",
    "side": "short",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "K05": """[
  {
    "kind": "exit",
    "deal": "xrp_s_2",
    "side": "short",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "bnb_s_6",
    "side": "short",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "eth_s_5",
    "side": "short",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "K06": """[
  {
    "kind": "exit",
    "deal": null,
    "side": "short",
    "bulk": true,
    "targets": [],
    "flags": [
      "U-BULK-NO-TARGETS",
      "U-BULK-SCOPE-IMPLIED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-LEDGER-ONLY"
      ]
    }
  }
]""",
    "K07": """[
  {
    "kind": "exit",
    "deal": "sei_l_12",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "tia_l_3",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "near_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "K08": """[
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "bulk_scope_unresolved",
    "flags": [
      "U-BULK-SCOPE-IMPLIED"
    ]
  },
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "commentary"
  }
]""",
    "K09": """[
  {
    "kind": "exit",
    "deal": "icp_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "fil_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "op_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "atom_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "dusk_l_8",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "zec_l_14",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "dash_l_9",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "aero_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "tia_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "comp_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "ondo_l_11",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "sei_l_14",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "K10": """[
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
    "K11": """[
  {
    "kind": "exit",
    "deal": "icp_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "fil_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "op_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "atom_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "dusk_l_8",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "zec_l_14",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "dash_l_9",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "aero_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "tia_l_5",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "comp_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "ondo_l_11",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "sei_l_14",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": null,
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-LEDGER-REDUNDANT-CLOSE"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "K12": """[
  {
    "kind": "exit",
    "deal": "hype_l_8",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "xaut_l_2",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "sber_l_10",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "ondo_l_10",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "149/300"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "xag_l_3",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "bch_l_11",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/4"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "xrp_l_17",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "ldo_l_6",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "1inch_l_4",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "twt_l_8",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "vet_l_6",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "op_l_6",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "rsr_l_10",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "2/3"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "cfx_l_3",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "inj_l_9",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "ar_l_10",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "arb_l_10",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "exit",
    "deal": "hbar_l_12",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "E37": """[
  {
    "kind": "entry",
    "deal": "xag_l_3",
    "side": "long",
    "ticker": "XAG",
    "timeframe": "4H",
    "execution": "limit",
    "activation": "reported",
    "levels": [
      {
        "price": "83.37",
        "source": "chart"
      }
    ],
    "size": "1",
    "asset_class": "commodity",
    "flags": [
      "U-LEVEL-ON-CHART"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "open",
      "remaining": "1",
      "accumulated_size": "1"
    }
  },
  {
    "kind": "exit",
    "deal": "xag_l_3",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "xag_l_3",
    "side": "long",
    "stop": {
      "action": "withhold_auto_bu",
      "price": null
    },
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-AUTO-BU-SUPPRESS"
      ]
    }
  }
]""",
    "X01": """[
  {
    "kind": "exit",
    "deal": "neo_l_3",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/2"
    },
    "exit_percent_of_remaining": "0.5",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.5"
    }
  },
  {
    "kind": "stop_change",
    "deal": "neo_l_3",
    "side": "long",
    "stop": {
      "action": "to_breakeven",
      "price": null
    },
    "wire": {
      "support": "supported",
      "notes": []
    }
  },
  {
    "kind": "correction",
    "deal": "vet_l_5",
    "side": "long",
    "retargets": 8915,
    "from_deal": "neo_l_3",
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-CORRECTION"
      ]
    }
  },
  {
    "kind": "no_signal",
    "deal": "neo_l_3",
    "reason": "status_statement"
  }
]""",
    "X02": """[
  {
    "kind": "exit",
    "deal": "dusk_l_4",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "limit",
    "trigger": "take",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "X03": """[
  {
    "kind": "exit",
    "deal": "zec_l_11",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "execution": "limit",
    "trigger": "take",
    "finality": "final",
    "flags": [
      "U-ACTIVATION-INFERRED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  }
]""",
    "X04": """[
  {
    "kind": "unprocessed",
    "deal": "xag_l_2",
    "reason": "not_in_standard_dictionary"
  }
]""",
    "X05": """[
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "voice_message"
  }
]""",
    "X06": """[
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "voice_message"
  }
]""",
    "X07": """[
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "pinned_rules"
  }
]""",
    "X08": """[
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "commentary"
  }
]""",
    "X09": """[
  {
    "kind": "unprocessed",
    "deal": null,
    "reason": "target_not_in_window"
  }
]""",
    "X10": """[
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "commentary"
  }
]""",
    "X11": """[
  {
    "kind": "no_signal",
    "deal": null,
    "reason": "commentary"
  }
]""",
    "X12": """[
  {
    "kind": "no_signal",
    "deal": "btc_l_23",
    "reason": "status_statement",
    "flags": [
      "U-TAG-REUSE"
    ],
    "after": {
      "status": "announced",
      "remaining": "1",
      "accumulated_size": "6"
    }
  }
]""",
    "X13": """[
  {
    "kind": "position_reported",
    "deal": "sol_l_24",
    "side": "long",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-LEDGER-ONLY"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1"
    }
  },
  {
    "kind": "position_reported",
    "deal": "ada_l_18",
    "side": "long",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-LEDGER-ONLY"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1"
    }
  },
  {
    "kind": "position_reported",
    "deal": "eth_l_20",
    "side": "long",
    "flags": [
      "U-ACTIVATION-INFERRED",
      "U-WITHDRAWN-REFILLED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-LEDGER-ONLY"
      ]
    },
    "after": {
      "status": "open",
      "remaining": "1"
    }
  }
]""",
    "X14": """[
  {
    "kind": "no_signal",
    "deal": "sol_l_24",
    "reason": "status_statement"
  }
]""",
    "X15": """[
  {
    "kind": "no_signal",
    "deal": "xmr_l_3",
    "reason": "commentary"
  }
]""",
    "X16": """[
  {
    "kind": "no_signal",
    "deal": "ton_l_9",
    "reason": "duplicate_announcement"
  }
]""",
    "X17": """[
  {
    "kind": "exit",
    "deal": "eth_l_19",
    "side": "long",
    "share": {
      "basis": "remainder",
      "fraction": "1"
    },
    "exit_percent_of_remaining": "1",
    "price": "2375",
    "execution": "market",
    "trigger": "manual",
    "finality": "final",
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "status": "closed",
      "remaining": "0"
    }
  },
  {
    "kind": "no_signal",
    "deal": "eth_l_19",
    "reason": "hypothetical"
  }
]""",
    "X18": """[
  {
    "kind": "no_signal",
    "deal": "scrt_l_3",
    "reason": "commentary"
  }
]""",
    "X19": """[
  {
    "kind": "exit",
    "deal": "sber_l_10",
    "side": "long",
    "share": {
      "basis": "original",
      "fraction": "1/3"
    },
    "exit_percent_of_remaining": "0.3333",
    "execution": "market",
    "trigger": "manual",
    "finality": "partial",
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "supported",
      "notes": []
    },
    "after": {
      "remaining": "0.6667"
    }
  },
  {
    "kind": "stop_change",
    "deal": "sber_l_10",
    "side": "long",
    "stop": {
      "action": "withhold_auto_bu",
      "price": null
    },
    "flags": [
      "U-NEVER-ANNOUNCED"
    ],
    "wire": {
      "support": "uncarryable",
      "notes": [
        "W-AUTO-BU-SUPPRESS"
      ]
    }
  }
]""",
}
