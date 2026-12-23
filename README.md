# Xahau Agent Skill

Let your AI agent move XAH and use Xahau apps — with you approving every
transaction on your phone.

This skill lets an AI agent (Muse, Codex, Grok — any agent with a
terminal) interact with the **Xahau network**: send payments, manage
trustlines, mint URITokens, claim the monthly XAH reward, and check out
on xMerch storefronts. It was built so a non-technical owner can hand
their agent a wallet task and stay in control.

*Formerly `xahau-muse-skill` — renamed in v0.2.0 because the skill is
agent-agnostic, not Muse-only. The old repo address redirects here,
and the installer upgrades v0.1 installs in place.*

## The safety model

Nothing moves until you tap approve on your phone in the Xaman app —
the skill can only propose transactions, never sign them. Your spending
policy (which network, how much per transaction, which destinations) is
enforced by the software before any sign request is created, and an
empty destination list means no payments at all. Every proposal is
sealed with a cryptographic hash, so anything changed after you review
it is rejected automatically.

There is **no seed and no private key anywhere in this skill, ever.**

## Install

macOS / Linux:

```bash
git clone https://github.com/terramike/xahau-agent-skill
cd xahau-agent-skill
./install.sh
```

The installer checks Python, installs what's needed (using a private
environment when your system requires it), puts `xahau`,
`xahau-payload`, and `xmerch` on your PATH, and runs the test suite as
a self-check. Re-running it is always safe.

Windows (PowerShell) — three manual steps:

```powershell
git clone https://github.com/terramike/xahau-agent-skill
cd xahau-agent-skill
pip install -r requirements.txt
python bin/xahau --help   # sanity check
```

Then use `python bin/xahau`, `python bin/xahau-payload`, `python bin/xmerch`
in place of the bare commands below.

## Your first payment (testnet — free, safe)

```bash
xahau setup --address rYOURADDRESS --network xahau-testnet
xahau init-policy
```

Open `~/.xahau/policy.json` and add a second address you control to
`destination_allowlist` (testnet starts locked: empty = no payments).
Fund both addresses at the [testnet faucet](https://test.xahauexplorer.com/faucet)
(a second account in Xaman works fine — payments to yourself are
rejected by the ledger as redundant), then:

```bash
export XAMAN_API_KEY=… XAMAN_API_SECRET=…   # your own Xaman dev-console app
xahau send --to rSECONDADDRESS --amount 0.1 --ccy XAH   # review the proposal!
xahau-payload send --hash <proposal-hash>              # approve the tap in Xaman
```

Read the proposal carefully before the tap — that review is the whole
point. Full walkthrough: [`QUICKSTART.md`](QUICKSTART.md).

## What it can do

- **Payments** (`xahau send`) and multi-asset **Remit**
- **Trustlines**, **URIToken** mint/buy/burn, monthly **ClaimReward**
  (XAH genesis reward **and IOU reward programmes**)
- **Known assets** (`xahau assets`): send/trustline resolve verified
  issuers by currency — seeded with EURGH (GateHub Euro)
- **PriceOracle reads** (`xahau oracle`): pairs, prices, providers
- **PWALoader pages** (`xahau pwa-publish` / `xahau pwa`): publish a
  ≤4 KB HTML page on your account — AppLoader-only `AccountSet`, and
  the policy schema rejects every other account-setting field
- **Burn2Mint Import** (Xahau-side; the XRPL burn stays manual)
- **Hook awareness**: inspect installed Hooks, refuse blind sends into
  Hook-guarded destinations, diagnose `tecHOOK_REJECTED`
- **xMerch**: browse public storefronts, pay via official checkout
- **One Xahau DeFi via MCP** (guide: [`ONEXAH.md`](ONEXAH.md)): read
  the whole One Xahau protocol — AMM, lending, perps, DAO — through
  its MCP server, and draft any action as a Xaman sign link under the
  same never-sign doctrine, including the permissionless liquidation
  board (liquidator earns up to 5.0% of margin — sometimes zero;
  see ONEXAH.md)

## What it won't do

- Never asks for, receives, or stores a wallet seed.
- Never installs or modifies Hooks on your account (Hook *awareness*
  only — inspection, gating, diagnostics).
- xMerch vendor order/fulfillment APIs are not included.
- Mainnet is a deliberate opt-in: `network_lock` stays `xahau-testnet`
  until you change it yourself.

## Docs

- [`QUICKSTART.md`](QUICKSTART.md) — one page, first payment
- [`SKILL.md`](SKILL.md) — the full operator manual
- [`ONEXAH.md`](ONEXAH.md) — One Xahau via MCP: the DeFi companion
  guide (tool catalog, liquidations, agent safety rules)
- [`evals/`](evals/) — behavioral eval pack: 14 scored safety cases
  for agents running this skill
- [`llms-full.txt`](llms-full.txt) — the whole skill in one fetch;
  [`skill.json`](skill.json) — the machine-readable manifest
- [`SECURITY.md`](SECURITY.md) — the security model and how to
  report; [`CHANGELOG.md`](CHANGELOG.md) — version history
- [`PLAN.md`](PLAN.md) — design decisions and build history

## Proven on mainnet

v0.1.0 completed a clean end-to-end mainnet payment through Xaman:
propose → payload → phone tap → validated `tesSUCCESS`
([`9BB40E4F…00CF`](https://xahauexplorer.com/tx/9BB40E4FB19A01CC01089671224506E875582B3DF6B586147B4612B5538C00CF),
0.1 XAH, fee 0.015 XAH, ledger 26055772).

## Watch it work

The propose ceremony, recorded live on testnet with the real CLI —
setup, a balance read, the fail-closed policy, and a hash-bound
proposal. It stops where the skill stops: at the proposal. The tap
is yours.

![The propose ceremony](demo/demo.svg)

The same session as an asciinema cast: [`demo/demo.cast`](demo/demo.cast)
(`asciinema play demo/demo.cast`). How it was recorded:
[`demo/README.md`](demo/README.md).

## Related work

- [Xahau, Built in the Open](https://terramike369.gitbook.io/xahau-hooks) — the book: both Xahau
  skills, the known-hooks registry and the guides, on GitBook.
- [This skill's wiki](https://github.com/terramike/xahau-agent-skill/wiki)
  — the GitHub-native mirror: quickstart, about, releases.

- [xahau-hooks-skill](https://github.com/terramike/xahau-hooks-skill)
  — the companion Hooks skill: inspect, verify and explain the Hooks
  installed on any Xahau account against a registry of known Hooks.
  This skill never installs Hooks; the companion is how you check
  them.
- [xahau-hooks-dev](https://github.com/XRPDomains/xahau-hooks-dev)
  (XRPDomains) — a deep Hook development skill (scaffolding, mock
  runtime, guard diagnostics, artifact provenance).
- [xrpl-muse-skill](https://github.com/terramike/xrpl-muse-skill)
  — the XRPL sibling of this skill, same propose → approve → sign
  discipline on the XRP Ledger.
- [Hooks Builder](https://builder.xahau.network) — the official
  browser IDE for developing Hooks on testnet.
- [Xahau Hooks docs](https://xahau.network/docs/hooks/) — the
  official documentation.

## License

MIT — see [LICENSE](LICENSE).
