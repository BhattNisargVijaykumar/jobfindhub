from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from cryptography.fernet import Fernet, InvalidToken

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "jobs.db"
KEY_PATH = BASE_DIR / ".secret.key"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_fernet() -> Fernet:
    if KEY_PATH.exists():
        key = KEY_PATH.read_bytes().strip()
    else:
        key = Fernet.generate_key()
        KEY_PATH.write_bytes(key)
    return Fernet(key)


def encrypt_secret(value: str | None) -> str:
    if not value:
        return ""
    return _get_fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(token: str | None) -> str:
    if not token:
        return ""
    try:
        return _get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return ""


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 4:
        return "••••"
    return f"{value[:2]}{'•' * min(8, len(value) - 4)}{value[-2:]}"


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS portals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                slug TEXT NOT NULL UNIQUE,
                adapter_type TEXT NOT NULL,
                base_url TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1,
                username_enc TEXT NOT NULL DEFAULT '',
                password_enc TEXT NOT NULL DEFAULT '',
                session_token_enc TEXT NOT NULL DEFAULT '',
                search_query TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                extra_config TEXT NOT NULL DEFAULT '{}',
                last_sync_at TEXT NOT NULL DEFAULT '',
                last_sync_status TEXT NOT NULL DEFAULT 'never',
                last_sync_message TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                portal_id INTEGER NOT NULL,
                external_id TEXT NOT NULL,
                title TEXT NOT NULL,
                company TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                job_type TEXT NOT NULL DEFAULT '',
                salary TEXT NOT NULL DEFAULT '',
                is_remote INTEGER NOT NULL DEFAULT 0,
                url TEXT NOT NULL DEFAULT '',
                apply_url TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '[]',
                posted_at TEXT NOT NULL DEFAULT '',
                fetched_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',
                applied_at TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                UNIQUE(portal_id, external_id),
                FOREIGN KEY(portal_id) REFERENCES portals(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                full_name TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT '',
                phone TEXT NOT NULL DEFAULT '',
                linkedin_url TEXT NOT NULL DEFAULT '',
                portfolio_url TEXT NOT NULL DEFAULT '',
                skills TEXT NOT NULL DEFAULT '',
                cover_letter_template TEXT NOT NULL DEFAULT '',
                default_keywords TEXT NOT NULL DEFAULT 'python',
                updated_at TEXT NOT NULL
            );
            """
        )

        # Ensure default profile row exists
        cur = conn.execute("SELECT id FROM profile WHERE id = 1")
        if cur.fetchone() is None:
            conn.execute(
                """
                INSERT INTO profile (id, default_keywords, cover_letter_template, updated_at)
                VALUES (1, ?, ?, ?)
                """,
                (
                    "python, backend, fullstack",
                    "Hi Hiring Team,\n\nI am excited to apply for the {{title}} role at {{company}}. "
                    "With strong experience in {{skills}}, I would love to contribute to your team.\n\n"
                    "Best regards,\n{{full_name}}",
                    _utc_now(),
                ),
            )

        # Seed default portals if missing (by slug)
        now = _utc_now()
        defaults = [
            (
                "Himalayas",
                "himalayas",
                "himalayas",
                "https://himalayas.app/jobs/api",
                1,
                "python",
                "Remote",
                json.dumps({"limit": 30}),
            ),
            (
                "Remotive",
                "remotive",
                "remotive",
                "https://remotive.com/api/remote-jobs",
                1,
                "python",
                "Remote",
                json.dumps({"limit": 30}),
            ),
            (
                "Arbeitnow",
                "arbeitnow",
                "arbeitnow",
                "https://www.arbeitnow.com/api/job-board-api",
                1,
                "python",
                "",
                json.dumps({"limit": 30}),
            ),
            (
                "LinkedIn",
                "linkedin",
                "linkedin",
                "https://www.linkedin.com/jobs/search",
                1,
                "python developer",
                "Remote",
                json.dumps({"limit": 25, "use_public_guest_search": True}),
            ),
            (
                "Upwork",
                "upwork",
                "upwork",
                "https://www.upwork.com/nx/search/jobs/",
                0,
                "python",
                "Remote",
                json.dumps({"limit": 25, "rss_url": ""}),
            ),
            (
                "Fiverr",
                "fiverr",
                "fiverr",
                "https://www.fiverr.com/",
                0,
                "python",
                "Remote",
                json.dumps({"limit": 25}),
            ),
            (
                "Y Combinator",
                "ycombinator",
                "ycombinator",
                "https://www.workatastartup.com/jobs",
                1,
                "python",
                "Remote",
                json.dumps({"limit": 25}),
            ),
            (
                "Jobright.ai",
                "jobright",
                "jobright",
                "https://jobright.ai/",
                0,
                "python",
                "Remote",
                json.dumps({"limit": 25}),
            ),
            (
                "Foundit",
                "foundit",
                "foundit",
                "https://www.foundit.in/",
                0,
                "python",
                "",
                json.dumps({"limit": 25}),
            ),
            (
                "KlickApply",
                "klickapply",
                "klickapply",
                "https://klickapply.com/",
                0,
                "python",
                "Remote",
                json.dumps({"limit": 25}),
            ),
            (
                "Instahyre",
                "instahyre",
                "instahyre",
                "https://www.instahyre.com/",
                0,
                "python",
                "",
                json.dumps({"limit": 25}),
            ),
            (
                "Wellfound",
                "wellfound",
                "wellfound",
                "https://wellfound.com/jobs",
                0,
                "python",
                "Remote",
                json.dumps({"limit": 25}),
            ),
            (
                "HiringCafe",
                "hiringcafe",
                "hiringcafe",
                "https://hiring.cafe/",
                1,
                "python",
                "Remote",
                json.dumps({"limit": 25}),
            ),
        ]
        for name, slug, adapter_type, base_url, enabled, query, loc, extra in defaults:
            conn.execute(
                """
                INSERT OR IGNORE INTO portals (
                    name, slug, adapter_type, base_url, enabled,
                    search_query, location, extra_config, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (name, slug, adapter_type, base_url, enabled, query, loc, extra, now),
            )


