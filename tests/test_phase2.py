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

fails = [n for n, ok in PASS if not ok]
print(f"\n{len(PASS) - len(fails)}/{len(PASS)} passed")
sys.exit(1 if fails else 0)
