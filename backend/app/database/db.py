"""
SQLite persistence layer for CampusMind AI (AWS EBS persistent volume on EC2).

Tables:
- documents:      Metadata for uploaded college PDFs and their indexing stats.
- tickets:        Student support tickets created when the chatbot cannot answer.
- chat_logs:      Anonymized query analytics (no student personal data stored).
- admin_sessions: Active server-side admin login tokens.
"""

import secrets
import sqlite3
import string
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Dict, Generator, List, Optional

from app.config import get_settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_ticket_id() -> str:
    year = datetime.now(timezone.utc).year
    suffix = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
    return f"CM-{year}-{suffix}"


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    settings = get_settings()
    conn = sqlite3.connect(str(settings.sqlite_path), timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they do not exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                doc_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                category TEXT NOT NULL,
                pages_extracted INTEGER NOT NULL DEFAULT 0,
                chunks_indexed INTEGER NOT NULL DEFAULT 0,
                file_size_bytes INTEGER NOT NULL DEFAULT 0,
                storage_backend TEXT NOT NULL DEFAULT 'local',
                s3_key TEXT,
                uploaded_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                student_name TEXT NOT NULL,
                student_email TEXT NOT NULL,
                department TEXT NOT NULL,
                category TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'en',
                question TEXT NOT NULL,
                chatbot_note TEXT,
                status TEXT NOT NULL DEFAULT 'Open',
                admin_response TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                language TEXT NOT NULL,
                found INTEGER NOT NULL,
                top_score REAL NOT NULL,
                llm_provider TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_sessions (
                token TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
            """
        )


def check_db_health() -> bool:
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1").fetchone()
        return True
    except sqlite3.Error:
        return False


# ---- Document CRUD ----

def insert_document(record: Dict) -> Dict:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO documents (
                doc_id, filename, stored_filename, category,
                pages_extracted, chunks_indexed, file_size_bytes,
                storage_backend, s3_key, uploaded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["doc_id"],
                record["filename"],
                record["stored_filename"],
                record["category"],
                record["pages_extracted"],
                record["chunks_indexed"],
                record["file_size_bytes"],
                record["storage_backend"],
                record.get("s3_key"),
                record["uploaded_at"],
            ),
        )
    return record


def list_documents() -> List[Dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY uploaded_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_document(doc_id: str) -> Optional[Dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE doc_id = ?", (doc_id,)
        ).fetchone()
    return dict(row) if row else None


def delete_document_record(doc_id: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
    return cur.rowcount > 0


# ---- Ticket CRUD ----

def create_ticket(
    student_name: str,
    student_email: str,
    department: str,
    category: str,
    language: str,
    question: str,
    chatbot_note: Optional[str] = None,
) -> Dict:
    now = utc_now_iso()
    ticket_id = generate_ticket_id()

    with get_connection() as conn:
        while conn.execute(
            "SELECT 1 FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone():
            ticket_id = generate_ticket_id()

        conn.execute(
            """
            INSERT INTO tickets (
                ticket_id, student_name, student_email, department,
                category, language, question, chatbot_note,
                status, admin_response, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open', NULL, ?, ?)
            """,
            (
                ticket_id,
                student_name.strip(),
                student_email.strip(),
                department.strip(),
                category,
                language,
                question.strip(),
                chatbot_note,
                now,
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
    return dict(row)


def list_tickets(status: Optional[str] = None, category: Optional[str] = None) -> List[Dict]:
    query = "SELECT * FROM tickets WHERE 1=1"
    params: List[str] = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if category:
        query += " AND category = ?"
        params.append(category)
    query += " ORDER BY created_at DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def get_ticket(ticket_id: str) -> Optional[Dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id.strip().upper(),)
        ).fetchone()
    return dict(row) if row else None


def update_ticket(
    ticket_id: str, status: str, admin_response: Optional[str] = None
) -> Optional[Dict]:
    now = utc_now_iso()
    with get_connection() as conn:
        cur = conn.execute(
            """
            UPDATE tickets
            SET status = ?, admin_response = COALESCE(?, admin_response), updated_at = ?
            WHERE ticket_id = ?
            """,
            (status, admin_response, now, ticket_id.strip().upper()),
        )
        if cur.rowcount == 0:
            return None
        row = conn.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id.strip().upper(),)
        ).fetchone()
    return dict(row) if row else None


def count_open_tickets() -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM tickets WHERE status IN ('Open', 'In Progress')"
        ).fetchone()
    return int(row["cnt"]) if row else 0


# ---- Analytics Log ----

def log_chat_event(
    category: str,
    language: str,
    found: bool,
    top_score: float,
    llm_provider: str,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_logs (category, language, found, top_score, llm_provider, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (category, language, 1 if found else 0, round(float(top_score), 4), llm_provider, utc_now_iso()),
        )


def get_analytics_summary() -> Dict:
    """Aggregate real anonymized helpdesk metrics for the Admin Dashboard."""
    with get_connection() as conn:
        totals = conn.execute(
            """
            SELECT
                COUNT(*) AS total_queries,
                COALESCE(SUM(CASE WHEN found = 1 THEN 1 ELSE 0 END), 0) AS answered_queries,
                COALESCE(SUM(CASE WHEN found = 0 THEN 1 ELSE 0 END), 0) AS unanswered_queries,
                COALESCE(AVG(CASE WHEN found = 1 THEN top_score END), 0.0) AS avg_score
            FROM chat_logs
            """
        ).fetchone()

        by_cat = conn.execute(
            """
            SELECT category, COUNT(*) AS count
            FROM chat_logs
            GROUP BY category
            ORDER BY count DESC
            """
        ).fetchall()

        by_lang = conn.execute(
            """
            SELECT language, COUNT(*) AS count
            FROM chat_logs
            GROUP BY language
            """
        ).fetchall()

        ticket_counts = conn.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM tickets
            GROUP BY status
            """
        ).fetchall()

    total_q = int(totals["total_queries"])
    answered_q = int(totals["answered_queries"])
    return {
        "total_queries": total_q,
        "answered_queries": answered_q,
        "unanswered_queries": int(totals["unanswered_queries"]),
        "resolution_rate_pct": round((answered_q / total_q) * 100, 1) if total_q else 0.0,
        "avg_relevance_score": round(float(totals["avg_score"] or 0.0), 3),
        "queries_by_category": {r["category"]: int(r["count"]) for r in by_cat},
        "queries_by_language": {r["language"]: int(r["count"]) for r in by_lang},
        "tickets_by_status": {r["status"]: int(r["count"]) for r in ticket_counts},
    }


def get_kb_category_summary() -> Dict[str, int]:
    """Return public non-PII count of indexed documents per category."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT category, COUNT(*) AS count FROM documents GROUP BY category ORDER BY category"
        ).fetchall()
    return {r["category"]: int(r["count"]) for r in rows}


# ---- Admin Session Tokens ----

def create_admin_session(token: str, username: str, expires_at: str) -> None:
    now = utc_now_iso()
    with get_connection() as conn:
        conn.execute("DELETE FROM admin_sessions WHERE expires_at <= ?", (now,))
        conn.execute(
            """
            INSERT INTO admin_sessions (token, username, created_at, expires_at)
            VALUES (?, ?, ?, ?)
            """,
            (token, username, now, expires_at),
        )


def get_valid_admin_session(token: str) -> Optional[Dict]:
    now = utc_now_iso()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM admin_sessions WHERE token = ? AND expires_at > ?",
            (token, now),
        ).fetchone()
    return dict(row) if row else None


def delete_admin_session(token: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM admin_sessions WHERE token = ?", (token,))
