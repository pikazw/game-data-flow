import subprocess
import sys


MANIFEST_SCRIPT = "scripts/manifest.py"
VERIFY_SCRIPT = "scripts/verify_manifest.py"


def create_manifest(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "alpha.txt").write_text("alpha", encoding="utf-8")
    (source / "beta.txt").write_text("beta", encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    subprocess.run(
        [sys.executable, MANIFEST_SCRIPT, str(source), "--output", str(manifest)],
        check=True,
        capture_output=True,
        text=True,
    )
    return source, manifest


def run_verify(manifest, root):
    return subprocess.run(
        [sys.executable, VERIFY_SCRIPT, str(manifest), "--root", str(root)],
        check=False,
        capture_output=True,
        text=True,
    )


def test_verify_accepts_matching_files(tmp_path):
    source, manifest = create_manifest(tmp_path)

    result = run_verify(manifest, source)

    assert result.returncode == 0
    assert result.stdout.strip() == "verified 2 files"


def test_verify_fails_when_file_is_missing(tmp_path):
    source, manifest = create_manifest(tmp_path)
    (source / "alpha.txt").unlink()

    result = run_verify(manifest, source)

    assert result.returncode != 0
    assert "missing: alpha.txt" in result.stderr


def test_verify_fails_when_file_is_tampered(tmp_path):
    source, manifest = create_manifest(tmp_path)
    (source / "beta.txt").write_text("changed", encoding="utf-8")

    result = run_verify(manifest, source)

    assert result.returncode != 0
    assert "hash mismatch: beta.txt" in result.stderr


def test_verify_matches_manifest_inside_root_across_resolved_paths(tmp_path):
    source, manifest = create_manifest(tmp_path)
    internal_manifest = source / "manifest.json"
    internal_manifest.write_text(
        manifest.read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    result = run_verify(internal_manifest, source)

    assert result.returncode == 0
    assert result.stdout.strip() == "verified 2 files"
