from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = ROOT_DIR / "data" / "companion.sqlite3"
DB_PATH = Path(os.getenv("R7_COMPANION_DB", str(DEFAULT_DB_PATH)))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dumps(value: Any) -> str:
    return json.dumps(value if value is not None else {}, ensure_ascii=False)


def loads(value: str | None, fallback: Any = None) -> Any:
    if value in (None, ""):
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                source_url TEXT,
                title TEXT,
                severity TEXT,
                status TEXT,
                assignee TEXT,
                organization TEXT,
                incident_type TEXT,
                source_created_at TEXT,
                source_updated_at TEXT,
                assets_json TEXT NOT NULL DEFAULT '[]',
                users_json TEXT NOT NULL DEFAULT '[]',
                summary TEXT,
                raw_payload_json TEXT NOT NULL DEFAULT '{}',
                custom_fields_json TEXT NOT NULL DEFAULT '{}',
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mail_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                subject_template TEXT NOT NULL,
                body_template TEXT NOT NULL,
                is_default INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mail_drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                template_id INTEGER,
                recipients_json TEXT NOT NULL DEFAULT '[]',
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'created',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(incident_id),
                FOREIGN KEY (template_id) REFERENCES mail_templates(id)
            );

            CREATE TABLE IF NOT EXISTS mail_actions_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                draft_id INTEGER,
                action TEXT NOT NULL,
                details_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(incident_id),
                FOREIGN KEY (draft_id) REFERENCES mail_drafts(id)
            );

            CREATE TABLE IF NOT EXISTS incident_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                author TEXT,
                note TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(incident_id)
            );

            CREATE TABLE IF NOT EXISTS incident_enrichment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                source TEXT NOT NULL,
                data_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(incident_id)
            );
            """
        )

        count = conn.execute("SELECT COUNT(*) AS count FROM mail_templates").fetchone()["count"]
        if count == 0:
            now = utc_now()
            conn.execute(
                """
                INSERT INTO mail_templates (
                    name, subject_template, body_template, is_default, created_at, updated_at
                )
                VALUES (?, ?, ?, 1, ?, ?)
                """,
                (
                    "default_vulnerability_notification",
                    "[SOC] Incident {incident_id}: {title}",
                    (
                        "Здравствуйте.\n\n"
                        "По инциденту {incident_id} требуется проверка.\n\n"
                        "Организация: {organization}\n"
                        "Тип: {incident_type}\n"
                        "Критичность: {severity}\n"
                        "Статус: {status}\n"
                        "Активы: {assets}\n"
                        "Пользователи: {users}\n\n"
                        "Краткое описание:\n{summary}\n\n"
                        "Ссылка на карточку:\n{source_url}\n\n"
                        "Просьба проверить информацию и сообщить результат."
                    ),
                    now,
                    now,
                ),
            )
        conn.commit()


def incident_row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None

    return {
        "incident_id": row["incident_id"],
        "source_url": row["source_url"],
        "title": row["title"],
        "severity": row["severity"],
        "status": row["status"],
        "assignee": row["assignee"],
        "organization": row["organization"],
        "incident_type": row["incident_type"],
        "created_at": row["source_created_at"],
        "updated_at": row["source_updated_at"],
        "assets": loads(row["assets_json"], []),
        "users": loads(row["users_json"], []),
        "summary": row["summary"],
        "raw_payload": loads(row["raw_payload_json"], {}),
        "custom_fields": loads(row["custom_fields_json"], {}),
        "first_seen_at": row["first_seen_at"],
        "last_seen_at": row["last_seen_at"],
    }


def template_row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None

    return {
        "id": row["id"],
        "name": row["name"],
        "subject_template": row["subject_template"],
        "body_template": row["body_template"],
        "is_default": bool(row["is_default"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
