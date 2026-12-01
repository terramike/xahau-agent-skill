# Phase 2 Spec Spikes (verified 2026-11-30)

What was checked against authoritative sources and live nodes before
building Phase 2. Nothing here is guessed; where a doc and the live
network disagree, the disagreement is recorded and the live behavior
wins.

## 1. IOU reward claims (IOURewardClaim)

Sources: Xahau Docs — ClaimReward transaction page; Amendments page
(IOURewardClaim); RippleState ledger object page; dev.to "Learning
Xahau: PriceOracle and IOURewardClaim" (Ekiserrepe, xahau.js examples).

- An IOU claim is a `ClaimReward` carrying BOTH:
  - `Issuer` — the account whose Hook runs the reward programme. This
    is **not necessarily the token issuer**; it is the account from
    which the reward is requested (it must have a Hook that fires on
    ClaimReward).
  - `ClaimCurrency` — an Issue object `{"currency": "...", "issuer":
    "..."}` naming the reward currency and **its** issuer.
- `ClaimCurrency` constraints (docs, Fields table): cannot be XAH; its
  issuer must not be the genesis account and must not equal `Account`;
  a trustline must exist between `Account` and the ClaimCurrency
  issuer.
- Reward counters for IOU claims live on the trustline's RippleState
  object (`LowReward` / `HighReward`, each with `RewardLgrFirst`,
  `RewardLgrLast`, `RewardTime`, `TrustLineRewardAccumulator`) and are
  **entirely independent** of the genesis XAH reward fields on
  AccountRoot. ⇒ The proposer's not-due guard (which reads AccountRoot
  `RewardTime`) describes the genesis/XAH reward ONLY and must not be
  applied to IOU claims; the programme's Hook defines its own timing.
- The docs' example IOU claim sets `Issuer` == `ClaimCurrency.issuer`
  (the common case). The builder therefore defaults the tx `Issuer` to
  the ClaimCurrency issuer when no programme account is given, and
  accepts an explicit programme account when they differ.
- Genesis/XAH claim unchanged: `Issuer` = genesis account
  `rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh`, no `ClaimCurrency`.

## 2. Known-asset registry / EURGH

Source: Phase 0 verification (live mainnet `account_info` +
`account_lines`, 2026-11-30) — see PHASE0 report.

- EURGH, issuer `rDdaSjBbgCGQQsGRSfMidBMyHbPoeE5KQR` (GateHub Euro,
  MiCA electronic money token issued by Dinaro d.o.o.): live on Xahau
  mainnet, 48 trustlines, ~57,943 EURGH issued at verification time.
- EURGH is a plain IOU: existing Payment/TrustSet machinery handles it.
  The registry is discoverability only — verified entries only, each
  with name, currency, issuer, verification date, and source.

## 3. PriceOracle reads

Sources: Xahau Docs — Oracle ledger object page; `get_aggregate_price`
API page; live mainnet reads (this spike).

- Oracle objects are read with `account_objects` using type filter
  `"oracle"` (verified live). The object carries `Owner`, `Provider`
  (hex blob), `AssetClass` (hex blob), `LastUpdateTime`, and
  `PriceDataSeries`: entries `{"PriceData": {"BaseAsset", "QuoteAsset",
  "AssetPrice", "Scale"}}`, 1–10 pairs. Effective price =
  `AssetPrice × 10^(-Scale)`.
- **Live smoke (mainnet):** account `roratatoAYHjnDY5Fhc3uCvDy2Y3oeQQf`
  (One Xahau's public oracle, per their data room) holds 2 Oracle
  objects — a "currency" doc (XAH/USD, XRP/USD, EVR/USD, XXX/USD,
  RVN/USD) and an "earth" doc (CO2/PPM, SST/DGC, …). Provider hex
  decodes to `onexah`.
- **Encoding quirk (live-observed):** over this JSON-RPC, `AssetPrice`
  arrives as a **hex string** (e.g. `"e92dc"` = 955644, scale 6 →
  XRP/USD 0.955644 — matching XRP's real price at probe time; CO2
  `"a7a3"` scale 2 → 429.15 ppm also matches reality). The reader
  parses string prices as hex, integers as-is.
- **Timestamp discrepancy (recorded, live wins):** the Oracle docs page
  calls `LastUpdateTime` a Ripple Epoch timestamp, but the live values
  (e.g. 1796096551 at probe time) align with **Unix** epoch seconds,
  and the XLS-47 tutorial text also says Unix. The reader displays the
  value interpreted as Unix time and also prints the raw value.
- `OracleDocumentID` was not present in the `account_objects` response
  for these objects; the reader prints it when present, omits it when
  not. (Aggregation via `get_aggregate_price` is out of scope for this
  read command.)

## 4. PWALoader (AccountSet + AppLoader)

Sources: Xahau Docs — AppLoader ledger object page (incl. Document
Validation, Fees and Reserves, Retrieving the Object); AccountSet page;
Amendments page (PWALoader, enabled mainnet 2026-11-09); live testnet
reads (this spike).

- Publish/overwrite: `AccountSet` with a non-empty `AppLoader` field
  (hex blob). Remove: empty `AppLoader` — **not built** in this phase
  (publish + inspect only).
- Document validation (ledger rejects violations with `temMALFORMED`):
  non-empty, ≤ 4096 bytes, well-formed UTF-8, no C0 control characters
  except TAB/LF/FF/CR and no DEL, begins (after optional BOM and
  whitespace) with an HTML doctype or an `<html` start tag, contains an
  `<html` start tag followed later by a `</html>` end tag, and nothing
  but whitespace after the last `</html>`. The builder enforces all of
  these client-side, not just size/UTF-8.
- **Fee:** normal base fee **plus 1 drop per byte** of the document, on
  every publish/overwrite; underpaying returns `telINSUF_FEE_P`. No
  owner reserve. The generic 3×-median fee does NOT account for the
  per-byte part (on a quiet network it can be *below* base+bytes), so
  autofill sets `Fee = max(generic, base_fee + document_bytes)` for
  AppLoader-carrying AccountSets.
- **Codec gap (verified by experiment):** xrpl-py 5.2.0's binary codec
  cannot encode an AccountSet carrying `AppLoader` (returns None from
  `tx_binary_if_known`); a plain AccountSet encodes fine. AppLoader
  proposals therefore follow the existing canonical-JSON envelope
  pattern used for Xahau-only types — the same documented deviation as
  Remit/ClaimReward/Import.
- **Read path (verified live):** the AppLoader object is **not** linked
  into the owner directory, so `account_objects` never returns it. Use
  `ledger_entry` with the `app_loader` selector:
  `{"app_loader": "<address>", "ledger_index": "validated"}`. Verified
  against testnet account `rBXkjVQ7H534S6RQL38Y21oxYVG3M1BQky`
  (Cobblr Labs' on-chain page): object found, 2,423 bytes,
  `AppLoaderSequence` 2 — matching their published page. An account
  with no loader returns a result with no `node`.
