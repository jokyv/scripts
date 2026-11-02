import os
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "fzf_util.py"


def run_selection(tmp_path, option, source, destination):
    commands = tmp_path / "commands"
    commands.mkdir()
    fd = commands / "fd"
    fd.write_text(
        '#!/bin/sh\ncase "$1" in\n'
        '  -tf) [ -z "$SELECTED_FILE" ] || printf "%s\\n" "$SELECTED_FILE" ;;\n'
        '  -td) [ -z "$SELECTED_DIR" ] || printf "%s\\n" "$SELECTED_DIR" ;;\n'
        "esac\n"
    )
    fd.chmod(0o755)
    fzf = commands / "fzf"
    fzf.write_text("#!/bin/sh\ncat\n")
    fzf.chmod(0o755)
    return subprocess.run(
        [sys.executable, str(SCRIPT), option],
        env={
            **os.environ,
            "HOME": str(tmp_path),
            "PATH": f"{commands}{os.pathsep}{os.environ['PATH']}",
            "SELECTED_FILE": str(source) if source else "",
            "SELECTED_DIR": f"{destination}/" if destination else "",
        },
        capture_output=True,
        text=True,
        timeout=10,
    )


@pytest.mark.parametrize(("option", "source_remains"), [("--move_file", False), ("--copy_file", True)])
def test_file_selection_moves_or_copies_to_selected_directory(tmp_path, option, source_remains):
    source = tmp_path / "my notes.txt"
    source.write_text("important contents")
    destination = tmp_path / "my documents"
    destination.mkdir()

    result = run_selection(tmp_path, option, source, destination)

    assert result.returncode == 0, result.stderr
    assert (destination / source.name).read_text() == "important contents"
    assert source.exists() is source_remains


@pytest.mark.parametrize("option", ["--move_file", "--copy_file"])
@pytest.mark.parametrize("cancel_at", ["file", "destination"])
def test_cancelling_selection_leaves_file_unchanged(tmp_path, option, cancel_at):
    source = tmp_path / "notes.txt"
    source.write_text("important contents")
    destination = tmp_path / "documents"
    destination.mkdir()

    result = run_selection(tmp_path, option, None if cancel_at == "file" else source, None)

    assert result.returncode == 0, result.stderr
    assert source.read_text() == "important contents"
    assert list(destination.iterdir()) == []
