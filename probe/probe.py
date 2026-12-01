#!/usr/bin/env python3
"""Standalone Telegram MTProto connectivity probe.

Purpose: prove (or disprove) that the network this service runs on can carry
Telegram's MTProto protocol — WITHOUT any personal account, session or real
app credentials. It uses Telethon with dummy api_id/api_hash, connects to
several production Telegram data centers, and completes the MTProto auth-key
generation (the Diffie-Hellman handshake that starts every MTProto session).
That handshake is pure transport: it needs no account and no valid app
credentials. As a bonus it then tries one unauthenticated MTProto request
(help.getConfig); that step MAY be rejected with dummy credentials and is
reported separately — it is not part of the transport verdict.

Why this exists: Muse's VM can open raw TCP sockets to Telegram DCs but the
egress path resets the connection as soon as real MTProto bytes flow
("Connection reset by peer" during auth_key gen). This probe distinguishes
"TCP opens" from "MTProto works", from wherever it is deployed (Render).

Endpoints:
  GET /        -> JSON report of the last probe run (runs one first if needed)
  GET /health  -> 200 {"status": "ok"} (liveness only, no Telegram contact)

Environment:
  PORT            HTTP port (Render injects it; default 10000)
  PROBE_API_ID    optional override of the dummy api_id (default 12345)
  PROBE_API_HASH  optional override of the dummy api_hash
  PROBE_TIMEOUT   per-DC connect timeout in seconds (default 20)
"""

import asyncio
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from telethon import TelegramClient, functions
from telethon.sessions import StringSession

# Production Telegram data centers (id, ipv4, port). Telethon's defaults.
DATA_CENTERS = [
    (1, "149.154.175.53", 443),
    (2, "149.154.167.51", 443),
    (3, "149.154.167.220", 443),
    (4, "149.154.166.120", 443),
    (5, "91.108.56.130", 443),
]

API_ID = int(os.getenv("PROBE_API_ID", "12345"))
API_HASH = os.getenv("PROBE_API_HASH", "00000000000000000000000000000000")
TIMEOUT = float(os.getenv("PROBE_TIMEOUT", "20"))

_lock = threading.Lock()
_last_report = None
_last_run_at = 0.0


async def probe_dc(dc_id, ip, port):
    """Connect to one DC and complete auth-key generation."""
    started = time.monotonic()
    result = {
        "dc": dc_id,
        "address": f"{ip}:{port}",
        "tcp_connect_and_auth_key": False,
        "unauthenticated_get_config": None,
        "latency_ms": None,
        "error": None,
    }
    client = TelegramClient(
        StringSession(), API_ID, API_HASH, timeout=TIMEOUT, connection_retries=1
    )
    # Point the fresh (empty) session at the DC we want to test.
    client.session.set_dc(dc_id, ip, port)
    try:
        # connect() performs the MTProto auth-key generation handshake.
        await asyncio.wait_for(client.connect(), timeout=TIMEOUT + 5)
        result["tcp_connect_and_auth_key"] = True
        result["latency_ms"] = round((time.monotonic() - started) * 1000)
        # Bonus check: an MTProto request that needs no user account. With
        # dummy app credentials Telegram may reject it — recorded, not fatal.
        try:
            await asyncio.wait_for(
                client(functions.help.GetConfigRequest()), timeout=TIMEOUT
            )
            result["unauthenticated_get_config"] = True
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            result["unauthenticated_get_config"] = False
            result["get_config_error"] = f"{type(exc).__name__}: {exc}"
    except Exception as exc:  # noqa: BLE001 - the whole point is to report it
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["latency_ms"] = round((time.monotonic() - started) * 1000)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
    return result


async def run_probe():
    results = []
    for dc in DATA_CENTERS:
        results.append(await probe_dc(*dc))
    ok = any(r["tcp_connect_and_auth_key"] for r in results)
    return {
        "mtproto_reachable": ok,
        "dcs_ok": sum(1 for r in results if r["tcp_connect_and_auth_key"]),
        "dcs_total": len(results),
        "credentials": "dummy (no personal account or session used)",
        "results": results,
        "checked_at_unix": time.time(),
    }


def get_report():
    global _last_report, _last_run_at
    with _lock:
        if _last_report is None:
            _last_report = asyncio.run(run_probe())
            _last_run_at = time.time()
        return _last_report


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - stdlib naming
        if self.path.startswith("/health"):
            body = json.dumps({"status": "ok"}).encode()
            code = 200
        elif self.path == "/" or self.path.startswith("/?"):
            body = json.dumps(get_report(), indent=2).encode()
            code = 200
        else:
            body = b'{"error": "not found"}'
            code = 404
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep logs quiet
        pass


def main():
    port = int(os.getenv("PORT", "10000"))
    # Warm the cache in the background so /health answers immediately and the
    # first GET / does not block on five DC timeouts.
    threading.Thread(target=get_report, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"probe listening on 0.0.0.0:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
