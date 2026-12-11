"""Streaming-compatible anomaly baseline for LANL/CIC-style feature records."""
from __future__ import annotations

from pathlib import Path


def train_isolation_forest(csv_path: Path, feature_columns: list[str], model_path: Path, sample_rows: int = 200_000, seed: int = 42) -> dict[str, int | str]:
    import joblib
    import pandas as pd
    from sklearn.ensemble import IsolationForest

    chunks = pd.read_csv(csv_path, usecols=feature_columns, chunksize=50_000)
    frames = []; seen = 0
    for chunk in chunks:
        frames.append(chunk); seen += len(chunk)
        if seen >= sample_rows: break
    if not frames: raise ValueError("No event records available")
    features = pd.concat(frames, ignore_index=True).iloc[:sample_rows].fillna(0)
    model = IsolationForest(contamination="auto", random_state=seed, n_jobs=-1).fit(features)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": feature_columns, "limitations": "Unsupervised anomaly scores require investigator review and threshold validation."}, model_path)
    return {"sample_rows": len(features), "feature_count": len(feature_columns), "model": "IsolationForest"}
