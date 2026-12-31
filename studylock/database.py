"""SQLite storage: schema, migrations, and helper functions."""

import json
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path

from . import recovery
from .config import DEFAULT_ALLOWED_DOMAINS
from .schedule import (
    DEFAULT_SCHEDULE,
    Schedule,
    can_change_schedule,
    schedule_from_dict,
    schedule_to_dict,
)

# Each entry is one schema version. Never edit an old entry after release; add a new one.
MIGRATIONS: list[str] = [
    """
    CREATE TABLE settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    CREATE TABLE allowed_domains (
        domain TEXT PRIMARY KEY
    );
    CREATE TABLE tasks (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        study_date      TEXT    NOT NULL,            -- YYYY-MM-DD
        subject         TEXT    NOT NULL,
        chapter         TEXT    NOT NULL DEFAULT '',
        lecture_title   TEXT    NOT NULL,
        lecture_number  INTEGER NOT NULL DEFAULT 1,
        planned_start   TEXT    NOT NULL,            -- HH:MM, 24-hour
        planned_minutes INTEGER NOT NULL,
        actual_seconds  INTEGER NOT NULL DEFAULT 0,
        status          TEXT    NOT NULL DEFAULT 'pending',
        priority        INTEGER NOT NULL DEFAULT 2,  -- 1 = high, 2 = medium, 3 = low
        notes           TEXT    NOT NULL DEFAULT '',
        completed_at    TEXT
    );
    CREATE TABLE study_sessions (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        start_at TEXT NOT NULL,                      -- ISO 8601 local time
        end_at   TEXT NOT NULL
    );
    """,
]

_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
# A plain domain: at least two labels, letters, digits and hyphens only.
_DOMAIN = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$")
VALID_STATUSES = {"pending", "in_progress", "done"}


def connect(path: str | Path) -> sqlite3.Connection:
    """Open the database file, create it if needed, and bring the schema up to date."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    migrate(conn)
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    for version in range(current, len(MIGRATIONS)):
        try:
            conn.executescript(
                "BEGIN;\n"
                + MIGRATIONS[version]
                + f"\nPRAGMA user_version = {version + 1};\nCOMMIT;"
            )
        except sqlite3.Error:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
    if current == 0:
        _seed_defaults(conn)  # only on a brand-new database


def _seed_defaults(conn: sqlite3.Connection) -> None:
    with conn:
        for domain in DEFAULT_ALLOWED_DOMAINS:
            conn.execute("INSERT OR IGNORE INTO allowed_domains(domain) VALUES (?)", (domain,))
        defaults = {
            "strict_mode": "1",
            "break_study_minutes": "50",
            "break_minutes": "5",
        }
        for key, value in defaults.items():
            conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (key, value))


# ---------- settings ----------

def get_setting(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


# ---------- schedule ----------

def load_schedule(conn: sqlite3.Connection) -> Schedule:
    raw = get_setting(conn, "schedule")
    return schedule_from_dict(json.loads(raw)) if raw else DEFAULT_SCHEDULE


def save_schedule(conn: sqlite3.Connection, schedule: Schedule, now: datetime) -> None:
    """Save a new schedule. Refused while a lockdown is active."""
    if not can_change_schedule(now, load_schedule(conn)):
        raise PermissionError("The schedule cannot be changed during an active lockdown.")
    set_setting(conn, "schedule", json.dumps(schedule_to_dict(schedule)))


# ---------- allowed domains ----------

def list_allowed_domains(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT domain FROM allowed_domains ORDER BY domain").fetchall()
    return [row["domain"] for row in rows]


def add_allowed_domain(conn: sqlite3.Connection, domain: str) -> None:
    cleaned = domain.strip().lower().rstrip(".")
    if not _DOMAIN.match(cleaned):
        raise ValueError("Enter a full domain such as 'example.com'. Single words like 'com' are not allowed.")
    with conn:
        conn.execute("INSERT OR IGNORE INTO allowed_domains(domain) VALUES (?)", (cleaned,))


def remove_allowed_domain(conn: sqlite3.Connection, domain: str) -> None:
    with conn:
        conn.execute("DELETE FROM allowed_domains WHERE domain = ?", (domain,))


# ---------- emergency recovery ----------

def set_recovery_code(conn: sqlite3.Connection, code: str) -> None:
    salt, digest = recovery.hash_code(code)
    set_setting(conn, "recovery_salt", salt)
    set_setting(conn, "recovery_digest", digest)


def check_recovery_code(conn: sqlite3.Connection, code: str) -> bool:
    salt = get_setting(conn, "recovery_salt")
    digest = get_setting(conn, "recovery_digest")
    if not salt or not digest:
        return False
    try:
        return recovery.verify_code(code, salt, digest)
    except ValueError:
        return False


# ---------- tasks ----------

def add_task(
    conn: sqlite3.Connection,
    *,
    study_date: date,
    subject: str,
    lecture_title: str,
    planned_start: str,
    planned_minutes: int,
    chapter: str = "",
    lecture_number: int = 1,
    priority: int = 2,
    notes: str = "",
) -> int:
    if not subject.strip() or not lecture_title.strip():
        raise ValueError("Subject and lecture title are required.")
    if not _HHMM.match(planned_start):
        raise ValueError("Start time must look like 16:00 (24-hour clock).")
    if planned_minutes <= 0:
        raise ValueError("Planned duration must be more than zero minutes.")
    if priority not in (1, 2, 3):
        raise ValueError("Priority must be 1 (high), 2 (medium) or 3 (low).")
    with conn:
        cursor = conn.execute(
            """INSERT INTO tasks (study_date, subject, chapter, lecture_title, lecture_number,
                                  planned_start, planned_minutes, priority, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (study_date.isoformat(), subject.strip(), chapter.strip(), lecture_title.strip(),
             lecture_number, planned_start, planned_minutes, priority, notes),
        )
    return cursor.lastrowid


def list_tasks(conn: sqlite3.Connection, study_date: date) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM tasks WHERE study_date = ? ORDER BY planned_start",
        (study_date.isoformat(),),
    ).fetchall()


def set_task_status(conn: sqlite3.Connection, task_id: int, status: str, now: datetime | None = None) -> None:
    if status not in VALID_STATUSES:
        raise ValueError(f"Unknown status: {status}")
    completed_at = (now or datetime.now()).isoformat() if status == "done" else None
    with conn:
        cursor = conn.execute(
            "UPDATE tasks SET status = ?, completed_at = ? WHERE id = ?",
            (status, completed_at, task_id),
        )
    if cursor.rowcount == 0:
        raise LookupError(f"No task with id {task_id}.")


# ---------- study sessions ----------

def record_session(conn: sqlite3.Connection, start_at: datetime, end_at: datetime) -> None:
    if end_at <= start_at:
        raise ValueError("A session must end after it starts.")
    with conn:
        conn.execute(
            "INSERT INTO study_sessions(start_at, end_at) VALUES (?, ?)",
            (start_at.isoformat(), end_at.isoformat()),
        )
