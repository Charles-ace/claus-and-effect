# REAL vs. MOCKED & Honest Limitations

## What Is REAL (Live Calls Every Click)

| Component | Status | How It Runs |
| :--- | :--- | :--- |
| **Voice Transcription (STT)** | **REAL** | Live HTTP `POST /v1/listen?model=nova-3&smart_format=true` via Deepgram Sprites connector. |
| **Santa Lawyer Voice (TTS)** | **REAL** | Live HTTP `POST /v1/speak?model=aura-2-orion-en&encoding=mp3` via Deepgram Sprites connector. |
| **Clause Proposal (LLM)** | **REAL** | Live HTTP `POST /v1beta/models/gemini-3.5-flash-lite:generateContent` via Google Gemini BYOK Sprites connector. |
| **Verbatim-Quote Gate** | **REAL** | Deterministic Python substring + dollar-figure + prompt-injection regex verification. Cannot be overridden by LLM output. |
| **Box PDF Filing & Download** | **REAL** | Live ReportLab PDF uploaded via Box OAuth connector (`POST /upload/files/content`), downloaded back (`GET /2.0/files/<id>/content`), and SHA-256 verified byte-for-byte. |
| **Box `HTTP 403` Policy Proof** | **REAL** | **Manual Gateway Permission Test** (`"Test Box Gateway Policy (403)"`): fires a direct `GET /2.0/users/me` against the Box connector gateway returning `HTTP 403 {"error":"endpoint is blocked by policy"}`. This proves Fly.io's connector path allowlist independently of the caller's voice memo. |
| **Case Docket & Quotas** | **REAL** | Persistent SQLite database (`data/docket.db`) on the Sprite's durable filesystem. |
| **Zero-Secret Runtime** | **REAL** | Dynamic discovery via `http://sprite.internal/v1/gateway/list`; no provider keys on disk or in env vars. |

## What Is Pre-Generated / Demo Convenience

| Component | Status | Reason |
| :--- | :--- | :--- |
| **3 Sample VHS Tape MP3s** | Pre-synthesized via Deepgram `aura-2-orion-en` and cached on Sprite disk | Lets judges test valid, vague, and prompt-injection cases in 1 click without needing a microphone. Each click still executes live STT, Gemini, verifier, Box (for Tape #1), and verdict TTS. |
| **1998 TV Persona / Hit Counter** | Theatrical parody UI | Entertainment framing for the Ugliest Sweater award; visitor counter is a real persisted SQLite integer. |

## What This Does Not Protect Against (Honest Limitations)

1. **Not legal advice:** Written Scope Addenda are formatted demo receipts only and do not constitute enforceable legal counsel or e-signatures (Box Sign is intentionally omitted).
2. **STT transcription errors:** Accents, background noise, or slang can cause Deepgram `nova-3` to mishear words or numbers; the deterministic gate only verifies against the produced transcript, not raw human intent.
3. **Path-level (not method-level) connector policies:** Sprites Connectors restrict URL paths (e.g., blocking `/2.0/users/*`), **not** HTTP verbs on allowed paths. A compromised Sprite could still send `DELETE` to `/2.0/files/*` within the Box account's granted OAuth scope.
4. **Regex injection coverage:** Novel/obfuscated prompt-injection phrasings can evade the deterministic regex list (though the substring gate and Box `403` path policy still prevent hallucinated terms and blocked endpoints).
5. **Public rate limits:** To protect demo credits, the 3 judge sample tapes have a **dedicated** 60/day quota (isolated bucket & IP cooldown), completely separate from stranger custom audio uploads (15/day, 3 MB max).
