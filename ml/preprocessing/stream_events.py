"""Chunked CSV event reader for large LANL/CIC-style logs."""
from __future__ import annotations

import csv
from collections.abc import Iterator
from pathlib import Path


def event_chunks(path: Path, chunk_size: int = 100_000) -> Iterator[list[dict[str, str]]]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    with path.open("r", newline="", encoding="utf-8", errors="replace") as source:
        reader = csv.DictReader(source)
        buffer: list[dict[str, str]] = []
        for row in reader:
            buffer.append(row)
            if len(buffer) == chunk_size:
                yield buffer
                buffer = []
        if buffer:
            yield buffer
