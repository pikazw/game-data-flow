#!/usr/bin/env python3
"""Verify files against a manifest created by manifest.py."""

import argparse
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_expected_path(path_text):
    pure_path = PurePosixPath(path_text)
    if (
        not path_text
        or pure_path.is_absolute()
        or any(part in ("", ".", "..") for part in pure_path.parts)
    ):
        raise ValueError(f"unsafe manifest path: {path_text}")
    return Path(*pure_path.parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="manifest file")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("."),
        help="directory to verify; defaults to the current directory",
    )
    args = parser.parse_args()

    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"cannot read manifest: {error}", file=sys.stderr)
        return 1

    if manifest.get("schema_version") != 1:
        print("unsupported manifest schema", file=sys.stderr)
        return 1
    if manifest.get("algorithm") != "sha256":
        print("unsupported manifest algorithm", file=sys.stderr)
        return 1
    if not isinstance(manifest.get("files"), list):
        print("manifest has no file list", file=sys.stderr)
        return 1
    try:
        resolved_root = args.root.resolve()
        manifest_relative_path = args.manifest.resolve().relative_to(resolved_root)
    except (OSError, ValueError):
        manifest_relative_path = None

    errors = []
    expected_paths = set()
    for item in manifest["files"]:
        try:
            relative_path = validate_expected_path(item["path"])
        except (KeyError, TypeError, ValueError) as error:
            errors.append(str(error))
            continue

        if relative_path.as_posix() in expected_paths:
            errors.append(f"duplicate manifest path: {relative_path.as_posix()}")
            continue
        expected_paths.add(relative_path.as_posix())

        path = args.root / relative_path
        if not path.exists():
            errors.append(f"missing: {relative_path.as_posix()}")
            continue
        if path.is_symlink() or not path.is_file():
            errors.append(f"not a regular file: {relative_path.as_posix()}")
            continue

        try:
            size = path.stat().st_size
            digest = hash_file(path)
        except OSError as error:
            errors.append(f"unreadable {relative_path.as_posix()}: {error}")
            continue

        if size != item.get("size"):
            errors.append(f"size mismatch: {relative_path.as_posix()}")
        if digest != item.get("sha256"):
            errors.append(f"hash mismatch: {relative_path.as_posix()}")

    resolved_root = args.root.resolve()
    actual_paths = {
        path.relative_to(resolved_root).as_posix()
        for path in resolved_root.rglob("*")
        if path.is_file() and not path.is_symlink()
    }
    if manifest_relative_path is not None:
        actual_paths.discard(manifest_relative_path.as_posix())
    for path_text in sorted(actual_paths - expected_paths):
        errors.append(f"unexpected file: {path_text}")

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1

    print(f"verified {len(expected_paths)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
