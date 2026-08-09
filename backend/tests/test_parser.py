import io
import pandas as pd
import pytest

from app.services.log_parser import LogParser, LogValidationError

VALID_CSV = (
    "timestamp,service,level,message,response_time_ms,status_code,endpoint\n"
    "2026-01-01 00:00:00,API Gateway,INFO,ok,120,200,/api/v1/route\n"
    "2026-01-01 00:00:05,Database Service,ERROR,db timeout,4800,500,/db/connect\n"
)


def test_load_valid_csv_returns_expected_rows_and_columns():
    parser = LogParser()
    df = parser.load_csv(io.StringIO(VALID_CSV))

    assert len(df) == 2
    for col in ["is_error", "is_slow_request", "is_server_error"]:
        assert col in df.columns


def test_missing_required_columns_raises():
    parser = LogParser()
    bad_csv = io.StringIO("timestamp,service,level\n2026-01-01 00:00:00,API,INFO\n")

    with pytest.raises(LogValidationError):
        parser.load_csv(bad_csv)


def test_invalid_rows_are_dropped_not_crashed_on():
    parser = LogParser()
    messy_csv = io.StringIO(
        "timestamp,service,level,message,response_time_ms,status_code,endpoint\n"
        "2026-01-01 00:00:00,API Gateway,INFO,ok,120,200,/x\n"
        "not-a-date,API Gateway,INFO,bad row,120,200,/x\n"
        "2026-01-01 00:00:05,API Gateway,INFO,bad number,not-a-number,200,/x\n"
    )
    df = parser.load_csv(messy_csv)
    assert len(df) == 1


def test_derived_fields_are_correct():
    parser = LogParser()
    df = parser.load_csv(io.StringIO(VALID_CSV))

    error_row = df[df["status_code"] == 500].iloc[0]
    assert bool(error_row["is_server_error"]) is True
    assert bool(error_row["is_error"]) is True

    ok_row = df[df["status_code"] == 200].iloc[0]
    assert bool(ok_row["is_server_error"]) is False
    assert bool(ok_row["is_slow_request"]) is False


def test_empty_after_cleaning_raises():
    parser = LogParser()
    all_bad_csv = io.StringIO(
        "timestamp,service,level,message,response_time_ms,status_code,endpoint\n"
        "not-a-date,API Gateway,INFO,bad row,120,200,/x\n"
    )
    with pytest.raises(LogValidationError):
        parser.load_csv(all_bad_csv)
