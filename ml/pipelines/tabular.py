"""Leakage-aware baseline trainers for externally acquired research datasets."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Evaluation:
    precision: float
    recall: float
    f1: float
    roc_auc: float | None
    pr_auc: float | None
    confusion_matrix: list[list[int]]
    samples_train: int
    samples_test: int


def train_classifier(csv_path: Path, label_column: str, model_path: Path, group_column: str | None = None, seed: int = 42) -> Evaluation:
    """Fit a deterministic logistic-regression baseline without feature leakage.

    Inputs must be extracted feature records, never executable samples. If a group
    column is present, no group appears in both train and test partitions.
    """
    import joblib
    import pandas as pd
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
    from sklearn.model_selection import GroupShuffleSplit, train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    frame = pd.read_csv(csv_path)
    if label_column not in frame:
        raise ValueError(f"Missing label column: {label_column}")
    labels = frame.pop(label_column)
    groups = frame.pop(group_column) if group_column and group_column in frame else None
    features = frame.drop(columns=[column for column in frame if column.lower() in {"sha256", "md5", "path", "filename"}], errors="ignore")
    if features.empty or labels.nunique() != 2:
        raise ValueError("Baseline classifier requires non-empty features and exactly two label values.")
    if groups is not None:
        train_index, test_index = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=seed).split(features, labels, groups))
    else:
        train_index, test_index = train_test_split(range(len(features)), test_size=.2, random_state=seed, stratify=labels)
    numeric = features.select_dtypes(include="number").columns.tolist()
    categorical = [column for column in features.columns if column not in numeric]
    processor = ColumnTransformer([("numeric", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric), ("categorical", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore"))]), categorical)])
    pipeline = Pipeline([("features", processor), ("model", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed))])
    pipeline.fit(features.iloc[train_index], labels.iloc[train_index])
    prediction = pipeline.predict(features.iloc[test_index]); probability = pipeline.predict_proba(features.iloc[test_index])[:, 1]
    result = Evaluation(float(precision_score(labels.iloc[test_index], prediction, zero_division=0)), float(recall_score(labels.iloc[test_index], prediction, zero_division=0)), float(f1_score(labels.iloc[test_index], prediction, zero_division=0)), float(roc_auc_score(labels.iloc[test_index], probability)), float(average_precision_score(labels.iloc[test_index], probability)), confusion_matrix(labels.iloc[test_index], prediction).tolist(), len(train_index), len(test_index))
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "label_column": label_column, "metrics": asdict(result), "limitations": "Baseline feature-record classifier. Scores are investigative leads, not malware determinations."}, model_path)
    model_path.with_suffix(".metrics.json").write_text(json.dumps(asdict(result), indent=2), encoding="utf-8")
    return result
