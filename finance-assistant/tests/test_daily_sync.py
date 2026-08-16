from __future__ import annotations

from datetime import date

import pytest

import app.main as main_module
from app.main import build_parser, daily_sync_window, gmail_daily_sync_command


def test_daily_sync_window_defaults_to_last_two_days():
    assert daily_sync_window(today=date(2026, 8, 16)) == (
        date(2026, 8, 15),
        date(2026, 8, 16),
    )


def test_daily_sync_window_accepts_explicit_day_count_and_end_date():
    assert daily_sync_window(today=date(2026, 8, 16), days=5) == (
        date(2026, 8, 12),
        date(2026, 8, 16),
    )


@pytest.mark.parametrize("days", [0, -1])
def test_daily_sync_window_rejects_non_positive_day_count(days):
    with pytest.raises(ValueError, match="days must be positive"):
        daily_sync_window(today=date(2026, 8, 16), days=days)


def test_daily_sync_parser_has_bounded_window_options():
    args = build_parser().parse_args(
        ["gmail-daily-sync", "--days", "4", "--until", "2026-08-16", "--bank", "enpara", "--dry-run"]
    )
    assert vars(args) == {
        "command": "gmail-daily-sync",
        "days": 4,
        "until": "2026-08-16",
        "bank": "enpara",
        "dry_run": True,
    }


def test_daily_sync_delegates_to_existing_gmail_sync(monkeypatch, caplog):
    caplog.set_level("INFO")
    calls = []

    def fake_sync(**kwargs):
        calls.append(kwargs)
        return 0

    monkeypatch.setattr(main_module, "gmail_sync_command", fake_sync)
    assert gmail_daily_sync_command(days=2, until="2026-08-16", bank="enpara", dry_run=True) == 0
    assert calls == [{
        "since": "2026-08-15",
        "month": None,
        "until": date(2026, 8, 16),
        "bank": "enpara",
        "dry_run": True,
    }]
    assert "2026-08-15 through 2026-08-16" in caplog.text
    assert "credentials" not in caplog.text.casefold()
    assert "token" not in caplog.text.casefold()


def test_daily_sync_returns_nonzero_when_existing_sync_fails(monkeypatch):
    monkeypatch.setattr(main_module, "gmail_sync_command", lambda **kwargs: 1)
    assert gmail_daily_sync_command(until="2026-08-16") == 1
