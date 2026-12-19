# Security

## The model, in one paragraph

This skill never holds a wallet seed or private key, and it cannot
sign or submit anything. It *proposes* transactions; a separate
payload step turns a human-approved, hash-bound proposal into a
Xaman sign request; the wallet owner's phone tap in Xaman is the
only approval that moves funds. Local policy gates (network lock,
spend limits, destination allowlist) run before any payload is
created. The companion One Xahau MCP surface follows the same
doctrine: agents draft, humans sign.

## Reporting a vulnerability

Please report security issues privately, not as public issues:

- GitHub: use **Private vulnerability reporting** on this repository
  (Security → Report a vulnerability), or
- Contact the maintainer through the channels listed on
  https://terramike.com

Expect an acknowledgement within a few days. Coordinated disclosure
is appreciated; the maintainer will credit reporters who want it.

## Scope notes

- **In scope:** the proposer and payload CLIs in `bin/`, the policy
  and envelope logic in `bin/xahau_common.py`, the installer, and the
  documented MCP client-allowlist pattern in `ONEXAH.md`.
- **Out of scope:** the Xaman app and API, the Xahau network itself,
  and One Xahau's MCP server (report those to their own teams).
- A "vulnerability" that requires the wallet owner to approve a
  malicious transaction on their own phone, after reviewing the full
  ceremony, is the documented trust boundary working as designed —
  but reports about anything that makes that review misleading
  (wrong amounts, hidden fields, hash mismatches) are exactly what
  this file exists for.

## Never send

Do not include a wallet seed, a Xaman API secret, or an MCP key in a
report, an issue, or a pull request. Describe the shape of the
problem; secrets are never needed to reproduce a finding here.
