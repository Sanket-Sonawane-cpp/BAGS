#!/usr/bin/env python3
"""Re-plot the confusion matrix (same data/settings as Table 2 / combined_eval.py:
test split, iou=0.6, conf=0.001) with our own matplotlib heatmap so the title can
be bold, matching the PR-curve figure's title style. No screenshot, real data."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    from ultralytics import YOLO

    ROOT = Path(args.root)
    WEIGHTS = ROOT / "runs" / args.run_name / "weights" / "best.pt"
    OUT = Path(args.out_dir)
    OUT.mkdir(parents=True, exist_ok=True)
    names = list(yaml.safe_load(Path(args.data).read_text())["names"])

    model = YOLO(str(WEIGHTS))
    m = model.val(data=args.data, split="test", iou=0.6, conf=0.001, plots=True,
                  workers=0, project=str(ROOT / "runs"),
                  name=args.run_name + "_cmbold", exist_ok=True)

    cm = m.confusion_matrix.matrix  # (nc+1) x (nc+1), rows/cols = classes + background
    labels = names + ["background"]
    with np.errstate(invalid="ignore", divide="ignore"):
        normed = cm / cm.sum(axis=0, keepdims=True)
    normed = np.nan_to_num(normed)

    fig, ax = plt.subplots(figsize=(6.0, 5.0))
    im = ax.imshow(normed, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=90)
    ax.set_yticklabels(labels)
    ax.set_xlabel("True", fontsize=12, fontweight="bold")
    ax.set_ylabel("Predicted", fontsize=12, fontweight="bold")
    ax.set_title(f"{args.label} — Confusion Matrix, Test Split",
                 fontsize=14, fontweight="bold")
    for i in range(len(labels)):
        for j in range(len(labels)):
            v = normed[i, j]
            if v > 0.005:
                ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                        color="white" if v > 0.5 else "black", fontsize=8)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    out = OUT / f"{args.label}_confusion_matrix_normalized_300dpi.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    main()
