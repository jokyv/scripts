import json
import os
import subprocess
import sys

import pytest

import nix_flake_health.main as flake_health
from nix_flake_health import compare_versions


@pytest.mark.parametrize(
    ("current", "latest", "expected"),
    [
        ("1.2", "1.2.0", "equal"),
        ("1.2.9", "1.3", "outdated"),
        ("not found", "1.3", "unknown"),
    ],
)
def test_compare_versions_classifies_package_versions(current, latest, expected):
    assert compare_versions(current, latest) == expected


def test_json_cli_emits_only_json_on_stdout(tmp_path):
    flake = tmp_path / "flake.nix"
    flake.write_text("{}")
    packages = tmp_path / "apps.toml"
    packages.write_text('[packages]\npackages = ["hello"]\n')
    nix = tmp_path / "nix"
    nix.write_text(
        '#!/bin/sh\ncase "$*" in\n'
        "  *builtins.currentSystem*) echo x86_64-linux ;;\n"
        '  *metadata*) echo \'{"locks":{"nodes":{"nixpkgs":{"locked":{"rev":"abc"}}}}}\' ;;\n'
        '  *) echo \'{"hello":"1.0"}\' ;;\nesac\n'
    )
    nix.chmod(0o755)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "nix_flake_health.main",
            "--flake",
            str(flake),
            "--pkgs",
            str(packages),
            "--json",
            "--no-cache",
        ],
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        check=True,
    )

    assert json.loads(result.stdout)["packages"][0]["package"] == "hello"
    assert "Checking" in result.stderr


def test_json_cli_reports_missing_flake_on_stderr_with_failure(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "nix_flake_health.main", "--flake", str(tmp_path / "missing"), "--json"],
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert result.stdout == ""
    assert "not found" in result.stderr


def test_package_version_cache_avoids_a_second_nix_evaluation(monkeypatch, tmp_path):
    commands = []

    def run_command(command):
        commands.append(command)
        return 0, "1.2.3\n", ""

    monkeypatch.setattr(flake_health, "get_cache_dir", lambda: tmp_path)
    monkeypatch.setattr(flake_health, "run_command", run_command)

    flake_ref = "github:nixos/nixpkgs/unstable"
    input_name = "legacyPackages.x86_64-linux"
    first = flake_health.get_package_version(flake_ref, input_name, "hello", True)
    cached = flake_health.get_package_version(flake_ref, input_name, "hello", True)

    assert first == ("1.2.3", False)
    assert cached == ("1.2.3", True)
    assert len(commands) == 1
