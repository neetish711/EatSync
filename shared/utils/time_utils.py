from datetime import datetime, time, timedelta

import pytz

IST = pytz.timezone("Asia/Kolkata")


def now_ist() -> datetime:
    return datetime.now(IST)


def get_ist_hour() -> int:
    return now_ist().hour


def get_day_of_week_ist() -> int:
    """Return isoweekday in IST. Monday=1, Sunday=7."""
    return now_ist().isoweekday()


def parse_time_str(time_str: str) -> time:
    """Parse '09:30' -> time(9, 30)."""
    h, m = time_str.split(":")
    return time(int(h), int(m))


def time_to_str(t: time) -> str:
    return t.strftime("%H:%M")


def calculate_smart_reminder_times(
    wake_time: str,
    sleep_time: str,
    work_start: str,
) -> dict[str, str]:
    """
    Calculate smart reminder times based on the user's daily schedule.
    Returns a dict mapping reminder keys to HH:MM strings.
    """
    wake = parse_time_str(wake_time)
    sleep_t = parse_time_str(sleep_time)

    today = datetime.today()
    breakfast_dt = datetime.combine(today, wake) + timedelta(minutes=30)

    work_start_t = parse_time_str(work_start)
    lunch = time(13, 0) if work_start_t < time(9, 30) else time(13, 30)

    sleep_dt = datetime.combine(today, sleep_t)
    dinner_dt = sleep_dt - timedelta(hours=2)

    hydration_morning_dt = breakfast_dt + timedelta(hours=2)
    hydration_afternoon_dt = datetime.combine(today, lunch)

    return {
        "meal_breakfast": time_to_str(breakfast_dt.time()),
        "meal_lunch": time_to_str(lunch),
        "meal_dinner": time_to_str(dinner_dt.time()),
        "hydration_morning": time_to_str(hydration_morning_dt.time()),
        "hydration_afternoon": time_to_str(hydration_afternoon_dt.time()),
    }
