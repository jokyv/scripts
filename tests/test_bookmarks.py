import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "bookmarks.py"


@pytest.mark.parametrize("browser", ["firefox", "brave"])
def test_noctalia_opens_the_selected_browser_bookmark(tmp_path, browser):
    if browser == "firefox":
        profile = tmp_path / ".mozilla/firefox/test.default"
        profile.mkdir(parents=True)
        with sqlite3.connect(profile / "places.sqlite") as database:
            database.executescript("""
                CREATE TABLE moz_places (id INTEGER, url TEXT);
                CREATE TABLE moz_bookmarks (title TEXT, fk INTEGER, type INTEGER, dateAdded INTEGER);
                INSERT INTO moz_places VALUES (1, 'https://example.com/calendar'), (2, 'https://example.com/notes');
                INSERT INTO moz_bookmarks VALUES ('Work - Calendar', 1, 1, 1), ('Notes', 2, 1, 2);
            """)
    else:
        profile = tmp_path / ".config/BraveSoftware/Brave-Browser/Default"
        profile.mkdir(parents=True)
        (profile / "Bookmarks").write_text(
            json.dumps(
                {
                    "roots": {
                        "bar": {
                            "children": [
                                {"type": "url", "name": "Notes", "url": "https://example.com/notes"},
                                {"type": "url", "name": "Work - Calendar", "url": "https://example.com/calendar"},
                            ]
                        }
                    }
                }
            )
        )

    commands = tmp_path / "commands"
    commands.mkdir()
    chooser = commands / "noctalia"
    chooser.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        "assert sys.argv[1] == 'dmenu'\n"
        "print(next(line for line in sys.stdin.read().splitlines() if 'Work - Calendar' in line))\n"
    )
    chooser.chmod(0o755)
    opener = commands / browser
    opener.write_text('#!/bin/sh\nprintf "%s\\n" "$1"\n')
    opener.chmod(0o755)

    result = subprocess.run(
        [sys.executable, str(SCRIPT)] + (["--brave"] if browser == "brave" else []),
        env={**os.environ, "HOME": str(tmp_path), "PATH": str(commands)},
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "https://example.com/calendar"
