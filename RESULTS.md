# Verification results — telegram-mcp v3.3.50 (pinned 238fd1a)

Summary of the verification performed locally on 2026-12-01 before this
deployment package was prepared. Source of record:
`~/workspace/custom-connectors/custom.telegram/CONNECTOR.md` (Muse workspace).

## Unit tests (project suite, fully offline)

Run inside a network namespace (`unshare -n`, no network at all), dummy
environment from the project's own conftest, no credentials:

- **2333 passed, 11 failed, 0 skipped** (2344 total, ~110 test files).
- All 11 failures are environmental, verified by re-running with loopback
  networking available (10 of 11 then passed):
  - 9× `test_event_streams.py` (http/sse variants) + 1× session-pool test —
    they need loopback sockets, which are down inside `unshare -n`. (The
    HTTP transport tests are also out of scope for the local stdio design.)
  - 1× `test_aliases.py` unreadable-file test — the suite runs as uid 0 in
    the VM and root ignores the chmod 000 the test relies on.
- No test attempted any external connection: the run had no network.

Targeted re-runs for this deployment package (2026-12-01):
`tests/test_chat_allowlist.py` + `tests/test_runtime.py` +
`tests/test_side_effect_annotations.py` — **198 passed**.

## Dependency vulnerability scan (pip-audit over the locked set)

- 70 packages scanned; **51 known vulnerabilities in 4 packages**. The OSV
  records carried no CVSS severity ratings, so none are invented here, and
  no critical/high severity could be confirmed from the scan data.
- `pyjwt 2.13.0` — 15 advisories (fix: 2.14.0/2.15.0). Runtime-relevant (it
  ships with `mcp[cli]`), but exposure in the local configuration is low:
  the advisories concern JWT/JWKS verification flows used by MCP HTTP auth;
  the local connector is stdio-only with no token verification. Note for
  the Render shape: HTTP transport is used there, still with the server's
  own static-bearer check (hmac compare), not PyJWT verification.
- `filelock 3.32.2` — 12 advisories (fix: 4.2.1), mostly Windows lock
  semantics; the Unix-relevant one is UnixFileLock emptying a file found at
  the lock path. Used by the server's session-lock code; lock paths are our
  own state paths, not attacker-controlled.
- `black 26.5.1` — 1 advisory (bundled GitHub Action). Dev-only, never
  imported by the server.
- `virtualenv 21.7.4` — 23 advisories in environment-creation paths.
  Dev-only tooling, never imported by the server.
- Dependencies are pinned by `uv.lock`; any version change requires a fresh
  security review (standing rule).

## Tool-surface verification (offline, in-process)

- Server registers **157 tools**.
- `TELEGRAM_EXPOSED_TOOLS=read-only` hides 87 → **70** read-annotated
  survivors. The 10 extra vs. our allowlist are exactly the read-annotated
  tools with real side effects: `open_photo`, `get_photo_sheet`,
  `preview_custom_emoji`, `transcribe_voice`, `view_video`, `list_accounts`,
  `resolve_phone`, `export_contacts`, `get_chatlist_invite`,
  `inspect_document`. (`download_media` is not read-annotated and is
  already hidden by read-only.)
- With the exclusion form configured for this deployment
  (`read-only-<those 10>`, see render.yaml), the exposed set was verified
  in-process to be **exactly the 60-tool allowlist** — hidden=87,
  excluded=10, survivors=60, set-equal to the allowlist. No server code was
  changed; this is the server's own configuration mechanism
  (`_apply_exposed_tools_mode` in `telegram_mcp/runtime.py`).

## Chat allowlist semantics (code + tests + in-process check)

- `TELEGRAM_ALLOWED_CHAT_IDS` unset/empty parses to `None` = allowlist
  **disabled = unrestricted** (project tests
  `test_parse_allowed_chat_ids_none_and_empty`,
  `test_is_chat_allowed_when_disabled`). An empty value must therefore
  never be used to mean "block all".
- This deployment sets the sentinel value `0` (a marked ID that can never
  exist): parsed set `{0}`, allowlist enabled, and in-process checks showed
  `is_chat_allowed(...)` = False for a user ID, a channel ID, a basic-group
  ID and usernames, with `check_chat_access` returning the restriction
  error. Per-call enforcement lives in the tools' ID validation
  (`CHAT_PARAM_NAMES` gate in `runtime.py`) and list filtering
  (`test_list_chats_filters_out_unallowed_chats`,
  `test_get_chats_filters_dialogs_before_pagination`).
- Account-level tools that take no chat parameter (e.g. `get_me`) are not
  gated by this mechanism. `list_chats`/`get_chats` return filtered
  (under the sentinel: empty) results — see DEPLOY.md for the deliberate,
  temporary discovery procedure used when Ben Or approves his first chats.

## Negative tests (local wrapper, dummy env, no login)

All rejected locally by Muse's enforcing client (exit 2, server never
spawned):

- `send_message` (write) → default-deny, not in ALLOWED_TOOLS.
- `transcribe_voice`, `list_accounts` (blocked side-effect reads) →
  explicit blocklist.
- `get_history` with an unapproved `chat_id` → chat-scope refusal.
- `search_global` with an empty approved-chats list → refused (global
  scope).

## Not yet verified (honest gaps)

- No live `list-tools` against a logged-in server (requires the session
  step); the 60-tool equality above is in-process against the pinned code.
- MTProto egress from Render is **not** assumed — that is exactly what the
  `probe/` service in this repo is for.
- The Docker image was not built locally (no Docker in Muse's VM); the
  ffmpeg removal is verified by code inspection (lazy `shutil.which` check
  in `telegram_mcp/video.py`, friendly error, `view_video` excluded from
  the exposed set) and will be proven by the first Render build.
