from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import re
import tarfile
from dataclasses import dataclass
from pathlib import Path


TEXT_SUFFIXES = {".cfg", ".md", ".py", ".toml", ".yaml", ".yml"}
ROOT_RELEASE_FILES = (
    "CONTRIBUTING.md",
    "Makefile",
    "README.md",
    "SECURITY.md",
    "pyproject.toml",
)


@dataclass(frozen=True)
class ReleaseArchive:
    archive_path: Path
    checksum_path: Path
    digest: str


def normalize_text_line_endings(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def should_normalize(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES or path.name == "Makefile"


def release_files(root: Path) -> list[Path]:
    paths: list[Path] = []
    for name in ROOT_RELEASE_FILES:
        path = root / name
        if path.is_file():
            paths.append(path)
    src = root / "src"
    if src.is_dir():
        paths.extend(path for path in src.rglob("*") if path.is_file())
    return sorted(paths, key=lambda path: path.relative_to(root).as_posix())


def read_release_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if should_normalize(path):
        return normalize_text_line_endings(data)
    return data


def read_project_version(root: Path) -> str:
    pyproject = root / "pyproject.toml"
    match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(), re.M)
    if match is None:
        raise ValueError("pyproject.toml does not declare a project version")
    return match.group(1)


def build_release_archive(
    root: Path,
    output_dir: Path,
    version: str | None = None,
) -> ReleaseArchive:
    root = root.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    release_version = version or read_project_version(root)
    archive_name = f"agent-orchestrator-{release_version}"
    archive_path = output_dir / f"{archive_name}.tar.gz"
    checksum_path = output_dir / "SHA256SUMS"

    with archive_path.open("wb") as raw_file:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            fileobj=raw_file,
            mtime=0,
        ) as gzip_file:
            with tarfile.open(fileobj=gzip_file, mode="w") as tar_file:
                for path in release_files(root):
                    release_bytes = read_release_bytes(path)
                    relative_path = path.relative_to(root).as_posix()
                    tar_info = tarfile.TarInfo(
                        name=f"{archive_name}/{relative_path}",
                    )
                    tar_info.size = len(release_bytes)
                    tar_info.mtime = 0
                    tar_info.mode = 0o644
                    tar_info.uid = 0
                    tar_info.gid = 0
                    tar_info.uname = ""
                    tar_info.gname = ""
                    tar_file.addfile(tar_info, io.BytesIO(release_bytes))

    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    checksum_path.write_text(f"{digest}  {archive_path.name}\n")
    return ReleaseArchive(archive_path, checksum_path, digest)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build deterministic release archives and checksums.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root to package.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist") / "release",
        help="Directory for the release archive and SHA256SUMS file.",
    )
    parser.add_argument(
        "--version",
        help="Override the pyproject version in the archive name.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    release = build_release_archive(args.root, args.output_dir, args.version)
    print(f"{release.digest}  {release.archive_path.name}")


if __name__ == "__main__":
    main()
