from datetime import date, datetime, time

import pytest

from studylock import database as db
from studylock.config import DEFAULT_ALLOWED_DOMAINS
from studylock.schedule import DayWindow, Schedule


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(tmp_path / "studylock.db")
    yield connection
    connection.close()


def add_physics(conn, **overrides):
    values = dict(study_date=date(2026, 12, 31), subject="Physics",
                  lecture_title="Electrostatic Potential and Capacitance",
                  planned_start="16:00", planned_minutes=75, lecture_number=1)
    values.update(overrides)
    return db.add_task(conn, **values)


def test_schema_version_is_set(conn):
    assert conn.execute("PRAGMA user_version").fetchone()[0] == len(db.MIGRATIONS)


def test_default_domains_are_seeded(conn):
    assert set(db.list_allowed_domains(conn)) == set(DEFAULT_ALLOWED_DOMAINS)


def test_migrating_twice_is_harmless(tmp_path):
    path = tmp_path / "studylock.db"
    db.connect(path).close()
    again = db.connect(path)
    assert again.execute("PRAGMA user_version").fetchone()[0] == len(db.MIGRATIONS)
    again.close()


def test_removed_domain_stays_removed_after_restart(tmp_path):
    path = tmp_path / "studylock.db"
    first = db.connect(path)
    db.remove_allowed_domain(first, "gemini.google.com")
    first.close()

    second = db.connect(path)
    assert "gemini.google.com" not in db.list_allowed_domains(second)
    second.close()


def test_single_word_domain_is_rejected(conn):
    with pytest.raises(ValueError):
        db.add_allowed_domain(conn, "com")


def test_wildcard_and_path_domains_are_rejected(conn):
    for bad in ["*.com", "pw.live/path", "bad domain.com", ""]:
        with pytest.raises(ValueError):
            db.add_allowed_domain(conn, bad)


def test_valid_domain_is_added_normalised(conn):
    db.add_allowed_domain(conn, "  Example.ORG. ")
    assert "example.org" in db.list_allowed_domains(conn)


def test_tasks_survive_restart(tmp_path):
    path = tmp_path / "studylock.db"
    first = db.connect(path)
    add_physics(first)
    first.close()

    second = db.connect(path)
    tasks = db.list_tasks(second, date(2026, 12, 31))
    assert len(tasks) == 1
    assert tasks[0]["subject"] == "Physics"
    second.close()


def test_task_completion_is_recorded(conn):
    task_id = db.add_task(conn, study_date=date(2026, 12, 31), subject="Maths",
                          lecture_title="Continuity", planned_start="18:30", planned_minutes=75)
    db.set_task_status(conn, task_id, "done", now=datetime(2026, 12, 31, 19, 15))
    row = db.list_tasks(conn, date(2026, 12, 31))[0]
    assert row["status"] == "done"
    assert row["completed_at"].startswith("2026-12-31T19:15")


def test_updating_missing_task_raises(conn):
    with pytest.raises(LookupError):
        db.set_task_status(conn, 999, "done")


def test_invalid_status_is_rejected(conn):
    task_id = add_physics(conn)
    with pytest.raises(ValueError):
        db.set_task_status(conn, task_id, "finished")


@pytest.mark.parametrize("bad_time", ["banana", "4pm", "25:00", "16:60", "7:00", ""])
def test_invalid_start_time_is_rejected(conn, bad_time):
    with pytest.raises(ValueError):
        add_physics(conn, planned_start=bad_time)


def test_invalid_priority_is_rejected(conn):
    with pytest.raises(ValueError):
        add_physics(conn, priority=7)


def test_invalid_task_is_rejected(conn):
    with pytest.raises(ValueError):
        db.add_task(conn, study_date=date(2026, 12, 31), subject=" ",
                    lecture_title="x", planned_start="16:00", planned_minutes=30)


def test_schedule_saves_and_loads(conn):
    new = Schedule(weekday=DayWindow(time(17, 0), time(22, 0)),
                   weekend=DayWindow(time(10, 0), time(12, 0)))
    db.save_schedule(conn, new, now=datetime(2026, 12, 31, 9, 0))
    assert db.load_schedule(conn) == new


def test_schedule_change_refused_during_lock(conn):
    new = Schedule(weekday=DayWindow(time(17, 0), time(22, 0)),
                   weekend=DayWindow(time(10, 0), time(12, 0)))
    with pytest.raises(PermissionError):
        db.save_schedule(conn, new, now=datetime(2026, 12, 31, 17, 0))


def test_recovery_code_is_stored_hashed(conn):
    code = "ABCDE-FGHJK-LMNPQ-RSTUV"
    db.set_recovery_code(conn, code)
    assert db.check_recovery_code(conn, "abcdefghjklmnpqrstuv")
    assert not db.check_recovery_code(conn, "WRONG-CODE")
    stored = " ".join(row["value"] for row in conn.execute("SELECT value FROM settings"))
    assert "ABCDEFGHJKLMNPQRSTUV" not in stored.upper()
    assert "RSTUV" not in stored.upper()


def test_recovery_check_without_setup_returns_false(conn):
    assert not db.check_recovery_code(conn, "ANYTHING")


def test_session_end_before_start_is_rejected(conn):
    with pytest.raises(ValueError):
        db.record_session(conn, datetime(2026, 12, 31, 17), datetime(2026, 12, 31, 16))
