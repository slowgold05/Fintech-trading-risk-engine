"""Tests for app.services.exchange_calendar.

Every reference date below was checked against a primary NYSE announcement or
contemporaneous news report (see app/services/exchange_calendar.py docstring and
docs/P1C_EXCHANGE_CALENDAR_VERIFICATION.md for sources), not derived from this module's
own Easter/shift logic. That keeps the test an independent check rather than a restatement
of the implementation.
"""

from datetime import date, datetime, timezone

import pytest

from app.services.exchange_calendar import (
    expected_session_count,
    expected_session_dates,
    is_nyse_early_close,
    is_nyse_trading_day,
    last_closed_nyse_session,
)


def test_weekends_are_never_trading_days() -> None:
    assert is_nyse_trading_day(date(2026, 11, 6)) is True  # Friday, sanity control
    assert is_nyse_trading_day(date(2026, 11, 7)) is False  # Saturday
    assert is_nyse_trading_day(date(2026, 11, 8)) is False  # Sunday


def test_good_friday_matches_confirmed_nyse_closures() -> None:
    # NYSE Group holiday calendar press releases: Good Friday 2021-04-02, 2022-04-15, 2023-04-07.
    assert is_nyse_trading_day(date(2021, 4, 2)) is False
    assert is_nyse_trading_day(date(2022, 4, 15)) is False
    assert is_nyse_trading_day(date(2023, 4, 7)) is False
    # The Thursday before each Good Friday is a normal trading day.
    assert is_nyse_trading_day(date(2021, 4, 1)) is True
    assert is_nyse_trading_day(date(2022, 4, 14)) is True
    assert is_nyse_trading_day(date(2023, 4, 6)) is True


def test_independence_day_saturday_shift_confirmed() -> None:
    # July 4, 2009 and July 4, 2026 both fell on a Saturday; NYSE closed the preceding Friday.
    assert is_nyse_trading_day(date(2009, 7, 3)) is False
    assert is_nyse_trading_day(date(2009, 7, 4)) is False  # Saturday anyway
    assert is_nyse_trading_day(date(2026, 7, 3)) is False
    assert is_nyse_trading_day(date(2026, 7, 2)) is True


def test_independence_day_sunday_shift_confirmed() -> None:
    # July 4, 2021 fell on a Sunday; NYSE closed the following Monday, July 5, 2021.
    assert is_nyse_trading_day(date(2021, 7, 5)) is False
    assert is_nyse_trading_day(date(2021, 7, 2)) is True  # the Friday before stayed open


def test_juneteenth_observed_only_from_2022() -> None:
    # 2021: Juneteenth was not yet an NYSE holiday. June 18, 2021 (Friday) traded normally.
    assert is_nyse_trading_day(date(2021, 6, 18)) is True
    # 2022: June 19 fell on a Sunday; NYSE closed the observed Monday, June 20, 2022.
    assert is_nyse_trading_day(date(2022, 6, 20)) is False


def test_mlk_day_full_closure_only_from_1998() -> None:
    # 1997-01-20 (3rd Monday of January 1997) was a normal trading day, before NYSE observed it.
    assert is_nyse_trading_day(date(1997, 1, 20)) is True
    # 1998-01-19 (3rd Monday of January 1998) was NYSE's first full MLK Day closure.
    assert is_nyse_trading_day(date(1998, 1, 19)) is False


def test_new_years_rule_7_2_confirmed_waivers() -> None:
    # January 1, 2011 and January 1, 2022 both fell on a Saturday. NYSE kept the preceding
    # Friday (Dec 31, 2010 and Dec 31, 2021) open rather than observing New Year's Day early.
    assert is_nyse_trading_day(date(2010, 12, 31)) is True
    assert is_nyse_trading_day(date(2021, 12, 31)) is True
    # The following Monday (not a federal/NYSE holiday either) traded normally in both cases.
    assert is_nyse_trading_day(date(2011, 1, 3)) is True
    assert is_nyse_trading_day(date(2022, 1, 3)) is True


def test_carter_mourning_day_is_a_full_closure() -> None:
    # NYSE closed Thursday 2025-01-09. The Wednesday before and the Friday after traded.
    assert is_nyse_trading_day(date(2025, 1, 8)) is True
    assert is_nyse_trading_day(date(2025, 1, 9)) is False
    assert is_nyse_trading_day(date(2025, 1, 10)) is True


def test_expected_session_count_hand_counted_month() -> None:
    # January 2023: 31 days. Jan 1 (Sun), Jan 2 (Mon, observed New Year's), Jan 16 (MLK Day,
    # 3rd Monday) are non-trading; every other weekday trades. Hand count: 22 weekdays total
    # in Jan 2023 minus 2 holidays (Jan 2 observed, Jan 16 MLK) = 20.
    count = expected_session_count(date(2023, 1, 1), date(2023, 1, 31))
    assert count == 20


def test_expected_session_dates_ascending_and_bounded() -> None:
    days = expected_session_dates(date(2026, 11, 2), date(2026, 11, 7))
    # Nov 2-7, 2026 is Mon-Sat with no holiday; expect Mon-Fri (5 days), Saturday excluded.
    assert days == [
        date(2026, 11, 2),
        date(2026, 11, 3),
        date(2026, 11, 4),
        date(2026, 11, 5),
        date(2026, 11, 6),
    ]


