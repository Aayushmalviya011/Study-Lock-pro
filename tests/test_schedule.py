from datetime import date, datetime, time, timedelta

import pytest

from studylock.schedule import (
    DEFAULT_SCHEDULE,
    DayWindow,
    Schedule,
    can_change_schedule,
    is_locked,
    remaining,
    schedule_from_dict,
    schedule_to_dict,
)


def at(y, m, d, hh, mm=0, ss=0):
    return datetime(y, m, d, hh, mm, ss)


def test_lock_starts_at_4pm_and_releases_at_9pm():
    assert not is_locked(at(2026, 12, 31, 15, 59, 59), DEFAULT_SCHEDULE)
    assert is_locked(at(2026, 12, 31, 16, 0, 0), DEFAULT_SCHEDULE)
    assert is_locked(at(2026, 12, 31, 20, 59, 59), DEFAULT_SCHEDULE)
    assert not is_locked(at(2026, 12, 31, 21, 0, 0), DEFAULT_SCHEDULE)


def test_restart_in_the_middle_of_session_resumes_lock():
    assert is_locked(at(2026, 12, 31, 18, 30), DEFAULT_SCHEDULE)


def test_remaining_time_counts_down_to_nine():
    assert remaining(at(2026, 12, 31, 20, 0), DEFAULT_SCHEDULE) == timedelta(hours=1)


def test_remaining_is_zero_outside_lock():
    assert remaining(at(2026, 12, 31, 10, 0), DEFAULT_SCHEDULE) == timedelta(0)


def test_next_day_locks_again():
    assert is_locked(at(2027, 1, 1, 16, 30), DEFAULT_SCHEDULE)


def test_weekend_uses_its_own_window():
    schedule = Schedule(
        weekday=DayWindow(time(16, 0), time(21, 0)),
        weekend=DayWindow(time(10, 0), time(13, 0)),
    )
    saturday = date(2027, 1, 2)  # a Saturday
    assert is_locked(datetime.combine(saturday, time(11, 0)), schedule)
    assert not is_locked(datetime.combine(saturday, time(16, 30)), schedule)


def test_end_before_start_is_rejected():
    with pytest.raises(ValueError):
        DayWindow(time(21, 0), time(16, 0))


def test_schedule_cannot_change_during_lock():
    assert not can_change_schedule(at(2026, 12, 31, 17, 0), DEFAULT_SCHEDULE)
    assert can_change_schedule(at(2026, 12, 31, 10, 0), DEFAULT_SCHEDULE)


def test_schedule_round_trips_through_dict():
    assert schedule_from_dict(schedule_to_dict(DEFAULT_SCHEDULE)) == DEFAULT_SCHEDULE
