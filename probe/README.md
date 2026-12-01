# MTProto connectivity probe

A standalone, throwaway service that answers one question from wherever it
runs: **can this network carry Telegram MTProto?**

It is deliberately independent of the telegram-mcp server: no MCP, no
personal account, no session, no real app credentials.

## How it works

`probe.py` uses Telethon with dummy `api_id`/`api_hash` (defaults
`12345` / all-zero hash; overridable via `PROBE_API_ID` / `PROBE_API_HASH`).
For each production Telegram data center (DC1–DC5, port 443) it:

1. Opens a connection and completes **MTProto auth-key generation** — the
   Diffie-Hellman handshake that begins every MTProto session. This is pure
   transport: it involves no account and works (or fails) regardless of the
   credentials being dummy.
2. Tries one unauthenticated MTProto request (`help.getConfig`) as a bonus
   signal. With dummy app credentials Telegram may reject it; that is
   reported separately and does **not** change the transport verdict.

Results are served as JSON:

- `GET /` — the report: `mtproto_reachable` (true if at least one DC
  completed the handshake), per-DC success/latency/error.
- `GET /health` — liveness only (`{"status": "ok"}`), no Telegram contact.

## What it proves — and what it does not

- ✅ Proves the network path carries real MTProto traffic to Telegram DCs
  (the exact thing that fails from Muse's VM, where TCP connects succeed
  but the handshake is reset by the egress path).
- ❌ Does not prove a real login will succeed: it uses no session and dummy
  app credentials, so anything past the handshake (API calls, account auth)
  is out of scope by design.

## Local validation (2026-12-01, Muse's VM — the known-blocked network)

```json
{ "mtproto_reachable": false, "dcs_ok": 0, "dcs_total": 5 }
```

All five DCs failed during connection/auth-key generation (connection
resets; on DC5 the egress path injected a non-MTProto stream). That is the
expected result on a blocked network and validates the detection logic:
on Render, `mtproto_reachable: true` with `dcs_ok ≥ 1` is the pass signal.

## Lifecycle

Deployed as the second free service in `render.yaml`
(`telegram-mtproto-probe`, Frankfurt). **Delete it from Render once the
connectivity question is answered** — it has no other purpose. It holds no
secrets and touches no account, so leaving it up briefly is harmless, but
it does consume shared free-tier instance hours while awake.