def _portal_row_to_dict(row: sqlite3.Row, include_secrets: bool = False) -> dict[str, Any]:
    username = decrypt_secret(row["username_enc"])
    password = decrypt_secret(row["password_enc"])
    token = decrypt_secret(row["session_token_enc"])
    try:
        extra = json.loads(row["extra_config"] or "{}")
    except json.JSONDecodeError:
        extra = {}

    data: dict[str, Any] = {
        "id": row["id"],
        "name": row["name"],
        "slug": row["slug"],
        "adapter_type": row["adapter_type"],
        "base_url": row["base_url"],
        "enabled": bool(row["enabled"]),
        "has_credentials": bool(username or password or token),
        "username_masked": mask_secret(username),
        "password_set": bool(password),
        "session_token_set": bool(token),
        "search_query": row["search_query"],
        "location": row["location"],
        "extra_config": extra,
        "last_sync_at": row["last_sync_at"],
        "last_sync_status": row["last_sync_status"],
        "last_sync_message": row["last_sync_message"],
        "created_at": row["created_at"],
    }
    if include_secrets:
        data["username"] = username
        data["password"] = password
        data["session_token"] = token
    return data


def list_portals(include_secrets: bool = False) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM portals ORDER BY id ASC").fetchall()
        return [_portal_row_to_dict(r, include_secrets=include_secrets) for r in rows]


def get_portal(portal_id: int, include_secrets: bool = False) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM portals WHERE id = ?", (portal_id,)).fetchone()
        if not row:
            return None
        return _portal_row_to_dict(row, include_secrets=include_secrets)


