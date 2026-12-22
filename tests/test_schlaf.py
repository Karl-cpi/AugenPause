from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from augenpause.kern.schlaf import dauer_am_tag_min, dauer_min, zeitraum

BERLIN = ZoneInfo("Europe/Berlin")


@pytest.mark.parametrize(
    ("bett", "auf", "minuten"),
    [
        (time(23, 0), time(7, 0), 480),  # über Mitternacht
        (time(0, 30), time(7, 15), 405),  # nach Mitternacht
        (time(0, 0), time(8, 0), 480),
        (time(22, 45), time(0, 0), 75),
        (time(13, 0), time(14, 30), 90),  # tagsüber
        (time(23, 0), time(23, 0), 0),
    ],
)
def test_dauer(bett, auf, minuten):
    assert dauer_min(bett, auf) == minuten
    assert dauer_am_tag_min(date(2026, 1, 6), bett, auf, BERLIN) == minuten


def test_schlaf_beginnt_am_vortag():
    assert zeitraum(date(2026, 3, 1), time(23), time(7)) == (
        datetime(2026, 2, 28, 23),
        datetime(2026, 3, 1, 7),
    )


def test_schlaf_nach_mitternacht_beginnt_am_selben_tag():
    assert zeitraum(date(2026, 3, 1), time(1), time(7))[0] == datetime(2026, 3, 1, 1)


@pytest.mark.parametrize(
    ("tag", "minuten"),
    [(date(2026, 3, 29), 420), (date(2026, 10, 25), 540)],  # Beginn und Ende der Sommerzeit
)
def test_zeitumstellung(tag, minuten):
    assert dauer_am_tag_min(tag, time(23), time(7), BERLIN) == minuten
