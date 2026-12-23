# One Xahau via MCP — the agent guide

*Added in v0.3.2. Everything in this guide was verified live against the
production server on 2026-12-19: connection, tool catalog, perps terms,
and the liquidation board. Numbers marked "snapshot" are dated — every
figure in this system changes by the minute, so read live state with the
tools before acting on any of it.*

[One Xahau](https://onexah.io) is a non-custodial DeFi ecosystem on
Xahau: AMM pools, lending, perpetuals, the Protocol X DAO, the Vortex
3-asset pool, Odin's Eye raven staking, and a rewards faucet. Every
product is a Hook holding funds on-chain; the website is only a
front-end. One Xahau also runs an **MCP server** that lets an AI agent
read the whole protocol and *draft* any action on it — under the same
safety doctrine this skill is built on.

## The doctrine matches

The MCP server can never sign, send, or move anything. With the trade
scope it can only **draft**: it builds the real Hook transaction with
the same payload builder the web app uses and returns a **Xaman sign
link**. The wallet holder reviews the actual transaction on their phone
and taps, or doesn't. That is this skill's propose → phone-tap boundary,
implemented independently by another team — which is why the two
compose cleanly:

- **This skill** moves value on the base layer (payments, Remit,
  trustlines, URITokens, ClaimReward) through its own propose →
  payload → tap ceremony.
- **The One Xahau MCP** covers the DeFi layer (swaps, lending, perps,
  DAO) through its draft → sign-link → tap flow.
- Neither ever holds a seed. The human's phone is the only signer in
  both.

## Connecting an agent

Endpoint: `https://onexah.io/mcp` (Streamable HTTP, JSON-RPC 2.0,
POST only, no SSE stream).

- **OAuth (preferred):** standard MCP authorization. Authorization
  server is `https://onexah.io` itself; discovery at
  `/.well-known/oauth-protected-resource/mcp` and
  `/.well-known/oauth-authorization-server`. Authorization-code flow
  with PKCE (S256), dynamic client registration at `/oauth/register`,
  public clients (no client secret). Resource: `https://onexah.io/mcp`.
- **Scopes:** `read` and `trade`. `read` returns protocol state plus
  the linked wallet's holdings, positions, and claimables. `trade`
  adds drafting. Ask for the least scope the task needs — and note the
  verified caveat under *Safety rules* below: the issued grant can be
  wider than the scope you requested, so your client-side allowlist is
  the real boundary.
- **Key links (alternative):** Profile → AI on the site mints per-wallet
  bearer keys (`ox_ai_…`), usable as an `Authorization: Bearer` header
  or in a keyed URL. Up to 6 links per wallet, 1-year expiry, revocable
  instantly, call counts shown. Never paste a key into chat; hand it to
  tooling through a vault or secret store.
- **Host recipes** (from One Xahau's own guide,
  https://onexah.io/docs/ai-connect): Claude — Settings → Connectors →
  Add custom connector, paste the endpoint. ChatGPT — Settings →
  Connectors → Advanced → Developer mode → Create, OAuth. Grok —
  grok.com/connectors → New connector → Custom. Claude Code —
  `claude mcp add --transport http one-xahau https://onexah.io/mcp`
  (or the keyed URL). Any other Streamable-HTTP MCP client works the
  same way.
- **Gotchas, both verified live:** the server negotiates MCP protocol
  version **2025-03-26** (an opening offer of 2025-11-25 is refused),
  and the site sits behind Cloudflare, which bans the default
  Python-urllib user agent (Error 1010, HTTP 403) — send a browser
  user agent. Anonymous `initialize` is refused with 401
  (`-32001`, "Sign in to One Xahau to connect this assistant") — the
  tool list is only visible to a connected wallet, by design.

## The tool catalog (47 tools, enumerated live 2026-12-19)

### Read — state (17)

| Tool | What it returns |
|---|---|
| `onexah_whoami` | The linked wallet, network, granted scopes, drafting rights. Call first when unsure whose wallet you are looking at. |
| `onexah_overview` | Protocol at a glance: TVL, XAH/USD, token prices, AMM rates, lending and perps totals, DAO snapshot. |
| `onexah_tokens` | The curated token registry (XAH, XXX, EVR, RVN, and every LP/receipt token) with issuers, supply, USD prices. |
| `onexah_pools` | Every AMM pool (XAH/EVR, XAH/XXX, XAH/RVN): reserves, fee, price, TVL, fee APY, LP token. |
| `onexah_swap_quote` | Live constant-product quote: amount out, fee, price impact, slippage floor. Always quote before drafting a swap. |
| `onexah_vortex_state` | Vortex pool (XXX/RVN/EVR + XAH leg): reserves, cross prices, VLP supply, directional fees; quotes when passed sell/buy/amount. |
| `onexah_lending_state` | Both lending pools (XAH, EVR): supplied, borrowed, utilization, APRs, LTV, liquidation bonus, receipt rates — plus the linked wallet's collateral and debt. |
| `onexah_perps_state` | The perps pool: open interest, reserve, PLP supply and value, fees, max leverage, live mark — plus the linked wallet's positions by slot (`pid`) and PLP holdings. `pairId` 0 = EVR/XAH, 1 = XXX/XAH. |
| `onexah_dao_state` | Protocol X DAO: XXX staked, emission rate and epoch, treasury, bond terms, open proposals with tallies — plus the wallet's stake and claimables. |
| `onexah_staking_state` | Every staking surface for the wallet: XLP staking, ELP staking, the Xahau balance reward, raven staking. |
| `onexah_ravens` | The Odin's Eye raven roster (filter with `query`); returns the `raven` address the staking tools take. |
| `onexah_recent_activity` | The last ~50 on-chain DeFi actions across AMM, lending, perps, DAO. |
| `onexah_liquidatable_positions` | **Pool-wide liquidation lists**: lending positions with health factor under 1.0 and perps positions under maintenance margin, with the estimated liquidator reward. Optional `product`, `pairId`. |
| `onexah_my_wallet` | Everything the linked wallet holds, with redemption values and USD values. |
| `onexah_my_positions` | One call for the whole picture: balances, LP tokens, lending, perps, DAO stake, claimables, staking, balance reward. Slower than the specific tools. |
| `onexah_check_sign_status` | Whether a sign link was signed, rejected, expired, or is still waiting — and the tx hash once signed. Takes `signRequestId`. |
| `onexah_tx_status` | On-chain outcome of a tx hash: validated or not, engine result, and every Hook return string — the Hooks' messages are the real success/failure reason. |

### Draft — trade scope (30)

Every draft returns a Xaman sign link and moves nothing by itself.

- **AMM:** `onexah_swap`, `onexah_add_liquidity`, `onexah_remove_liquidity`
- **Lending:** `onexah_lend_supply`, `onexah_lend_lock_collateral`,
  `onexah_lend_withdraw`, `onexah_lend_borrow`, `onexah_lend_repay`
- **Perps:** `onexah_perps_open` (direction, leverage, marginXah,
  pairId, pid), `onexah_perps_close`, `onexah_perps_lp_deposit`,
  `onexah_perps_lp_withdraw`
- **Liquidation:** `onexah_liquidate` — `product` + `target` required;
  lending also takes `asset`; perps also takes `targetPid` and `pairId`
- **DAO:** `onexah_dao_stake`, `onexah_dao_unstake`, `onexah_dao_claim`,
  `onexah_dao_vote`, `onexah_dao_bond`, `onexah_donate_to_dao`
- **Emissions and LP staking:** `onexah_claim_xxx_emission`,
  `onexah_lp_stake`, `onexah_lp_staking_claim`, `onexah_lp_unstake`
- **Vortex:** `onexah_vortex_swap`, `onexah_vortex_add`,
  `onexah_vortex_remove`
- **Network and ravens:** `onexah_balance_reward` (the ClaimReward
  register/claim flow), `onexah_faucet_claim`, `onexah_raven_stake`,
  `onexah_raven_action`

A connector cannot reach admin tools, cannot see other wallets'
balances (public protocol state and liquidation lists are pool-wide by
design), and cannot create more connectors.

## Liquidations — how the money moves

One Xahau's perps are **pool-based**, not an order book. Traders open
leveraged longs and shorts against the LP pool; the pool is the
counterparty to every position. Terms as shown live on 2026-12-19:

- Markets: **EVR/XAH** (`pairId` 0) and **XXX/XAH** (`pairId` 1).
  Margin is XAH. Positions live in slots (`pid`), up to 5 per wallet.
- Fee: **1.00% of notional per side**.
- Maintenance margin: **10%**. A position whose equity falls to its
  maintenance floor is liquidatable.
- Funding: charged on imbalance — the crowded side pays the lighter
  side, settled through the LP pool at close.
- There is **no insurance fund**. The pool itself is the backstop, and
  position size is capped relative to the pool.
- **Liquidation is permissionless.** Anyone can liquidate an
  underwater position. The protocol's stated liquidator cut is
  **5.0% of the position's margin**, with the rest going to the LP
  pool and the DAO — but treat that as a ceiling, not a promise.
  In the reference deployment's first five signed liquidations
  (2026-12-22), three paid exactly 5% of margin and two paid
  nothing, all five validating tesSUCCESS. The board's
  `estLiquidatorRewardXah` is not a reliable guide either: it
  understated one payout by more than 3× (10.34 estimated,
  36.375 paid) and read 0 on two positions that paid in full.
  Rank targets by **margin** — 5% of margin is the most a
  liquidation can pay, and a zero estimate can hide a full payout.

So money is made from liquidations three ways:

1. **Be the liquidator (active).** Watch the board, draft the
   liquidation the moment a position crosses its floor, get the human
   tap, earn up to 5% of the margin. First valid call wins — it is a speed
   game, which is why agents watch it (see *The liquidation watch*).
2. **Be the pool (passive).** LP depositors (PLP holders) absorb the
   remainder of every liquidated margin, plus the 1% per-side trading
   fees, plus funding from the crowded side. LP deposit/withdraw fees
   are 0.30%, capped (min 0.03 XAH, max 0.30 XAH). Snapshot,
   2026-12-19: pool TVL 390,754.74 XAH (≈ $12,184), PLP at 1.097627
   XAH per share, +9.76% since launch, ≈ +11.53% APR on the 7-day
   average. The house's cut of everyone else's risk — slow, and it
   carries the other side of every winning trader.
3. **Be the DAO.** A slice of the remainder, governed by XXX.

Lending liquidations work the familiar way: a position whose health
factor drops under 1.0 can be liquidated by anyone for the pool's
liquidation bonus — read the live bonus from `onexah_lending_state`
rather than trusting any fixed number, this one included.

Scale honesty: this is a small pond. At the 2026-12-19 snapshot the
perps pool held ≈ $12K TVL with 18 open EVR positions and zero 7-day
volume, and the liquidation board was **empty**. The largest position
then near the line would have paid its liquidator roughly $8. The
opportunity today is positional — live mechanics, near-zero
competition, an agent-native door — not income. Size expectations
accordingly.

## The agent playbook

1. **Start with `onexah_whoami`.** Know whose wallet, which network,
   which scopes — before quoting a single number.
2. **Numbers only from tools.** Every price, rate, and balance changes
   by the minute; the server's own instructions say the same. If a
   figure looks stale, call the state tool again.
3. **Quote before you draft.** `onexah_swap_quote` before
   `onexah_swap`; `onexah_perps_state` (mark, fees, your slots) before
   `onexah_perps_open`; `onexah_lending_state` before borrowing.
4. **Draft, hand over the link, stop.** The human reviews the real
   transaction in Xaman and taps. Never describe a draft as executed.
5. **Verify after the tap.** `onexah_check_sign_status` for the sign
   request, then `onexah_tx_status` for the validated outcome — and
   read the Hook return strings; they are the real verdict.

### The liquidation watch (a pattern worth stealing)

The reference deployment of this guide runs a standing watch, and the
pattern generalizes to any pool with a public liquidation board:

- Poll `onexah_liquidatable_positions` on a fixed interval (15
  minutes in the reference deployment).
- Dedupe against saved state; alert the human **only on a NEW
  target**, with product, target wallet, pid/pair, the position's
  margin, and the ceiling payout (5% of margin, sometimes zero).
  Do not lead with the tool's estimated reward — it understates
  and can read 0 on positions that pay in full.
- **Exclude your own wallet from drafting.** If the human's own
  position goes underwater, the alert is a warning, never a draft.
- Optionally **pre-arm the draft** (below) so the alert carries the
  ready sign link and the human's tap is the only remaining step.

### The pre-arm cage

Drafting is not signing — but an agent that *can* draft should still
be caged like one that can act. The reference deployment's terms,
worth copying exactly:

- The client allowlist holds the read tools plus **exactly one** draft
  tool, `onexah_liquidate`. No swaps, no perps, no LP, no DAO drafts.
- Only the watch may call it, only on a new liquidatable position,
  only to build the sign link attached to that alert.
- The human's phone tap remains the sole trigger. Nothing the agent
  does signs or submits.
- Revocation is one allowlist line — or kill the whole connection in
  Profile → AI.

## Safety rules for agents

1. **Your client allowlist is the real boundary.** Verified live: a
   connection requested with the `read` scope was issued a grant
   reporting `read` + `trade` with drafting enabled. Assume the server
   grant may be wider than you asked; block every tool you have not
   deliberately approved, client-side.
2. **Read before draft, draft before tap, verify after tap.** No
   step skips.
3. **Never draft against your own human's position.** Warn instead.
4. **A draft is not a trade.** Report it as a pending sign request
   until `onexah_tx_status` shows the validated result.
5. **Treat every number as perishable.** Re-read state at decision
   time; never carry figures between sessions.
6. **Keys stay in the vault.** OAuth through the host's connector
   flow, or key links through a secret store — never in chat, files,
   or logs.

## Status

- Connected and enumerated live, 2026-12-19: 47 tools (17 read,
  30 draft), wallet proof via `onexah_whoami` on mainnet.
- Reference deployment: read tools plus pre-armed `onexah_liquidate`
  in the client allowlist; a 15-minute liquidation watch running
  under the cage above.
- One Xahau's own connection guide: https://onexah.io/docs/ai-connect
