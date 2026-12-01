# Deviations from the pinned upstream tree

The server code in this repo is chigwell/telegram-mcp at pinned commit
`238fd1a1427db80ada4019e1da3315c446db83b2` (v3.3.50), security-reviewed on
2026-12-01 (verdict: GO WITH CONDITIONS, read-only only). The standing rule
is: **no changes to reviewed server code**. Everything below is
packaging/configuration around it — no file under `telegram_mcp/`, nor
`main.py`, nor any other upstream source file, is modified.

## 1. Dockerfile — ffmpeg removed (packaging-only)

Upstream's production stage runs `apk add --no-cache ffmpeg` (for
`view_video`). Removed because:

- Ben Or's standing condition for this connector is "no ffmpeg".
- `view_video` is excluded from the exposed tool set (see render.yaml), and
  transcription is off, so nothing we expose can use the binary.
- Safe by code inspection: the binary is looked up lazily at call time
  (`telegram_mcp/video.py` → `shutil.which("ffmpeg"/"ffprobe")` →
  `VideoToolUnavailable` with a friendly message). Nothing at import or
  startup requires it.
- Not build-verified locally (no Docker in Muse's VM); the first Render
  build is the proof. If that build or boot fails for an unexpected reason,
  this line is the first suspect to re-check.

## 2. Files added by Muse (not upstream)

- `render.yaml` — Render Blueprint (main service + MTProto probe).
- `DEPLOY.md` — deployment runbook.
- `RESULTS.md` — pre-deployment verification summary.
- `DEVIATIONS.md` — this file.
- `probe/` — standalone MTProto connectivity probe (own minimal code +
  Telethon; not part of the server).

## 3. Not pushed to GitHub

- `screenshots/*.png` (3 upstream binary images) — the GitHub snapshot-push
  mechanism accepts UTF-8 text only. They are documentation assets, not
  used by the Docker build (which copies only `main.py`, `sanitize.py`,
  `telegram_mcp/` and `requirements.txt`). The local package retains them.
