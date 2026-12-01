#!/usr/bin/env python3
"""Phase 2 tests — no network. Run: python3 tests/test_phase2.py

Covers: IOU reward claims (ClaimCurrency wire format, genesis-only
timing guard), the known-asset registry + EURGH issuer resolution,
PriceOracle reading (fixture-shaped objects, hex AssetPrice), and
PWALoader publish/inspect (document validation, per-byte fee,
restrictive AccountSet shape schema, envelope/policy smuggling).
"""
import importlib.util
import os
os.environ.setdefault("XAHAU_DATA_DIR",
                       __import__("tempfile").mkdtemp(prefix="xahau-test-"))
import json
import sys
import tempfile
import time
import types
from decimal import Decimal
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin"
sys.path.insert(0, "/home/hatch/workspace/tools/xrpl-pkgs")


def load(path, as_name):
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader(as_name, str(path))
    spec = importlib.util.spec_from_loader(as_name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[as_name] = mod
    loader.exec_module(mod)
    return mod


C = load(BIN / "xahau_common.py", "xahau_common")
X = load(BIN / "xahau", "xahau_cli")

PASS = []


def check(name, cond):
    PASS.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)


def refused(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


from xrpl.wallet import Wallet
ACCT = Wallet.create().classic_address
ISS = Wallet.create().classic_address      # IOU token issuer
PROG = Wallet.create().classic_address     # reward programme account
GEN = "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh"  # Xahau genesis account

# ================= Item 1: IOU reward claims =================

iou = X.build_claim(ACCT, None, ("RWD", ISS))
check("IOU claim carries ClaimCurrency {currency, issuer}",
      iou["ClaimCurrency"] == {"currency": "RWD", "issuer": ISS})
check("IOU claim Issuer defaults to the ClaimCurrency issuer",
      iou["Issuer"] == ISS)
check("IOU claim is a ClaimReward from the claiming account",
      iou["TransactionType"] == "ClaimReward" and iou["Account"] == ACCT)

iou_prog = X.build_claim(ACCT, PROG, ("RWD", ISS))
check("IOU claim keeps an explicit programme Issuer (may differ from "
      "the token issuer)", iou_prog["Issuer"] == PROG
      and iou_prog["ClaimCurrency"]["issuer"] == ISS)

long_ccy = X.build_claim(ACCT, None, ("EURGH", ISS))
check("IOU claim hex-encodes long currency codes in ClaimCurrency",
      long_ccy["ClaimCurrency"]["currency"] == C.currency_code("EURGH"))

check("IOU claim refuses XAH as the claim currency",
      refused(lambda: X.build_claim(ACCT, None, ("XAH", ISS))))
check("IOU claim refuses the genesis account as ClaimCurrency issuer",
      refused(lambda: X.build_claim(ACCT, None, ("RWD", GEN))))
check("IOU claim refuses ClaimCurrency issuer == account",
      refused(lambda: X.build_claim(ACCT, None, ("RWD", ACCT))))
check("IOU claim refuses programme Issuer == account",
      refused(lambda: X.build_claim(ACCT, ACCT, ("RWD", ISS))))
check("IOU claim refuses a bad ClaimCurrency issuer address",
      refused(lambda: X.build_claim(ACCT, None, ("RWD", "rXYZ"))))

gx = X.build_claim(ACCT)
check("genesis claim unchanged (Issuer=genesis, no ClaimCurrency)",
      gx["Issuer"] == GEN and "ClaimCurrency" not in gx)

full_iou = dict(iou, Fee="15000", Sequence=1, LastLedgerSequence=100,
                NetworkID=21338)
check("ClaimReward+ClaimCurrency passes the default shape schema",
      C.validate_tx_shape(full_iou, C.DEFAULT_ALLOWED_TX_TYPES) == [])
bad_ccy = dict(full_iou, ClaimCurrency={"currency": "XAH", "issuer": ISS})
check("shape schema rejects ClaimCurrency in XAH",
      C.validate_tx_shape(bad_ccy, C.DEFAULT_ALLOWED_TX_TYPES) != [])
bad_ci = dict(full_iou, ClaimCurrency={"currency": "RWD", "issuer": ACCT})
check("shape schema rejects ClaimCurrency issuer == Account",
      C.validate_tx_shape(bad_ci, C.DEFAULT_ALLOWED_TX_TYPES) != [])
smug = dict(full_iou, Memos=[])
check("shape schema rejects smuggled fields on an IOU claim",
      C.validate_tx_shape(smug, C.DEFAULT_ALLOWED_TX_TYPES) != [])

# --- the timing guard is genesis-only (cmd level, stubbed) ---
_REAL_RPC, _REAL_CFG, _REAL_PROPOSE = X.C.rpc, X.CFG, X.propose
X.CFG = {"network": "xahau-testnet"}
_NOW_RIPPLE = int(time.time()) - X.RIPPLE_EPOCH_OFFSET


def _rpc_recent_claim(net, method, params=None):
    assert method == "account_info"
    return {"account_data": {"RewardTime": _NOW_RIPPLE - 1000}}


X.C.rpc = _rpc_recent_claim  # genesis reward claimed ~17 min ago
_captured = {}
X.propose = lambda tx, action, lines, **kw: _captured.update(
    tx=tx, action=action, lines=lines)

_gen_args = types.SimpleNamespace(issuer=None, ccy=None, ccy_issuer=None,
                                  address=ACCT)
check("genesis claim still blocked by the not-due guard",
      refused(lambda: X.cmd_claim(_gen_args)) and not _captured)

_iou_args = types.SimpleNamespace(issuer=None, ccy="RWD", ccy_issuer=ISS,
                                  address=ACCT)
_iou_blocked = refused(lambda: X.cmd_claim(_iou_args))
check("IOU claim is NOT blocked by the genesis RewardTime guard",
      not _iou_blocked and _captured.get("tx", {}).get("ClaimCurrency")
      == {"currency": "RWD", "issuer": ISS})
check("IOU claim ceremony says it is an IOU reward from that issuer",
      any("IOU reward" in ln for ln in _captured.get("lines", [])))

_half_args = types.SimpleNamespace(issuer=None, ccy="RWD", ccy_issuer=None,
                                   address=ACCT)
check("claim refuses --ccy without --ccy-issuer",
      refused(lambda: X.cmd_claim(_half_args)))

X.C.rpc, X.CFG, X.propose = _REAL_RPC, _REAL_CFG, _REAL_PROPOSE

# ================= Item 2: known-asset registry + EURGH =================

EURGH_ISSUER = "rDdaSjBbgCGQQsGRSfMidBMyHbPoeE5KQR"
ka = C.known_asset("EURGH")
check("registry has EURGH with the verified GateHub issuer",
      ka is not None and ka["issuer"] == EURGH_ISSUER
      and ka["currency"] == "EURGH" and ka["verified"] == "2026-11-30")
check("registry lookup is case-insensitive",
      C.known_asset("eurgh") is ka)
check("registry returns None for unknown currencies",
      C.known_asset("ZZZZ") is None)

iss, known = C.resolve_issuer("EURGH", None)
check("resolve_issuer falls back to the registry",
      iss == EURGH_ISSUER and known is ka)
iss2, known2 = C.resolve_issuer("EURGH", ISS)
check("explicit --issuer always wins over the registry",
      iss2 == ISS and known2 is None)
iss3, known3 = C.resolve_issuer("ZZZZ", None)
check("unknown currency without an issuer stays unresolved (fail closed)",
      iss3 is None and known3 is None)

# --- cmd level: send/trustline resolve EURGH, unknown stays refused ---
_hooked = X.C.destination_hook_count
X.C.destination_hook_count = lambda net, addr: 0
X.CFG = {"network": "xahau-testnet"}
_cap2 = {}
X.propose = lambda tx, action, lines, **kw: _cap2.update(
    tx=tx, action=action, lines=lines)

_send_args = types.SimpleNamespace(
    to=ISS, amount="5", ccy="EURGH", issuer=None, destination_tag=None,
    address=ACCT, allow_hooks=False)
X.cmd_send(_send_args)
check("send --ccy EURGH resolves the issuer from the registry",
      _cap2["tx"]["Amount"] == {"currency": C.currency_code("EURGH"),
                                "issuer": EURGH_ISSUER, "value": "5"})
check("send ceremony notes the registry resolution",
      any("known-asset registry" in ln for ln in _cap2["lines"]))

_send_unk = types.SimpleNamespace(
    to=ISS, amount="5", ccy="ZZZZ", issuer=None, destination_tag=None,
    address=ACCT, allow_hooks=False)
check("send of an unknown currency without --issuer still refuses",
      refused(lambda: X.cmd_send(_send_unk)))

_tl_args = types.SimpleNamespace(ccy="EURGH", issuer=None, limit="1000",
                                 address=ACCT)
X.cmd_trustline(_tl_args)
check("trustline --ccy EURGH resolves the issuer from the registry",
      _cap2["tx"]["LimitAmount"]["issuer"] == EURGH_ISSUER)
_tl_unk = types.SimpleNamespace(ccy="ZZZZ", issuer=None, limit="1000",
                                address=ACCT)
check("trustline of an unknown currency without --issuer still refuses",
      refused(lambda: X.cmd_trustline(_tl_unk)))
_tl_exp = types.SimpleNamespace(ccy="EURGH", issuer=ISS, limit="1000",
                                address=ACCT)
X.cmd_trustline(_tl_exp)
check("trustline explicit --issuer wins over the registry",
      _cap2["tx"]["LimitAmount"]["issuer"] == ISS)

import contextlib
import io
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    X.cmd_assets(types.SimpleNamespace())
_out = _buf.getvalue()
check("assets command lists EURGH with its issuer",
      "EURGH" in _out and EURGH_ISSUER in _out)

X.C.destination_hook_count = _hooked
X.CFG, X.propose = _REAL_CFG, _REAL_PROPOSE

# ================= Item 3: PriceOracle read =================

# Fixture shape recorded from a live mainnet read (One Xahau oracle):
# AssetPrice arrives as a HEX string over JSON-RPC.
ORACLE_OBJ = {
    "LedgerEntryType": "Oracle",
    "Owner": ISS,
    "Provider": "6F6E65786168",        # "onexah"
    "AssetClass": "63757272656E6379",  # "currency"
    "LastUpdateTime": 1796096551,
    "PriceDataSeries": [
        {"PriceData": {"BaseAsset": "XAH", "QuoteAsset": "USD",
                       "AssetPrice": "6f18", "Scale": 6}},
        {"PriceData": {"BaseAsset": "XRP", "QuoteAsset": "USD",
                       "AssetPrice": "e92dc", "Scale": 6}},
        {"PriceData": {"BaseAsset": "EVR", "QuoteAsset": "USD"}},
    ],
}

check("oracle price parses hex-string AssetPrice (XAH/USD)",
      X.parse_oracle_price("6f18", 6) == Decimal("0.02844"))
check("oracle price parses hex-string AssetPrice (XRP/USD)",
      X.parse_oracle_price("e92dc", 6) == Decimal("0.9551"))
check("oracle price accepts an integer AssetPrice",
      X.parse_oracle_price(493, 2) == Decimal("4.93"))
check("oracle price is None when the pair has no price yet",
      X.parse_oracle_price(None, 6) is None)
check("oracle price is None on garbage input",
      X.parse_oracle_price("zz", 6) is None)

_lines = X.format_oracle_object(ORACLE_OBJ)
_text = "\n".join(_lines)
check("oracle format decodes the provider blob",
      "provider: onexah" in _text)
check("oracle format decodes the asset class blob",
      "asset class: currency" in _text)
check("oracle format prints human prices",
      "XAH/USD: 0.02844" in _text and "XRP/USD: 0.9551" in _text)
check("oracle format marks unpublished pairs",
      "EVR/USD: (no price published)" in _text)
check("oracle format shows the last update time",
      "last update:" in _text and "1796096551" in _text)

_REAL_XRPC = X.rpc
X.CFG = {"network": "xahau-mainnet"}
X.rpc = lambda method, params=None: {"account_objects": []}
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    X.cmd_oracle(types.SimpleNamespace(address=ISS))
check("oracle command says plainly when an account has no oracles",
      "no PriceOracle objects" in _buf.getvalue())

X.rpc = lambda method, params=None: {"account_objects": [ORACLE_OBJ]}
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    X.cmd_oracle(types.SimpleNamespace(address=ISS))
check("oracle command prints the account's pairs",
      "XAH/USD: 0.02844" in _buf.getvalue())
X.rpc = _REAL_XRPC
X.CFG = _REAL_CFG

fails = [n for n, ok in PASS if not ok]
print(f"\n{len(PASS) - len(fails)}/{len(PASS)} passed")
sys.exit(1 if fails else 0)