def test_start_after_end_raises() -> None:
    with pytest.raises(ValueError):
        expected_session_dates(date(2026, 1, 2), date(2026, 1, 1))


def test_date_outside_supported_range_raises() -> None:
    with pytest.raises(ValueError):
        is_nyse_trading_day(date(1989, 12, 31))
    with pytest.raises(ValueError):
        is_nyse_trading_day(date(2036, 1, 1))
    with pytest.raises(ValueError):
        expected_session_dates(date(1989, 1, 1), date(1989, 12, 31))


# last_closed_nyse_session. Clocks are UTC. November 2026 is EST (UTC-5); June is EDT (UTC-4).
@pytest.mark.parametrize(
    ("now", "expected"),
    [
        # 21:00 EST Thursday is already Friday in UTC. Friday has not opened.
        (datetime(2026, 11, 6, 2, 0), date(2026, 11, 5)),
        # Same instant, timezone-aware input.
        (datetime(2026, 11, 6, 2, 0, tzinfo=timezone.utc), date(2026, 11, 5)),
        # 13:00 EST Monday, before the close: Monday is not finished, so Friday.
        (datetime(2026, 11, 9, 18, 0), date(2026, 11, 6)),
        # 15:59 EST, one minute before the close.
        (datetime(2026, 11, 9, 20, 59), date(2026, 11, 6)),
        # 16:00 EST exactly: the close has happened.
        (datetime(2026, 11, 9, 21, 0), date(2026, 11, 9)),
        # Saturday and Sunday evening (Sunday 20:00 EST is Monday in UTC): Friday.
        (datetime(2026, 11, 7, 15, 0), date(2026, 11, 6)),
        (datetime(2026, 11, 9, 1, 0), date(2026, 11, 6)),
        # Before the open on Monday (04:00 EST): still Friday.
        (datetime(2026, 11, 9, 9, 0), date(2026, 11, 6)),
        # Thanksgiving 2026-11-26 after 16:00 EST: the holiday is skipped.
        (datetime(2026, 11, 26, 22, 0), date(2026, 11, 25)),
        # EDT: 16:30 EDT Monday 2026-06-15 is 20:30 UTC.
        (datetime(2026, 6, 15, 20, 30), date(2026, 6, 15)),
        (datetime(2026, 6, 15, 19, 30), date(2026, 6, 12)),
        # 16:30 EST on the 2025-01-09 closure, still that date in UTC.
        (datetime(2025, 1, 9, 21, 30), date(2025, 1, 8)),
        # 21:00 EST on the closure; the UTC date is already January 10.
        (datetime(2025, 1, 10, 2, 0), date(2025, 1, 8)),
        # Friday before the close still ends on Wednesday.
        (datetime(2025, 1, 10, 18, 0), date(2025, 1, 8)),
        # Friday 16:00 EST: that session has closed.
        (datetime(2025, 1, 10, 21, 0), date(2025, 1, 10)),
        # Saturday after that Friday.
        (datetime(2025, 1, 11, 15, 0), date(2025, 1, 10)),
        # Friday after Thanksgiving 2025 closes at 13:00 EST (18:00 UTC).
        (datetime(2025, 11, 28, 18, 0), date(2025, 11, 28)),
        # One minute earlier the Friday session is still open, so Wednesday.
        (datetime(2025, 11, 28, 17, 59), date(2025, 11, 26)),
        # 16:00 EST on that early-close day is also closed.
        (datetime(2025, 11, 28, 21, 0), date(2025, 11, 28)),
        # 2025-07-03 closes at 13:00 EDT (17:00 UTC). July 4 2025 is a Friday.
        (datetime(2025, 7, 3, 17, 0), date(2025, 7, 3)),
        (datetime(2025, 7, 3, 16, 59), date(2025, 7, 2)),
        # 2025-12-24 closes at 13:00 EST (18:00 UTC).
        (datetime(2025, 12, 24, 18, 0), date(2025, 12, 24)),
        (datetime(2025, 12, 24, 17, 59), date(2025, 12, 23)),
        # 2026-07-03 is the observed Independence Day closure, not a 13:00 close.
        (datetime(2026, 7, 3, 17, 0), date(2026, 7, 2)),
        # 2027-12-24 is the observed Christmas closure. New Year's Eve stays a 16:00 session.
        (datetime(2027, 12, 24, 18, 0), date(2027, 12, 23)),
        (datetime(2026, 12, 31, 20, 59), date(2026, 12, 30)),
        (datetime(2026, 12, 31, 21, 0), date(2026, 12, 31)),
    ],
)
def test_last_closed_nyse_session_uses_new_york_time_and_the_close(now, expected):
    assert last_closed_nyse_session(now) == expected


def test_scheduled_stock_early_closes():
    assert is_nyse_early_close(date(2025, 11, 28)) is True
    assert is_nyse_early_close(date(2025, 7, 3)) is True
    assert is_nyse_early_close(date(2025, 12, 24)) is True
    assert is_nyse_early_close(date(2025, 11, 26)) is False
    assert is_nyse_early_close(date(2025, 11, 27)) is False
    assert is_nyse_early_close(date(2026, 7, 3)) is False
    assert is_nyse_early_close(date(2027, 12, 24)) is False
    assert is_nyse_early_close(date(2026, 12, 31)) is False


def test_last_closed_nyse_session_outside_supported_range_raises():
    with pytest.raises(ValueError):
        last_closed_nyse_session(datetime(2036, 6, 15, 21, 0))
