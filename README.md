# Claus & Effect, Attorneys at Law

> A tacky 1998 late-night TV contract lawyer running on a hardware-isolated Fly.io Sprite 2 that turns handshake voice memos into verbatim-verified Box PDF addenda — screaming **OBJECTION!** whenever a term is missing or a prompt injection tries to hijack the agent.

**Live Public Demo:** https://claus-and-effect-caoci.sprites.app *(no login required — wakes automatically from Sprites 2 sleep)*

---

## Why This Needs Fly.io Sprites 2 + Zero-Secret Connectors

1. **Zero provider secrets inside the Sprite:** `box`, `deepgram`, and `gemini` gateway URLs are discovered dynamically at runtime from `http://sprite.internal/v1/gateway/list`. Neither the filesystem nor environment variables hold any API key or OAuth token.
2. **Host-enforced Box path policy:** The Box OAuth connector restricts `allowed_endpoints` strictly to `/2.0/files/*`, `/2.0/folders`, `/2.0/folders/*`, and `/upload/files/*`, and explicitly blocks `/2.0/users/*` and `/2.0/collaborations/*`. Even when a voice memo contains a prompt injection attack, `GET /2.0/users/me` fails with `HTTP 403 {"error":"endpoint is blocked by policy"}`.
3. **Hard deterministic verbatim-quote gate:** Gemini proposes JSON quotes only. Plain Python verifies every non-null `task_quote`, `price_quote`, and `deadline_quote` appears **verbatim as an exact substring** inside the Deepgram `nova-3` transcript (plus numeric dollar validation and prompt-injection regex scanning). Missing or hallucinated clauses never reach Box.

```mermaid
flowchart LR
  U["Browser (1998 TV UI)"] --> S["Fly.io Sprite 2: claus-and-effect"]
  S -->|"http://sprite.internal/v1/gateway"| DG["Deepgram Connector (nova-3 STT + aura-2-orion-en TTS)"]
  S -->|"http://sprite.internal/v1/gateway"| GM["Google Gemini Connector (gemini-3.5-flash-lite BYOK)"]
  S --> V["Deterministic Verbatim-Quote Gate (Python)"]
  V -->|"SUSTAINED"| BX["Box OAuth Connector (SHA-256 Verified PDF)"]
  V -->|"OBJECTION! / Injection"| P403["Manual Gateway Permission Test:<br/>GET /2.0/users/me -> HTTP 403"]
```

## Connectors Used
- **Box (`OAuth`, `root_readwrite`)** — Dedicated `Claus & Effect Addenda` folder, multipart PDF upload + byte-for-byte SHA-256 download verification + inline judge PDF proxy.
- **Deepgram (`API key · BYOK`)** — `POST /v1/listen?model=nova-3&smart_format=true` (STT) and `POST /v1/speak?model=aura-2-orion-en&encoding=mp3` (TTS).
- **Google Gemini (`API key · BYOK`)** — `POST /v1beta/models/gemini-3.5-flash-lite:generateContent` (structured JSON clause proposal).

## One-Command Live Verification
```bash
chmod +x scripts/verify.sh
./scripts/verify.sh https://claus-and-effect-caoci.sprites.app
```

## Run Locally / Inside a Sprite
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8080
```

## Disclaimer
Attorney advertising parody — **not legal advice**. Built from scratch for Fly.io Hack-mas 2026 under the MIT License.
