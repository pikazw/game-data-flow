import json
import subprocess
import sys


MANIFEST_SCRIPT = "scripts/manifest.py"


def run_manifest(directory, *arguments):
    return subprocess.run(
        [sys.executable, MANIFEST_SCRIPT, str(directory), *arguments],
        check=False,
        capture_output=True,
        text=True,
    )


def test_manifest_creates_sorted_json(tmp_path):
    source = tmp_path / "source"
    (source / "nested").mkdir(parents=True)
    (source / "zeta.txt").write_text("later", encoding="utf-8")
    (source / "nested" / "alpha.txt").write_text("first", encoding="utf-8")
    output = tmp_path / "source-manifest.json"

    result = run_manifest(source, "--output", str(output))

    assert result.returncode == 0
    manifest = json.loads(output.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["algorithm"] == "sha256"
    assert [entry["path"] for entry in manifest["files"]] == [
        "nested/alpha.txt",
        "zeta.txt",
    ]


def test_manifest_prints_json(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "sample.txt").write_text("sample", encoding="utf-8")

    result = run_manifest(source, "--json")

    assert result.returncode == 0
    manifest = json.loads(result.stdout)
    assert manifest["files"][0]["path"] == "sample.txt"
    assert len(manifest["files"][0]["sha256"]) == 64


def test_manifest_rejects_missing_directory(tmp_path):
    result = run_manifest(tmp_path / "missing")

    assert result.returncode != 0
    assert "not a directory" in result.stderr


def test_manifest_excludes_output_inside_source_across_resolved_paths(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "sample.txt").write_text("sample", encoding="utf-8")
    output = source / "manifest.json"
    output.write_text("old", encoding="utf-8")
    resolved_output = output.resolve()

    result = run_manifest(source, "--output", str(resolved_output))

    assert result.returncode == 0
    manifest = json.loads(output.read_text(encoding="utf-8"))
    assert [entry["path"] for entry in manifest["files"]] == ["sample.txt"]
