# Log Archive Tool

A small CLI tool that archives a log directory into a timestamped `tar.gz` file and records the archive event in `archive.log`.

## Requirements

- Python 3.8+ (should work on Windows, macOS, and Linux)
- A directory containing log files to archive

## Usage

```powershell
python archive_logs.py <log-directory>
```

### Options

- `--dest <dir>` — destination directory to store archives (default: `<log-dir>/archive`)
- `--include <pattern>` — only include files matching this glob pattern (can be repeated), e.g. `--include "*.log"`
- `--keep <N>` — keep only the most recent N archives (delete older ones)
- `--dry-run` — show what would happen without writing any files
- `--verbose` — enable verbose logging output

### Example

Archive all `.log` files in a directory and keep only the latest 3 archives:

```powershell
python archive_logs.py C:\temp\logs --include "*.log" --keep 3
```

## Output

By default, the script creates:

- A tarball named like `logs_archive_YYYYMMDD_HHMMSS.tar.gz` in the destination folder
- An `archive.log` file in the destination folder, with a timestamped record of each archive run

## Notes

- If the destination directory does not exist, the script creates it.
- The tool skips adding the archive directory itself when archiving.

Project URL : https://roadmap.sh/projects/log-archive-tool