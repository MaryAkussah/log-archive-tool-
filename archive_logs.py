#!/usr/bin/env python3
"""Archive a log directory into a tar.gz file.

Usage:
    python archive_logs.py <log-directory>
    python archive_logs.py <log-directory> --dest <archive-directory>

This script creates a new directory (default: <log-directory>/archive), compresses the
log directory contents into a timestamped tar.gz file, and records the archive event
in an `archive.log` file.

Example archive name:
    logs_archive_20240816_100648.tar.gz
"""

from __future__ import annotations

import argparse
import fnmatch
import logging
import sys
from datetime import datetime
from pathlib import Path
import tarfile


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Archive a log directory into a tar.gz file."
    )
    parser.add_argument(
        "log_dir",
        help="Directory containing log files to archive.",
    )
    parser.add_argument(
        "--dest",
        help="Destination directory to store archives (default: <log_dir>/archive).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without writing any files.",
    )
    parser.add_argument(
        "--include",
        action="append",
        default=[],
        metavar="PATTERN",
        help="Only include files matching this glob pattern (e.g. '*.log'). Can be provided multiple times.",
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=None,
        help="Keep only the most recent N archive files in the destination directory (older ones are deleted).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging output.",
    )
    return parser.parse_args(argv)


def make_archive_name(base: str, now: datetime) -> str:
    ts = now.strftime("%Y%m%d_%H%M%S")
    return f"{base}_archive_{ts}.tar.gz"


def create_tar_archive(
    source_dir: Path,
    dest_dir: Path,
    dry_run: bool,
    include_patterns: list[str],
) -> Path:
    now = datetime.now()
    base = source_dir.name or "logs"
    archive_name = make_archive_name(base, now)
    archive_path = dest_dir / archive_name

    if dry_run:
        logging.info("(dry-run) Would create archive %s from %s", archive_path, source_dir)
        return archive_path

    dest_dir.mkdir(parents=True, exist_ok=True)

    def should_include(entry: Path) -> bool:
        if not include_patterns:
            return True
        return any(fnmatch.fnmatch(entry.name, pat) for pat in include_patterns)

    with tarfile.open(archive_path, "w:gz") as tar:
        for entry in sorted(source_dir.iterdir()):
            # Avoid adding the archive directory itself if it's inside the source.
            if dest_dir.resolve() == entry.resolve():
                continue
            if not should_include(entry):
                logging.debug("Skipping %s (does not match include patterns)", entry)
                continue
            tar.add(entry, arcname=entry.name)

    logging.info("Created archive %s", archive_path)
    return archive_path


def write_archive_log(dest_dir: Path, archive_name: str, dry_run: bool) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    log_file = dest_dir / "archive.log"
    line = f"{datetime.now().isoformat(sep=' ', timespec='seconds')} archived: {archive_name}\n"

    if dry_run:
        logging.info("(dry-run) Would append to %s: %s", log_file, line.strip())
        return

    with log_file.open("a", encoding="utf-8") as f:
        f.write(line)
    logging.info("Wrote archive log: %s", log_file)


def cleanup_old_archives_by_count(dest_dir: Path, keep: int, dry_run: bool) -> None:
    """Keep only the newest `keep` archives in dest_dir; delete older ones."""
    if keep <= 0:
        return

    archives = sorted(
        (p for p in dest_dir.iterdir() if p.is_file() and p.name.endswith(".tar.gz")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    to_delete = archives[keep:]
    for archive in to_delete:
        if dry_run:
            logging.info("(dry-run) Would delete old archive: %s", archive)
        else:
            try:
                archive.unlink()
                logging.info("Deleted old archive: %s", archive)
            except Exception as exc:
                logging.warning("Failed to delete %s: %s", archive, exc)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
    )

    source = Path(args.log_dir)
    if not source.exists() or not source.is_dir():
        logging.error("Log directory does not exist or is not a directory: %s", source)
        return 2

    dest = Path(args.dest) if args.dest else source / "archive"

    archive_path = create_tar_archive(source, dest, args.dry_run, args.include)
    write_archive_log(dest, archive_path.name, args.dry_run)

    if args.keep is not None:
        logging.info("Keeping only the most recent %d archives in %s", args.keep, dest)
        cleanup_old_archives_by_count(dest, args.keep, args.dry_run)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
