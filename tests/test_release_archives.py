from __future__ import annotations

import tarfile
from pathlib import Path

from scripts.build_release_archive import (
    build_release_archive,
    normalize_text_line_endings,
)


def write_release_fixture(root: Path, newline: str) -> None:
    (root / "src" / "agent").mkdir(parents=True)
    (root / "README.md").write_text(
        f"# Agent Orchestrator{newline}{newline}Fixture{newline}",
    )
    (root / "pyproject.toml").write_text(
        f'[project]{newline}name = "agent-orchestrator"{newline}'
        f'version = "1.2.3"{newline}',
    )
    (root / "src" / "agent" / "__init__.py").write_text(
        f'VALUE = "stable"{newline}',
    )


def test_normalize_text_line_endings_handles_platform_variants() -> None:
    assert normalize_text_line_endings(b"a\r\nb\rc\n") == b"a\nb\nc\n"


def test_release_archive_checksum_is_stable_across_line_endings(tmp_path):
    lf_root = tmp_path / "lf"
    crlf_root = tmp_path / "crlf"
    lf_root.mkdir()
    crlf_root.mkdir()
    write_release_fixture(lf_root, "\n")
    write_release_fixture(crlf_root, "\r\n")

    lf_release = build_release_archive(lf_root, tmp_path / "lf-release")
    crlf_release = build_release_archive(crlf_root, tmp_path / "crlf-release")

    assert lf_release.digest == crlf_release.digest
    assert lf_release.checksum_path.read_text().endswith(
        f"  {lf_release.archive_path.name}\n",
    )
    assert "\r" not in lf_release.checksum_path.read_text()


def test_release_archive_stores_normalized_text(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    write_release_fixture(root, "\r\n")

    release = build_release_archive(root, tmp_path / "release")

    with tarfile.open(release.archive_path, "r:gz") as archive:
        readme = archive.extractfile(
            "agent-orchestrator-1.2.3/README.md",
        )
        assert readme is not None
        assert readme.read() == b"# Agent Orchestrator\n\nFixture\n"
