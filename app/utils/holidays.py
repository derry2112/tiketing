from datetime import date, datetime, time, timedelta

from fastapi.responses import JSONResponse
from holidays.countries import Indonesia

WORK_START = time(7, 0)
WORK_END = time(16, 0)
CURRENT_YEAR = datetime.now().year
HOLIDAYS = set(Indonesia(years=CURRENT_YEAR).keys())


def get_public_holidays(year: int) -> dict:
    id_holidays = Indonesia(years=year)
    return {holiday.strftime("%d-%m-%Y"): name for holiday, name in id_holidays.items()}


def get_weekends(year: int) -> dict:
    weekends = {}
    for month in range(1, 13):
        if month < 12:
            days_in_month = (datetime(year, month + 1, 1) - timedelta(days=1)).day
        else:
            days_in_month = 31

        for day in range(1, days_in_month + 1):
            dt = datetime(year, month, day)
            if dt.weekday() == 5:
                weekends[dt.strftime("%d-%m-%Y")] = "Weekend (Saturday)"
            elif dt.weekday() == 6:
                weekends[dt.strftime("%d-%m-%Y")] = "Weekend (Sunday)"
    return weekends


async def get_calendar_data():
    holidays_dict = get_public_holidays(CURRENT_YEAR)
    weekends_dict = get_weekends(CURRENT_YEAR)
    all_days = {**holidays_dict, **weekends_dict}

    sorted_days = dict(
        sorted(all_days.items(), key=lambda x: datetime.strptime(x[0], "%d-%m-%Y"))
    )

    return JSONResponse(content={"current_year": CURRENT_YEAR, "holidays": sorted_days})


def count_business_days(start_date: str, end_date: str, holidays_dict: dict) -> int:
    start = datetime.strptime(start_date, "%d-%m-%Y")
    end = datetime.strptime(end_date, "%d-%m-%Y")
    count = 0

    while start <= end:
        if start.weekday() < 5 and start.strftime("%d-%m-%Y") not in holidays_dict:
            count += 1
        start += timedelta(days=1)

    return count


def is_working_day(dt: datetime) -> bool:
    return dt.weekday() < 5 and dt.date() not in HOLIDAYS


def calculate_working_minutes(start: datetime, end: datetime) -> int:
    total = 0
    current = start

    while current < end:
        if is_working_day(current):
            work_start = datetime.combine(
                current.date(), WORK_START, tzinfo=current.tzinfo
            )
            work_end = datetime.combine(current.date(), WORK_END, tzinfo=current.tzinfo)

            effective_start = max(current, work_start)
            effective_end = min(end, work_end)

            if effective_start < effective_end:
                total += (effective_end - effective_start).total_seconds() / 60

        current += timedelta(days=1)
        current = datetime.combine(current.date(), WORK_START, tzinfo=current.tzinfo)

    return int(total)


def calculate_response_time(
    created_at: datetime, closed_at: datetime, hold_duration: timedelta
) -> timedelta:
    working_minutes = calculate_working_minutes(created_at, closed_at)
    hold_minutes = int(hold_duration.total_seconds() / 60)
    effective_minutes = max(working_minutes - hold_minutes, 0)
    return timedelta(minutes=effective_minutes)


def to_timedelta(duration) -> timedelta:
    if duration is None:
        return timedelta()
    if isinstance(duration, timedelta):
        return duration
    if isinstance(duration, (int, float)):
        return timedelta(seconds=duration)
    h, m, s = map(int, duration.split(":"))
    return timedelta(hours=h, minutes=m, seconds=s)


def timedelta_to_HHMMSS(td: timedelta) -> str:
    total_seconds = int(td.total_seconds())
    h = total_seconds // 3600
    m = (total_seconds % 3600) // 60
    s = total_seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def is_holiday(dt: date) -> bool:
    return dt in Indonesia(years=dt.year)


def is_weekend(dt: date) -> bool:
    return dt.weekday() >= 5


def is_after_office_hours(t: time) -> bool:
    return t >= WORK_END


def is_before_office_hours(t: time) -> bool:
    return t < WORK_START


def is_outside_working_hours_on_holiday(t: time, dt: date) -> bool:
    return is_holiday(dt) and (is_before_office_hours(t) or is_after_office_hours(t))
