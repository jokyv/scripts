import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "linux_util.py"


def test_help_offers_remaining_commands_without_shell_state_options():
    result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, check=True)

    assert "--weather" in result.stdout
    assert "--hours_since_last_commit" in result.stdout
    assert "--source_bash_profile" not in result.stdout
    assert "--cd_with_eza" not in result.stdout


def test_bash_directory_helpers_change_the_calling_shell_directory(tmp_path):
    helper = SCRIPT.parent / "bash_util.sh"
    target = tmp_path / "directory with spaces"
    target.mkdir()
    result = subprocess.run(
        [
            "bash",
            "-c",
            'source "$1"; eza() { :; }; cd_with_eza "$2"; pwd; mkd "new directory"; pwd',
            "bash",
            str(helper),
            str(target),
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.splitlines() == [str(target), str(target / "new directory")]
    assert (target / "new directory").is_dir()
