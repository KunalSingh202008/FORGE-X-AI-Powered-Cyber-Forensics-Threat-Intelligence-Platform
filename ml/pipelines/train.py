from __future__ import annotations

import argparse
from pathlib import Path

from ml.pipelines.tabular import train_classifier

parser = argparse.ArgumentParser(description="Train a reproducible FORGE-X tabular baseline.")
parser.add_argument("dataset", type=Path)
parser.add_argument("--label", required=True)
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--group")
args = parser.parse_args()
print(train_classifier(args.dataset, args.label, args.output, args.group))
