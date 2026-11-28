"""MMWR/SINAN epidemiological weeks (Sunday start; week 1 = week holding Jan 4). Encoded as int YYYYWW, like SINAN SEM_PRI."""
from datetime import date, timedelta


def _week1_start(year: int) -> date:
    jan4 = date(year, 1, 4)
    return jan4 - timedelta(days=(jan4.weekday() + 1) % 7)


def epiweek(d: date) -> int:
    sunday = d - timedelta(days=(d.weekday() + 1) % 7)
    year = (sunday + timedelta(days=3)).year  # the Wednesday decides the year
    return year * 100 + (sunday - _week1_start(year)).days // 7 + 1


def week_start(yyyyww: int) -> date:
    return _week1_start(yyyyww // 100) + timedelta(weeks=yyyyww % 100 - 1)


if __name__ == "__main__":
    assert epiweek(date(2026, 1, 4)) == 202601
    assert epiweek(date(2026, 1, 3)) == 202553
    assert epiweek(date(2019, 1, 1)) == 201901  # matches SINAN row DT_SIN_PRI=2019-01-01, SEM_PRI=201901
    assert week_start(202601) == date(2026, 1, 4)
    for d in (date(2026, 3, 15), date(2025, 12, 30), date(2017, 1, 1)):
        assert week_start(epiweek(d)) <= d < week_start(epiweek(d)) + timedelta(7)
    print("ok")
