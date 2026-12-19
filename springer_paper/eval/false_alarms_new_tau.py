#!/usr/bin/env python3
"""Recompute clean-road false-alarm rate on TEST split using the NEW
validation-selected deploy thresholds (tau_c), since the false-alarm rate
depends on tau_c and the thresholds changed."""
import argparse
from pathlib import Path
from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True)
ap.add_argument("--run-name", required=True)
ap.add_argument("--data-dir", required=True)   # dir containing test/images, test/labels
ap.add_argument("--names", nargs="+", required=True)
ap.add_argument("--tau", nargs="+", type=float, required=True)  # same order as --names
args = ap.parse_args()

ROOT = Path(args.root)
WEIGHTS = ROOT / "runs" / args.run_name / "weights" / "best.pt"
tdir = Path(args.data_dir) / "test"
tau = dict(zip(args.names, args.tau))

model = YOLO(str(WEIGHTS))
by_stem = {p.stem: p for p in (tdir / "images").iterdir()}
negs = [by_stem[p.stem] for p in (tdir / "labels").glob("*.txt")
        if p.stem in by_stem and not p.read_text().strip()]

fired = 0
for res in model.predict(negs, conf=0.001, verbose=False, stream=True):
    if res.boxes is not None and any(
        float(b.conf) >= tau.get(args.names[int(b.cls)], 1.0) for b in res.boxes
    ):
        fired += 1
print(f"false alarms: {fired}/{len(negs)} = {fired/len(negs):.1%}")
