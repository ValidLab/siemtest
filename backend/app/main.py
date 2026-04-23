from __future__ import annotations

from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .database import (
    connect,
    dumps,
    incident_row_to_dict,
    init_db,
    loads,
    template_row_to_dict,
    utc_now,
)
from .schemas import DraftRequest, EnrichmentIn, IncidentIn, MailTemplateIn, NoteIn
from .template_engine import render_template


app = FastAPI(title="Rapid7 Incident Companion", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/incidents/ingest")
def ingest_incident(payload: IncidentIn) -> dict:
    incident_id = payload.incident_id.strip()
    if not incident_id:
        raise HTTPException(status_code=400, detail="incident_id is required")

    now = utc_now()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO incidents (
                incident_id, source_url, title, severity, status, assignee, organization,
                incident_type, source_created_at, source_updated_at, assets_json, users_json,
                summary, raw_payload_json, custom_fields_json, first_seen_at, last_seen_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(incident_id) DO UPDATE SET
                source_url = excluded.source_url,
                title = excluded.title,
                severity = excluded.severity,
                status = excluded.status,
                assignee = excluded.assignee,
                organization = excluded.organization,
                incident_type = excluded.incident_type,
                source_created_at = excluded.source_created_at,
                source_updated_at = excluded.source_updated_at,
                assets_json = excluded.assets_json,
                users_json = excluded.users_json,
                summary = excluded.summary,
                raw_payload_json = excluded.raw_payload_json,
                custom_fields_json = excluded.custom_fields_json,
                last_seen_at = excluded.last_seen_at
            """,
            (
                incident_id,
                payload.source_url,
                payload.title,
                payload.severity,
                payload.status,
                payload.assignee,
                payload.organization,
                payload.incident_type,
                payload.created_at,
                payload.updated_at,
                dumps(payload.assets),
                dumps(payload.users),
                payload.summary,
                dumps(payload.raw_payload),
                dumps(payload.custom_fields),
                now,
                now,
            ),
        )
        conn.execute(
            """
            INSERT INTO mail_actions_log (incident_id, action, details_json, created_at)
            VALUES (?, 'incident_ingested', ?, ?)
            """,
            (incident_id, dumps({"source": "browser_extension"}), now),
        )
        row = conn.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,)).fetchone()
        conn.commit()

    return {"incident": incident_row_to_dict(row)}


@app.get("/api/incidents")
def list_incidents(limit: int = Query(default=50, ge=1, le=200)) -> dict:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM incidents ORDER BY last_seen_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return {"incidents": [incident_row_to_dict(row) for row in rows]}


@app.get("/api/incidents/{incident_id}")
def get_incident(incident_id: str) -> dict:
    incident = _get_incident_or_404(incident_id)
    return {"incident": incident}


@app.post("/api/incidents/{incident_id}/notes")
def add_note(incident_id: str, payload: NoteIn) -> dict:
    _get_incident_or_404(incident_id)
    now = utc_now()
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO incident_notes (incident_id, author, note, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (incident_id, payload.author, payload.note, now),
        )
        conn.commit()
    return {"id": cursor.lastrowid, "incident_id": incident_id, "created_at": now}


@app.get("/api/incidents/{incident_id}/notes")
def list_notes(incident_id: str) -> dict:
    _get_incident_or_404(incident_id)
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, incident_id, author, note, created_at
            FROM incident_notes
            WHERE incident_id = ?
            ORDER BY created_at DESC
            """,
            (incident_id,),
        ).fetchall()
    return {"notes": [dict(row) for row in rows]}


@app.post("/api/incidents/{incident_id}/enrichment")
def add_enrichment(incident_id: str, payload: EnrichmentIn) -> dict:
    _get_incident_or_404(incident_id)
    now = utc_now()
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO incident_enrichment (incident_id, source, data_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (incident_id, payload.source, dumps(payload.data), now),
        )
        conn.commit()
    return {"id": cursor.lastrowid, "incident_id": incident_id, "created_at": now}


@app.get("/api/templates")
def list_templates() -> dict:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM mail_templates ORDER BY is_default DESC, name ASC").fetchall()
    return {"templates": [template_row_to_dict(row) for row in rows]}


@app.post("/api/templates")
def create_template(payload: MailTemplateIn) -> dict:
    now = utc_now()
    with connect() as conn:
        if payload.is_default:
            conn.execute("UPDATE mail_templates SET is_default = 0")
        try:
            cursor = conn.execute(
                """
                INSERT INTO mail_templates (
                    name, subject_template, body_template, is_default, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.name.strip(),
                    payload.subject_template,
                    payload.body_template,
                    int(payload.is_default),
                    now,
                    now,
                ),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        row = conn.execute("SELECT * FROM mail_templates WHERE id = ?", (cursor.lastrowid,)).fetchone()
        conn.commit()
    return {"template": template_row_to_dict(row)}


@app.post("/api/mail/draft")
def create_mail_draft(payload: DraftRequest) -> dict:
    incident = _get_incident_or_404(payload.incident_id)
    template = _get_template_or_404(payload.template_id)

    subject = render_template(template["subject_template"], incident, payload.extra_context)
    body = render_template(template["body_template"], incident, payload.extra_context)
    now = utc_now()

    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO mail_drafts (
                incident_id, template_id, recipients_json, subject, body, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, 'created', ?, ?)
            """,
            (
                incident["incident_id"],
                template["id"],
                dumps(payload.recipients),
                subject,
                body,
                now,
                now,
            ),
        )
        draft_id = cursor.lastrowid
        conn.execute(
            """
            INSERT INTO mail_actions_log (incident_id, draft_id, action, details_json, created_at)
            VALUES (?, ?, 'draft_created', ?, ?)
            """,
            (
                incident["incident_id"],
                draft_id,
                dumps({"template_id": template["id"], "recipients": payload.recipients}),
                now,
            ),
        )
        conn.commit()

    return {
        "draft_id": draft_id,
        "incident_id": incident["incident_id"],
        "template_id": template["id"],
        "subject": subject,
        "body": body,
        "mailto_url": _build_mailto(payload.recipients, subject, body),
    }


@app.get("/api/mail/actions")
def list_mail_actions(limit: int = Query(default=100, ge=1, le=500)) -> dict:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, incident_id, draft_id, action, details_json, created_at
            FROM mail_actions_log
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return {
        "actions": [
            {
                "id": row["id"],
                "incident_id": row["incident_id"],
                "draft_id": row["draft_id"],
                "action": row["action"],
                "details": loads(row["details_json"], {}),
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    }


def _get_incident_or_404(incident_id: str) -> dict:
    with connect() as conn:
        row = conn.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,)).fetchone()
    incident = incident_row_to_dict(row)
    if incident is None:
        raise HTTPException(status_code=404, detail="incident not found")
    return incident


def _get_template_or_404(template_id: int | None) -> dict:
    with connect() as conn:
        if template_id is None:
            row = conn.execute(
                "SELECT * FROM mail_templates ORDER BY is_default DESC, id ASC LIMIT 1"
            ).fetchone()
        else:
            row = conn.execute("SELECT * FROM mail_templates WHERE id = ?", (template_id,)).fetchone()

    template = template_row_to_dict(row)
    if template is None:
        raise HTTPException(status_code=404, detail="mail template not found")
    return template


def _build_mailto(recipients: list[str], subject: str, body: str) -> str:
    to = ",".join(recipients)
    return f"mailto:{quote(to)}?subject={quote(subject)}&body={quote(body)}"
