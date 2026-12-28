"""Durable SQLite docket store, hit counter, and public abuse rate limiter."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATA_DIR = Path(os.environ.get("CLAUS_DATA_DIR", "/home/sprite/claus-and-effect/data"))
DB_PATH = DATA_DIR / "docket.db"
SAMPLE_DAILY_LIMIT = 60
CUSTOM_DAILY_LIMIT = 15
IP_COOLDOWN_SECONDS = 10


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class DocketStore:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS cases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    docket_no TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    source_kind TEXT NOT NULL,
                    source_label TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    transcript TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    payload_json TEXT NOT NULL,
                    box_file_id TEXT,
                    pdf_sha256 TEXT,
                    audio_path TEXT,
                    pdf_path TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rate_limits (
                    bucket TEXT PRIMARY KEY,
                    count INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ip_hits (
                    ip TEXT PRIMARY KEY,
                    last_ts REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    val TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "INSERT OR IGNORE INTO meta (key, val) VALUES ('visitor_hits', '0')"
            )

    def bump_hit(self) -> int:
        with self._conn() as conn:
            conn.execute("UPDATE meta SET val = CAST(CAST(val AS INTEGER) + 1 AS TEXT) WHERE key = 'visitor_hits'")
            row = conn.execute("SELECT val FROM meta WHERE key = 'visitor_hits'").fetchone()
            return int(row["val"]) if row else 1

    def get_quotas(self) -> dict[str, Any]:
        day = _today_utc()
        with self._conn() as conn:
            s_row = conn.execute("SELECT count FROM rate_limits WHERE bucket = ?", (f"sample:{day}",)).fetchone()
            c_row = conn.execute("SELECT count FROM rate_limits WHERE bucket = ?", (f"custom:{day}",)).fetchone()
            case_count = conn.execute("SELECT COUNT(*) AS n FROM cases").fetchone()["n"]
            hit_row = conn.execute("SELECT val FROM meta WHERE key = 'visitor_hits'").fetchone()
        s_used = int(s_row["count"]) if s_row else 0
        c_used = int(c_row["count"]) if c_row else 0
        return {
            "date_utc": day,
            "sample_used": s_used,
            "sample_limit": SAMPLE_DAILY_LIMIT,
            "sample_remaining": max(0, SAMPLE_DAILY_LIMIT - s_used),
            "custom_used": c_used,
            "custom_limit": CUSTOM_DAILY_LIMIT,
            "custom_remaining": max(0, CUSTOM_DAILY_LIMIT - c_used),
            "total_cases": int(case_count),
            "visitor_hits": int(hit_row["val"]) if hit_row else 0,
        }

    def check_and_consume(self, kind: str, client_ip: str, bypass_cooldown: bool = False) -> tuple[bool, str | None]:
        day = _today_utc()
        limit = CUSTOM_DAILY_LIMIT if kind == "custom" else SAMPLE_DAILY_LIMIT
        bucket = f"{kind}:{day}"
        now = time.time()

        ip_key = f"{kind}:{client_ip}"
        with self._conn() as conn:
            if not bypass_cooldown and client_ip not in ("127.0.0.1", "::1", "localhost"):
                ip_row = conn.execute("SELECT last_ts FROM ip_hits WHERE ip = ?", (ip_key,)).fetchone()
                if ip_row and (now - float(ip_row["last_ts"])) < IP_COOLDOWN_SECONDS:
                    wait_s = int(IP_COOLDOWN_SECONDS - (now - float(ip_row["last_ts"]))) + 1
                    return False, f"NORTH POLE SWITCHBOARD BUSY! Please wait {wait_s}s before calling again."

            r = conn.execute("SELECT count FROM rate_limits WHERE bucket = ?", (bucket,)).fetchone()
            used = int(r["count"]) if r else 0
            if used >= limit:
                return False, f"NORTH POLE SWITCHBOARD BUSY! Daily {kind} quota ({limit}/day) reached."

            conn.execute(
                "INSERT INTO rate_limits (bucket, count) VALUES (?, 1) ON CONFLICT(bucket) DO UPDATE SET count = count + 1",
                (bucket,),
            )
            conn.execute(
                "INSERT INTO ip_hits (ip, last_ts) VALUES (?, ?) ON CONFLICT(ip) DO UPDATE SET last_ts = excluded.last_ts",
                (ip_key, now),
            )
        return True, None

    def next_docket_no(self) -> str:
        with self._conn() as conn:
            row = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM cases").fetchone()
            return f"{int(row['n']):04d}"

    def save_case(self, record: dict[str, Any], audio_path: str | None, pdf_path: str | None) -> dict[str, Any]:
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO cases (
                    docket_no, created_at, source_kind, source_label, verdict,
                    transcript, confidence, payload_json, box_file_id, pdf_sha256,
                    audio_path, pdf_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["docket_no"],
                    record["created_at"],
                    record["source_kind"],
                    record["source_label"],
                    record["verdict"],
                    record["transcript"],
                    float(record["confidence"]),
                    json.dumps(record),
                    record.get("box", {}).get("file_id") if record.get("box") else None,
                    record.get("box", {}).get("upload_sha256") if record.get("box") else None,
                    audio_path,
                    pdf_path,
                ),
            )
            record["id"] = int(cur.lastrowid)
        return record

    def get_case(self, case_id: int) -> tuple[dict[str, Any], str | None, str | None] | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not row:
            return None
        data = json.loads(row["payload_json"])
        data["id"] = int(row["id"])
        return data, row["audio_path"], row["pdf_path"]

    def list_recent(self, limit: int = 12) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, docket_no, created_at, source_label, verdict, box_file_id, pdf_sha256 FROM cases ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
