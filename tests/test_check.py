import os
import subprocess
from pathlib import Path

import pytest


CHECK = Path(__file__).resolve().parents[1] / "check"


@pytest.mark.parametrize("failed_step", [None, "pytest", "format", "ruff check"])
def test_check_runs_validation_and_reports_failure(tmp_path, failed_step):
    uv = tmp_path / "uv"
    uv.write_text(
        '#!/bin/sh\nprintf "%s\\n" "$*" >> "$CHECK_LOG"\n'
        'case "$*" in *"$FAIL_STEP"*) [ -z "$FAIL_STEP" ] || exit 7 ;; esac\n'
    )
    uv.chmod(0o755)
    log = tmp_path / "commands"
    result = subprocess.run(
        [str(CHECK)],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "CHECK_LOG": str(log),
            "FAIL_STEP": failed_step or "",
        },
        capture_output=True,
        text=True,
    )

    commands = log.read_text().splitlines()
    assert "pytest" in commands[0]
    assert "tests" in result.stdout.lower()
    if failed_step == "pytest":
        assert result.returncode != 0
        assert len(commands) == 1
        assert "fail" in result.stderr.lower()
    else:
        assert "ruff format --check" in commands[1]
        assert "format" in result.stdout.lower()
        if failed_step == "format":
            assert len(commands) == 2
        else:
            assert "ruff check" in commands[2]
            assert "lint" in result.stdout.lower()
        assert (result.returncode == 0) == (failed_step is None)
        if failed_step:
            assert "fail" in result.stderr.lower()
