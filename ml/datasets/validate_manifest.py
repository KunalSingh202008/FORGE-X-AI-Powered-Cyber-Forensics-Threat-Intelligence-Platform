"""Dataset manifest validation and optional SHA-256 verification."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_manifest(path: Path) -> list[str]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    required = {"name", "version", "source_url", "license"}
    missing = required - manifest.keys()
    errors = [f"Missing required field: {key}" for key in sorted(missing)]
    if "sha256" in manifest and len(manifest["sha256"]) != 64:
        errors.append("sha256 must contain 64 hexadecimal characters")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--file", type=Path)
    arguments = parser.parse_args()
    problems = validate_manifest(arguments.manifest)
    if arguments.file:
        expected = json.loads(arguments.manifest.read_text(encoding="utf-8")).get("sha256")
        actual = file_sha256(arguments.file)
        if expected and expected.lower() != actual:
            problems.append("File checksum does not match manifest")
    if problems:
        raise SystemExit("\n".join(problems))
    print("Manifest is valid")
