"""Tests for the web front end (web.py) and the shared record cleaning."""

import base64
import math

import pandas as pd

from app import clean_records
from tests.test_app import SAMPLE_RECORDS
import web


def test_clean_records_replaces_nan_and_zero_splits():
    records = clean_records([{"name": "A", "run1_time": float("nan"), "run2_time": 0.0, "run3_time": 4.5, "age_group": pd.NA}])
    assert records == [{"name": "A", "run1_time": None, "run2_time": None, "run3_time": 4.5, "age_group": None}]


def test_fmt_time():
    assert web.fmt_time(4.5) == "4:30"
    assert web.fmt_time(61.55) == "1:01:33"
    assert web.fmt_time(None) == "–"
    assert web.fmt_time(math.nan) == "–"


def test_fmt_delta():
    assert web.fmt_delta(-42) == "-42s"
    assert web.fmt_delta(75) == "+1:15"


def test_name_matches_any_word_order():
    assert web.name_matches("Irving, Iain", "iain irving")
    assert web.name_matches("Irving, Iain", "Irv")
    assert not web.name_matches("Irving, Iain", "iain smith")


def test_parse_race_value():
    assert web.parse_race_value("stockholm|2025") == ("stockholm", 2025)
    assert web.parse_race_value("stockholm|") == ("stockholm", None)


def test_athlete_options_sorted_fastest_first():
    options = web.athlete_options(SAMPLE_RECORDS)
    times = [r["total_time"] for r in sorted(SAMPLE_RECORDS, key=lambda r: r["total_time"])]
    assert len(options) == len(SAMPLE_RECORDS)
    assert web.fmt_time(times[0]) in options[0]["label"]


def _upload(text: str) -> str:
    return "data:text/csv;base64," + base64.b64encode(text.encode()).decode()


def test_parse_hr_upload_valid_and_missing_columns():
    df, error = web.parse_hr_upload(_upload("Avg (count/min),Max (count/min)\n140,150\n"))
    assert error is None and len(df) == 1
    df, error = web.parse_hr_upload(_upload("foo,bar\n1,2\n"))
    assert df is None and "missing" in error
    assert web.parse_hr_upload(None) == (None, None)


def test_render_report_builds_sections():
    hr = pd.DataFrame({"Avg (count/min)": [150] * 120, "Max (count/min)": [170] * 120})
    analyser = web.build_analyser(clean_records(SAMPLE_RECORDS), "Smith, John", None, hr)
    assert analyser.athlete_record is not None
    report = web.render_report(analyser, "overall")
    text = str(report)
    for title in ("Where you gained and lost time", "Race momentum", "Biggest opportunities", "All splits", "Heart rate by event"):
        assert title in text
