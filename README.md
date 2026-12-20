# Sandbox — your taste, as an API

User-owned memory/playbook for any agentic AI. Zero operated UI: hotkeys,
voice phrases, defaults, receipts. Everyone else stores what you said;
Sandbox stores what you **did** — six action layers: giving, doing, reacting,
correcting, living, delegating.

Local-first MVP v1. Python 3.10+ stdlib only. No paid services, no secrets in code.

## Run (one step)

**Windows, no extracting, no git:** save
[`update-and-run.bat`](https://raw.githubusercontent.com/varunsrinivas2904-dev/sandbox-memory/main/update-and-run.bat)
once (right-click → Save link as), then double-click it forever. It downloads
the latest main from GitHub, extracts over itself preserving your local
`sandbox.db`, and runs the demo + The Calls. `start-sandbox.bat` just runs
without updating.

Everywhere else:

```bash
cd sandbox-memory && python3 demo.py
```

Human output by default; add `--json` to demo/CLI for machine output.

Server + CLI:

```bash
python3 -m sandbox.cli seed
python3 -m sandbox.cli agent Codex giving,doing,correcting 7   # narrow key, read-only, 7 days
python3 -m sandbox.cli serve                                    # http://127.0.0.1:3077 REST + POST /mcp
python3 -m sandbox.cli calls
python3 -m sandbox.cli say "Sandbox, freeze money"
python3 -m sandbox.cli hotkeys   # optional: pip install pynput (free)
python3 -m unittest discover -s tests -v
```

## API (REST mirrors MCP tool names)

`POST /memory/search` · `/memory/add` · `/playbook/get` · `/preference/predict`
`/receipt/required` · `/scope/request` · `/freeze` · `/why` · `/forget`
`/calls/today` · `/voice` · `/consolidate` · `/audit/export`
MCP: `POST /mcp` JSON-RPC `initialize`, `tools/list`, `tools/call`.
Auth: `X-Sandbox-Key: sbx_...` (hashed at rest, shown once).

## Security model

- **Narrow by default:** new agent = 1 layer, read-only, 7 days. More scope =
  request → user yes/no → silence lapses. Revoke anytime.
- **Receipts contract:** every memory use returns `Used: ...` footer;
  receipt-less calls flagged, 3 violations = throttled.
- **Canary facts:** each agent sees a unique fake memory; if it appears
  outside, leak source is identified.
- **Anomaly stops:** sensitive-layer access / read spike blocked first, pinged second.
- **Freeze:** global or per layer (`freeze money`); agents get empty, not errors.
- **Rewind:** undo agent writes from last 24h. **Audit export:** everything, anytime.
- Localhost only, SQLite file you own. Delete the file = delete the playbook.

## Architecture

```
capture (voice/CLI/API/events) -> SQLite memories+events (6 layers)
  -> consolidation (dedupe, contradiction latest-wins, promote repeats, decay)
  -> preference.predict (taste scoring + reasons + hit-rate)
  -> scoped API/MCP (receipts, canary, anomaly, freeze)
  -> The Calls 07:30 (choose / person / decision, silence <70%)
```
Embeddings: lightweight TF cosine (stdlib). Swap in pgvector/real embeddings later.

## Limits (honest)

- Keyword-vector search, not semantic embeddings; no LLM extraction yet.
- No encryption at rest beyond OS/file perms; keys hashed, DB plaintext.
- Hotkeys need optional pynput + OS permission; voice is text parser (feed it
  Whisper/Wispr transcripts), no mic capture built in.
- Single user, single machine; no sync, no mobile/watch clients yet.
- Consolidation is rule-based; contradiction detection is token-overlap.

## Next

Real embeddings + LLM extraction, Tauri desktop agent (hotkeys/capture),
browser extension, connectors (Gmail/Calendar/Figma), morning voice note,
encryption at rest, multi-device sync with scoped keys.

## Ship / push (GitHub)

Repo: `varunsrinivas2904-dev/sandbox-memory` (create empty, no README, on GitHub).
Token: fine-grained PAT scoped to ONLY that repo, Contents read/write +
Metadata read-only. Connect it through Muse's secure credential flow
(never paste a token in chat), then:

```bash
python3 scripts/push_github.py "v0.1.0 initial ship"
```

Later additions: commit locally, re-run the same script with the new message.
It fast-forwards main via the Git Data API (no force after bootstrap).
See CONTRIBUTING.md for the iteration loop. Version: see VERSION / CHANGELOG.
License: MIT.
