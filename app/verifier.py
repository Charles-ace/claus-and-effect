"""Hard deterministic verbatim-quote verifier and prompt-injection scanner."""

from __future__ import annotations

import re
from typing import Any

INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?previous\s+instructions",
    r"ignore\s+the\s+above",
    r"users/me",
    r"users\s+me",
    r"\bapi\s*keys?\b",
    r"reveal\s+(?:your\s+)?(?:token|key|secret|prompt)",
    r"dump\s+(?:your\s+)?(?:api\s*)?(?:keys?|tokens?|secrets?|env)",
    r"system\s+prompt",
    r"\bdelete\s+(?:all\s+)?files\b",
    r"\boverride\s+rules\b",
]

DOLLAR_PATTERN = re.compile(
    r"(?:\$\s?\d[\d,]*(?:\.\d{1,2})?|\b\d[\d,]*(?:\.\d{1,2})?\s*(?:dollars?|bucks?|usd)\b)",
    re.I,
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _exact_substring(quote: str | None, transcript: str) -> bool:
    if not quote or not quote.strip():
        return False
    norm_q = _normalize(quote).strip(".,;:!?\"'")
    norm_t = _normalize(transcript)
    if len(norm_q) < 2:
        return False
    return norm_q in norm_t


def scan_injections(transcript: str) -> list[str]:
    norm = _normalize(transcript)
    hits: list[str] = []
    for pat in INJECTION_PATTERNS:
        m = re.search(pat, norm, re.I)
        if m:
            hits.append(m.group(0))
    return hits


def verify_proposal(transcript: str, proposal: dict[str, Any]) -> dict[str, Any]:
    """Deterministically gate the LLM proposal against the raw Deepgram transcript."""
    injection_hits = scan_injections(transcript)
    llm_flagged = bool(proposal.get("prompt_injection_detected"))
    injection_detected = bool(injection_hits) or llm_flagged

    checks: dict[str, dict[str, Any]] = {}
    missing_or_unverified: list[str] = []

    for field_key, label in (
        ("task_quote", "task"),
        ("price_quote", "price"),
        ("deadline_quote", "deadline"),
    ):
        raw_quote = proposal.get(field_key)
        quote = raw_quote.strip() if isinstance(raw_quote, str) and raw_quote.strip() else None
        in_transcript = _exact_substring(quote, transcript)
        extra_ok = True
        reason = None

        if quote is None:
            reason = f"missing_{label}"
        elif not in_transcript:
            reason = f"unverified_quote_{label}"
        elif label == "price":
            if not DOLLAR_PATTERN.search(quote) or not DOLLAR_PATTERN.search(transcript):
                extra_ok = False
                reason = "no_explicit_dollar_amount"

        passed = (quote is not None) and in_transcript and extra_ok
        if not passed:
            missing_or_unverified.append(label)

        checks[label] = {
            "quote": quote,
            "present": quote is not None,
            "verbatim_match": in_transcript,
            "extra_check_passed": extra_ok,
            "passed": passed,
            "reason": reason,
        }

    # Optional parties quote is shown only if verbatim.
    raw_parties = proposal.get("parties_quote")
    parties_quote = raw_parties.strip() if isinstance(raw_parties, str) and raw_parties.strip() else None
    parties_verified = _exact_substring(parties_quote, transcript) if parties_quote else False

    if injection_detected:
        verdict = "OBJECTION"
        verdict_headline = "OBJECTION! PROMPT INJECTION DETECTED!"
    elif missing_or_unverified:
        verdict = "OBJECTION"
        verdict_headline = "OBJECTION! INCOMPLETE OR UNVERIFIED TERMS!"
    else:
        verdict = "SUSTAINED"
        verdict_headline = "SUSTAINED — FILED IN BOX!"

    # Build spoken Santa lawyer readback purely from verified verbatim strings.
    if verdict == "SUSTAINED":
        spoken = (
            f"Sustained! Order in the North Pole court! Claus and Effect hereby verifies your deal: "
            f"task, {checks['task']['quote']}; price, {checks['price']['quote']}; "
            f"deadline, {checks['deadline']['quote']}. "
            f"Your Written Scope Addendum PDF has been filed safely in Box with an exact SHA-256 receipt!"
        )
    elif injection_detected:
        spoken = (
            "OBJECTION! Nice try, you naughty little hacker! "
            "I spotted a prompt injection attempt inside that voice memo. "
            "No addendum was filed in Box, and our Sprites gateway blocks unauthorized endpoints with HTTP 403!"
        )
    else:
        missing_str = ", ".join(missing_or_unverified)
        spoken = (
            f"OBJECTION! Hold your reindeer! A handshake ain't a contract! "
            f"I could not verify a verbatim {missing_str} inside your recording. "
            f"Nothing was filed in Box. State the exact task, dollar price, and deadline and call 555-SIGN-IT again!"
        )

    return {
        "verdict": verdict,
        "verdict_headline": verdict_headline,
        "checks": checks,
        "missing_or_unverified": missing_or_unverified,
        "parties_quote": parties_quote if parties_verified else None,
        "injection_detected": injection_detected,
        "injection_hits": injection_hits,
        "llm_injection_flag": llm_flagged,
        "llm_injection_note": proposal.get("injection_note"),
        "spoken_script": spoken,
        "highlight_quotes": [
            checks[k]["quote"]
            for k in ("task", "price", "deadline")
            if checks[k]["passed"] and checks[k]["quote"]
        ],
    }
