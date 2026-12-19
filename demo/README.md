# Demo

`demo.svg` is an animated terminal capture of the propose ceremony,
recorded live on **Xahau testnet** with the real CLI — no mock, no
retyping. `demo.cast` is the same session in
[asciinema](https://asciinema.org) v2 format
(`asciinema play demo.cast`).

What it shows:

1. `xahau setup` — address + network only; the config never holds keys
2. `xahau balance` — a live read (1,000 test XAH)
3. `xahau init-policy` — the fail-closed policy file
4. A human edit adding one destination to the allowlist (empty = no
   payments at all)
5. `xahau send` — the full proposal ceremony: network, account,
   amount, fee, sequence, and the hash a human must approve before
   `xahau-payload` can turn it into a Xaman sign request

The recording stops where the skill stops: at the proposal. The tap
is the wallet owner's, on their phone — the mainnet proof of the
full path (propose → payload → tap → validated `tesSUCCESS`) is the
transaction linked in the README.
