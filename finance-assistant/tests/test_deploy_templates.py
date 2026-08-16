from __future__ import annotations

import configparser
import shlex
from pathlib import Path


PROJECT_ROOT = Path(__file__).parents[1]
SYSTEMD_SERVICE = PROJECT_ROOT / "deploy/systemd/finance-assistant-gmail-sync.service"
CRON_EXAMPLE = PROJECT_ROOT / "deploy/cron/finance-assistant-gmail-sync.example"
LOCK_PATH = "<PROJECT_PATH>/data/finance-assistant-gmail-sync.lock"


def test_gmail_sync_templates_run_from_project_root_and_keep_operational_guards():
    systemd = configparser.ConfigParser(interpolation=None, delimiters=("="))
    systemd.read_string(SYSTEMD_SERVICE.read_text())

    assert systemd["Service"]["WorkingDirectory"] == "<PROJECT_PATH>"
    systemd_tokens = shlex.split(systemd["Service"]["ExecStart"])
    assert systemd_tokens[:4] == ["/usr/bin/flock", "--nonblock", LOCK_PATH, "<PROJECT_PATH>/.venv/bin/python"]
    assert systemd_tokens[4:] == ["-m", "app.main", "gmail-daily-sync"]

    cron_line = next(
        line for line in CRON_EXAMPLE.read_text().splitlines() if line.strip() and not line.lstrip().startswith("#")
    )
    cron_command = cron_line.split(None, 5)[5]
    cron_tokens = shlex.split(cron_command)

    assert cron_tokens[:4] == ["cd", "--", "<PROJECT_PATH>", "&&"]
    assert cron_tokens[4:7] == ["flock", "--nonblock", LOCK_PATH]
    assert systemd_tokens[2] == cron_tokens[6] == LOCK_PATH
    assert cron_tokens[7:10] == ["<PROJECT_PATH>/.venv/bin/python", "-m", "app.main"]
    assert cron_tokens[10] == "gmail-daily-sync"
    assert cron_tokens[-3:] == [">>", "<PROJECT_PATH>/data/logs/gmail-daily-sync.log", "2>&1"]
