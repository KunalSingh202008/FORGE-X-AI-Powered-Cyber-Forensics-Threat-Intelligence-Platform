import csv
import io
import json
from datetime import UTC, datetime
from typing import Iterator


TIMESTAMP_FIELDS = ("timestamp", "time", "datetime", "event_time", "date")


def normalize_timestamp(row: dict[str, object]) -> datetime | None:
    for field in TIMESTAMP_FIELDS:
        value = row.get(field)
        if value in (None, ""):
            continue
        try:
            if isinstance(value, (int, float)) or str(value).replace(".", "", 1).isdigit():
                return datetime.fromtimestamp(float(value), UTC)
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
        except ValueError:
            continue
    return None


def normalized_rows(content: bytes, filename: str) -> Iterator[dict[str, object]]:
    text = content.decode("utf-8", errors="replace")
    if filename.lower().endswith((".json", ".jsonl", ".ndjson")):
        source = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        source = csv.DictReader(io.StringIO(text))
    for row in source:
        if not isinstance(row, dict):
            continue
        timestamp = normalize_timestamp(row)
        if timestamp is None:
            continue
        actor = row.get("user") or row.get("username") or row.get("src_user") or row.get("account")
        target = row.get("host") or row.get("destination") or row.get("dst") or row.get("computer")
        outcome = row.get("outcome") or row.get("result") or row.get("status")
        event_type = str(row.get("event_type") or row.get("event") or row.get("type") or "unclassified")[:120]
        yield {"occurred_at": timestamp, "event_type": event_type, "actor": str(actor)[:255] if actor else None, "target": str(target)[:255] if target else None, "outcome": str(outcome)[:80] if outcome else None, "summary": f"{event_type}: {actor or 'unknown actor'} → {target or 'unknown target'}", "raw": row}
