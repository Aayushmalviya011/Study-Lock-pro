"""Lockdown schedule rules. All times use the Windows local clock (naive datetimes)."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta


@dataclass(frozen=True)
class DayWindow:
    """One daily lockdown window, for example 16:00 to 21:00."""

    start: time
    end: time

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise ValueError("The session end time must be after its start time.")


@dataclass(frozen=True)
class Schedule:
    weekday: DayWindow  # Monday to Friday
    weekend: DayWindow  # Saturday and Sunday


DEFAULT_SCHEDULE = Schedule(
    weekday=DayWindow(time(16, 0), time(21, 0)),
    weekend=DayWindow(time(16, 0), time(21, 0)),
)


def window_for_day(day: date, schedule: Schedule) -> tuple[datetime, datetime]:
    """Return the (start, end) lockdown datetimes for a given calendar day."""
    day_window = schedule.weekend if day.weekday() >= 5 else schedule.weekday
    return datetime.combine(day, day_window.start), datetime.combine(day, day_window.end)


def active_window(now: datetime, schedule: Schedule) -> tuple[datetime, datetime] | None:
    """Return the lockdown window that contains `now`, or None.

    The start is inclusive and the end is exclusive, so at exactly 21:00:00
    the lockdown is already released.
    """
    start, end = window_for_day(now.date(), schedule)
    if start <= now < end:
        return start, end
    return None


def is_locked(now: datetime, schedule: Schedule) -> bool:
    return active_window(now, schedule) is not None


def remaining(now: datetime, schedule: Schedule) -> timedelta:
    """Time left until the scheduled release. Zero when not locked."""
    window = active_window(now, schedule)
    if window is None:
        return timedelta(0)
    return window[1] - now


def can_change_schedule(now: datetime, current: Schedule) -> bool:
    """The schedule may only change while no lockdown is active."""
    return not is_locked(now, current)


def schedule_to_dict(schedule: Schedule) -> dict:
    return {
        "weekday": [schedule.weekday.start.strftime("%H:%M"), schedule.weekday.end.strftime("%H:%M")],
        "weekend": [schedule.weekend.start.strftime("%H:%M"), schedule.weekend.end.strftime("%H:%M")],
    }


def schedule_from_dict(data: dict) -> Schedule:
    def window(pair: list[str]) -> DayWindow:
        return DayWindow(time.fromisoformat(pair[0]), time.fromisoformat(pair[1]))

    return Schedule(weekday=window(data["weekday"]), weekend=window(data["weekend"]))
