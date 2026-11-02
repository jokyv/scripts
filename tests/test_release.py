import os
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "release.py"


def test_release_stops_before_changes_when_files_are_staged(tmp_path):
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }

    def git(*args):
        return subprocess.run(["git", *args], cwd=tmp_path, env=env, check=True, capture_output=True, text=True).stdout

    git("init", "-b", "main")
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("Original changelog\n")
    git("add", "CHANGELOG.md")
    git("commit", "-m", "Initial commit")
    original_head = git("rev-parse", "HEAD")
    (tmp_path / "work.txt").write_text("Staged work\n")
    git("add", "work.txt")

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "patch", "--yes"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode != 0
    assert "work.txt" in result.stdout + result.stderr
    assert changelog.read_text() == "Original changelog\n"
    assert git("rev-parse", "HEAD") == original_head
    assert git("diff", "--cached", "--name-only") == "work.txt\n"
    assert git("tag") == ""


def test_release_pushes_only_the_new_tag(tmp_path):
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    remote = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True, text=True)

    subprocess.run(["git", "init", "--bare", str(remote)], env=env, check=True, capture_output=True)
    git("init", "-b", "main")
    (repo / "CHANGELOG.md").write_text("## [Unreleased]\n")
    git("add", "CHANGELOG.md")
    git("commit", "-m", "Initial commit")
    git("remote", "add", "origin", str(remote))
    git("push", "-u", "origin", "main")
    git("tag", "experiment")

    commands = tmp_path / "commands"
    commands.mkdir()
    cliff = commands / "git-cliff"
    cliff.write_text('#!/bin/sh\nprintf "## [v0.0.1]\\n\\n- New release\\n" > CHANGELOG.md\n')
    cliff.chmod(0o755)
    env["PATH"] = f"{commands}{os.pathsep}{env['PATH']}"

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "patch", "--yes"],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    tags = git("ls-remote", "--tags", "origin").stdout
    assert "refs/tags/v0.0.1" in tags
    assert "refs/tags/experiment" not in tags