def create_portal(payload: dict[str, Any]) -> dict[str, Any]:
    now = _utc_now()
    name = payload["name"].strip()
    slug = payload.get("slug") or "".join(
        c if c.isalnum() else "-" for c in name.lower()
    ).strip("-")
    if not slug:
        slug = f"portal-{int(datetime.now().timestamp())}"

    with get_conn() as conn:
        # Ensure unique slug
        existing = conn.execute("SELECT id FROM portals WHERE slug = ?", (slug,)).fetchone()
        if existing:
            slug = f"{slug}-{int(datetime.now().timestamp())}"

        cur = conn.execute(
            """
            INSERT INTO portals (
                name, slug, adapter_type, base_url, enabled,
                username_enc, password_enc, session_token_enc,
                search_query, location, extra_config, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                slug,
                payload["adapter_type"],
                payload.get("base_url", "").strip(),
                1 if payload.get("enabled", True) else 0,
                encrypt_secret(payload.get("username", "")),
                encrypt_secret(payload.get("password", "")),
                encrypt_secret(payload.get("session_token", "")),
                payload.get("search_query", "").strip(),
                payload.get("location", "").strip(),
                json.dumps(payload.get("extra_config") or {}),
                now,
            ),
        )
        portal_id = cur.lastrowid
    return get_portal(int(portal_id))  # type: ignore[return-value]


def update_portal(portal_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM portals WHERE id = ?", (portal_id,)).fetchone()
        if not row:
            return None

        username_enc = (
            encrypt_secret(payload["username"])
            if "username" in payload and payload["username"] is not None
            else row["username_enc"]
        )
        password_enc = (
            encrypt_secret(payload["password"])
            if "password" in payload and payload["password"] != ""
            else row["password_enc"]
        )
        token_enc = (
            encrypt_secret(payload["session_token"])
            if "session_token" in payload and payload["session_token"] != ""
            else row["session_token_enc"]
        )

        # Allow explicit clearing of credentials
        if payload.get("clear_credentials"):
            username_enc = ""
            password_enc = ""
            token_enc = ""

        extra_cfg = (
            json.dumps(payload["extra_config"])
            if "extra_config" in payload and payload["extra_config"] is not None
            else row["extra_config"]
        )

        conn.execute(
            """
            UPDATE portals SET
                name = ?,
                adapter_type = ?,
                base_url = ?,
                enabled = ?,
                username_enc = ?,
                password_enc = ?,
                session_token_enc = ?,
                search_query = ?,
                location = ?,
                extra_config = ?
            WHERE id = ?
            """,
            (
                payload.get("name", row["name"]).strip(),
                payload.get("adapter_type", row["adapter_type"]),
                payload.get("base_url", row["base_url"]).strip(),
                1 if payload.get("enabled", bool(row["enabled"])) else 0,
                username_enc,
                password_enc,
                token_enc,
                payload.get("search_query", row["search_query"]).strip(),
                payload.get("location", row["location"]).strip(),
                extra_cfg,
                portal_id,
            ),
        )
    return get_portal(portal_id)


def delete_portal(portal_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM portals WHERE id = ?", (portal_id,))
        return cur.rowcount > 0


def record_portal_sync(portal_id: int, status: str, message: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE portals
            SET last_sync_at = ?, last_sync_status = ?, last_sync_message = ?
            WHERE id = ?
            """,
            (_utc_now(), status, message[:500], portal_id),
        )


