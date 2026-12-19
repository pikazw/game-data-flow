#!/usr/bin/env python3
"""Generate a SHA256 manifest for files in a directory."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_entries(root, excluded_relative_path=None):
    entries = []
    for current_directory, directory_names, file_names in os.walk(root):
        current_path = Path(current_directory)
        directory_names[:] = sorted(
            name
            for name in directory_names
            if not (current_path / name).is_symlink()
        )
        for file_name in sorted(file_names):
            path = current_path / file_name
            if excluded_relative_path is not None and path.relative_to(root) == excluded_relative_path:
                continue
            if not path.is_file() or path.is_symlink():
                continue
            entries.append(
                {
                    "path": path.relative_to(root).as_posix(),
                    "size": path.stat().st_size,
                    "sha256": hash_file(path),
                }
            )
    return entries


def sort_entries(entries):
    return sorted(entries, key=lambda entry: entry["path"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory to inventory")
    parser.add_argument("--output", type=Path, help="manifest output file")
    parser.add_argument("--json", action="store_true", help="write JSON to stdout")
    args = parser.parse_args()

    root = args.directory
    if not root.is_dir():
        parser.error(f"not a directory: {root}")

    resolved_root = root.resolve()
    output_path = args.output.resolve() if args.output else None
    try:
        excluded_relative_path = output_path.relative_to(resolved_root) if output_path else None
    except ValueError:
        excluded_relative_path = None
    entries = sort_entries(build_entries(resolved_root, excluded_relative_path))
    manifest = {
        "schema_version": 1,
        "algorithm": "sha256",
        "files": entries,
    }
    serialized = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(serialized, encoding="utf-8")
        print(f"wrote {len(entries)} entries to {args.output}")
    elif args.json:
        sys.stdout.write(serialized)
    else:
        for entry in entries:
            print(f"{entry['sha256']}  {entry['path']}")


if __name__ == "__main__":
    main()
