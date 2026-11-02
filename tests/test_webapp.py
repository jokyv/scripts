import os
import socket
import subprocess
import sys
import threading
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "webapp.py"


def run_add(tmp_path, name, url):
    icon = tmp_path / "icon.png"
    icon.write_bytes(b"x" * 128)
    return subprocess.run(
        [sys.executable, str(SCRIPT), "add", name, url, icon.as_uri()],
        env={**os.environ, "HOME": str(tmp_path), "PATH": ""},
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("name", ["Work/Calendar", "Work\nCalendar", "Work\rCalendar"])
def test_add_rejects_invalid_name(tmp_path, name):
    result = run_add(tmp_path, name, "https://example.com")

    assert result.returncode != 0
    assert "name" in result.stderr.lower()
    assert not (tmp_path / ".local/share/applications").exists()


def test_add_creates_launcher_for_encoded_url(tmp_path):
    result = run_add(tmp_path, "My Calendar", "https://example.com/hello%20world?x=1&y=2")

    assert result.returncode == 0
    entry = (tmp_path / ".local/share/applications/webapp-My-Calendar.desktop").read_text()
    assert '"--app=https://example.com/hello%%20world?x=1&y=2"' in entry
    listed = subprocess.run(
        [sys.executable, str(SCRIPT), "list"],
        env={**os.environ, "HOME": str(tmp_path), "PATH": ""},
        capture_output=True,
        text=True,
        check=True,
    )
    assert "https://example.com/hello%20world?x=1&y=2" in listed.stdout


def test_unresponsive_icon_server_falls_back_to_browser_icon(tmp_path):
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        finished = threading.Event()

        def hold_connection():
            connection, _ = server.accept()
            with connection:
                finished.wait(timeout=10)

        thread = threading.Thread(target=hold_connection, daemon=True)
        thread.start()
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "add",
                    "Calendar",
                    "https://example.com",
                    f"http://127.0.0.1:{server.getsockname()[1]}/icon",
                ],
                env={**os.environ, "HOME": str(tmp_path), "PATH": "", "NO_PROXY": "*"},
                capture_output=True,
                text=True,
                timeout=8,
            )
        finally:
            finished.set()
            thread.join(timeout=2)

    assert result.returncode == 0, result.stderr
    entry = (tmp_path / ".local/share/applications/webapp-Calendar.desktop").read_text()
    assert "Icon=brave\n" in entry


@pytest.mark.parametrize("url", ["https://example.com/hello world", "not-a-url", "https://"])
def test_add_rejects_invalid_url(tmp_path, url):
    result = run_add(tmp_path, "Calendar", url)

    assert result.returncode != 0
    assert "url" in result.stderr.lower()
    assert not (tmp_path / ".local/share/applications").exists()