def upsert_jobs(portal_id: int, jobs: list[dict[str, Any]]) -> tuple[int, int]:
    """Insert or update jobs for a portal. Returns (inserted_count, updated_count)."""
    inserted = 0
    updated = 0
    now = _utc_now()
    with get_conn() as conn:
        for job in jobs:
            ext_id = str(job["external_id"])[:200]
            existing = conn.execute(
                "SELECT id FROM jobs WHERE portal_id = ? AND external_id = ?",
                (portal_id, ext_id),
            ).fetchone()
            tags_json = json.dumps(job.get("tags") or [])
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO jobs (
                        portal_id, external_id, title, company, location,
                        job_type, salary, is_remote, url, apply_url,
                        description, tags, posted_at, fetched_at, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new')
                    """,
                    (
                        portal_id,
                        ext_id,
                        job.get("title", "Untitled Role")[:300],
                        job.get("company", "")[:200],
                        job.get("location", "")[:200],
                        job.get("job_type", "")[:100],
                        job.get("salary", "")[:150],
                        1 if job.get("is_remote") else 0,
                        job.get("url", ""),
                        job.get("apply_url") or job.get("url", ""),
                        job.get("description", ""),
                        tags_json,
                        job.get("posted_at", ""),
                        now,
                    ),
                )
                inserted += 1
            else:
                conn.execute(
                    """
                    UPDATE jobs SET
                        title = ?, company = ?, location = ?, job_type = ?,
                        salary = ?, is_remote = ?, url = ?, apply_url = ?,
                        description = ?, tags = ?, posted_at = ?, fetched_at = ?
                    WHERE id = ?
                    """,
                    (
                        job.get("title", "Untitled Role")[:300],
                        job.get("company", "")[:200],
                        job.get("location", "")[:200],
                        job.get("job_type", "")[:100],
                        job.get("salary", "")[:150],
                        1 if job.get("is_remote") else 0,
                        job.get("url", ""),
                        job.get("apply_url") or job.get("url", ""),
                        job.get("description", ""),
                        tags_json,
                        job.get("posted_at", ""),
                        now,
                        existing["id"],
                    ),
                )
                updated += 1
    return inserted, updated


def list_jobs(
    portal_id: int | None = None,
    status: str | None = None,
    q: str | None = None,
    remote_only: bool = False,
    limit: int = 200,
) -> list[dict[str, Any]]:
    sql = """
        SELECT j.*, p.name AS portal_name, p.slug AS portal_slug, p.adapter_type
        FROM jobs j
        JOIN portals p ON p.id = j.portal_id
        WHERE 1=1
    """
    params: list[Any] = []
    if portal_id is not None:
        sql += " AND j.portal_id = ?"
        params.append(portal_id)
    if status and status != "all":
        sql += " AND j.status = ?"
        params.append(status)
    if remote_only:
        sql += " AND j.is_remote = 1"
    if q:
        like = f"%{q.strip()}%"
        sql += " AND (j.title LIKE ? OR j.company LIKE ? OR j.description LIKE ? OR j.tags LIKE ?)"
        params.extend([like, like, like, like])

    sql += " ORDER BY j.fetched_at DESC, j.id DESC LIMIT ?"
    params.append(limit)

    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
        results = []
        for r in rows:
            try:
                tags = json.loads(r["tags"] or "[]")
            except json.JSONDecodeError:
                tags = []
            results.append(
                {
                    "id": r["id"],
                    "portal_id": r["portal_id"],
                    "portal_name": r["portal_name"],
                    "portal_slug": r["portal_slug"],
                    "adapter_type": r["adapter_type"],
                    "external_id": r["external_id"],
                    "title": r["title"],
                    "company": r["company"],
                    "location": r["location"],
                    "job_type": r["job_type"],
                    "salary": r["salary"],
                    "is_remote": bool(r["is_remote"]),
                    "url": r["url"],
                    "apply_url": r["apply_url"],
                    "description": r["description"],
                    "tags": tags,
                    "posted_at": r["posted_at"],
                    "fetched_at": r["fetched_at"],
                    "status": r["status"],
                    "applied_at": r["applied_at"],
                    "notes": r["notes"],
                }
            )
        return results


def update_job_status(job_id: int, status: str, notes: str | None = None) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            return None
        applied_at = row["applied_at"]
        if status == "applied" and not applied_at:
            applied_at = _utc_now()
        new_notes = notes if notes is not None else row["notes"]
        conn.execute(
            "UPDATE jobs SET status = ?, applied_at = ?, notes = ? WHERE id = ?",
            (status, applied_at, new_notes, job_id),
        )
    jobs = list_jobs(limit=500)
    for j in jobs:
        if j["id"] == job_id:
            return j
    return None


def get_job_stats() -> dict[str, Any]:
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        by_status = {
            r["status"]: r["cnt"]
            for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM jobs GROUP BY status").fetchall()
        }
        by_portal = [
            {"portal_id": r["id"], "name": r["name"], "count": r["cnt"]}
            for r in conn.execute(
                """
                SELECT p.id, p.name, COUNT(j.id) AS cnt
                FROM portals p
                LEFT JOIN jobs j ON j.portal_id = p.id
                GROUP BY p.id
                ORDER BY p.id ASC
                """
            ).fetchall()
        ]
    return {"total": total, "by_status": by_status, "by_portal": by_portal}


def get_profile() -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        return dict(row) if row else {}


def update_profile(payload: dict[str, Any]) -> dict[str, Any]:
    current = get_profile()
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE profile SET
                full_name = ?,
                email = ?,
                phone = ?,
                linkedin_url = ?,
                portfolio_url = ?,
                skills = ?,
                cover_letter_template = ?,
                default_keywords = ?,
                updated_at = ?
            WHERE id = 1
            """,
            (
                payload.get("full_name", current.get("full_name", "")),
                payload.get("email", current.get("email", "")),
                payload.get("phone", current.get("phone", "")),
                payload.get("linkedin_url", current.get("linkedin_url", "")),
                payload.get("portfolio_url", current.get("portfolio_url", "")),
                payload.get("skills", current.get("skills", "")),
                payload.get("cover_letter_template", current.get("cover_letter_template", "")),
                payload.get("default_keywords", current.get("default_keywords", "")),
                _utc_now(),
            ),
        )
    return get_profile()
