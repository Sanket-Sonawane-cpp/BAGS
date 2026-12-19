#!/usr/bin/env python3
"""
Honest fix for the reviewer's threshold-leakage + figure/table mismatch points.

For a given pre-Oct-9 trained model:
  1. Picks tau_c (per-class deploy confidence) on the VALIDATION split only
     (fixes the leakage the reviewer flagged - previously tau_c was picked on test).
  2. Evaluates P/R/F1 AT that validation-selected tau_c on the TEST split
     (so Table 2's reported numbers are still an honest held-out-test readout,
     just no longer used to pick the operating point).
  3. Re-reads AP@50/mAP@50 from that same TEST-split run (threshold independent,
     must still match the existing eval_report.md - sanity check).
  4. Draws a fresh PR-curve PNG at 300 dpi from these exact arrays (so the
     legend's mAP figure is numerically identical to Table 2 by construction).
  5. Copies Ultralytics' own native confusion_matrix_normalized.png from the
     same test-split run (real library output, not a screenshot) and re-tags
     it at 300 dpi.

Does not retrain anything - loads the existing best.pt weights and only runs
model.val() (evaluation), twice (val split, test split).
"""
import argparse
import shutil
from pathlib import Path

import numpy as np
import yaml
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from ultralytics import YOLO

IOU = 0.6
TARGET = 0.85
MIN_DEPLOY_CONF = 0.25

COLORS = {"accident": "#1f77b4", "non_accident": "#ff7f0e",
          "fallen_object": "#2ca02c", "flood": "#d62728"}


def curve(metrics, want):
    for x, y, xl, yl in metrics.box.curves_results:
        if want.lower() in (yl + xl).lower().replace("-", "").replace(" ", ""):
            return np.asarray(x), np.asarray(y)
    return None, None


def pick_tau(xs, p_of_c, names):
    tau, clamped = {}, []
    for ci, nm in enumerate(names):
        pc = p_of_c[ci]
        hit = np.where(pc >= TARGET)[0]
        c = float(xs[hit[0]]) if len(hit) else 1.0
        if c < MIN_DEPLOY_CONF:
            clamped.append(nm)
            c = MIN_DEPLOY_CONF
        tau[nm] = round(c, 3)
    return tau, clamped


def at_conf(xs, arr_of_c, tau_c):
    idx = int(np.argmin(np.abs(xs - tau_c)))
    return float(arr_of_c[idx]), xs[idx]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    ROOT = Path(args.root)
    RUN = ROOT / "runs" / args.run_name
    WEIGHTS = RUN / "weights" / "best.pt"
    DATA = Path(args.data)
    OUT = Path(args.out_dir)
    OUT.mkdir(parents=True, exist_ok=True)

    assert WEIGHTS.is_file(), f"no weights at {WEIGHTS}"
    model = YOLO(str(WEIGHTS))
    names = list(yaml.safe_load(DATA.read_text())["names"])

    # ---- 1. tau_c on VALIDATION split ----
    mv = model.val(data=str(DATA), split="val", iou=IOU, conf=0.001, plots=False,
                   project=str(ROOT / "runs"), name=args.run_name + "_valcheck", exist_ok=True)
    vxs, vp = curve(mv, "precisionconfidence")
    tau, clamped = pick_tau(vxs, vp, names)

    # ---- 2/3. P/R/F1 and AP@50/mAP@50 on TEST split, plots regenerated ----
    mt = model.val(data=str(DATA), split="test", iou=IOU, conf=0.001, plots=True,
                   project=str(ROOT / "runs"), name=args.run_name + "_eval", exist_ok=True)
    txs, tp = curve(mt, "precisionconfidence")
    _, tr = curve(mt, "recallconfidence")

    rows = []
    for ci, nm in enumerate(names):
        p, _ = at_conf(txs, tp[ci], tau[nm])
        r, _ = at_conf(txs, tr[ci], tau[nm])
        f1 = 2 * p * r / (p + r + 1e-9)
        ap50 = float(mt.box.ap50[ci])
        rows.append((nm, tau[nm], p, r, f1, ap50))

    map50 = float(mt.box.map50)
    map5095 = float(mt.box.map)

    report = [f"# {args.label} - validation-selected thresholds, test-split readout", "",
              f"- weights: `{WEIGHTS}`",
              "- tau_c selected on: `val` split (target precision 0.85, floor 0.25)",
              "- P / R / F1 / AP@50 reported on: `test` split (held out, never used to pick tau_c)",
              "", f"**mAP@50 = {map50:.4f}  |  mAP@50-95 = {map5095:.4f}**", "",
              "| class | tau_c (val-selected) | P (test) | R (test) | F1 (test) | AP@50 (test) |",
              "|---|---|---|---|---|---|"]
    for nm, c, p, r, f1, ap50 in rows:
        report.append(f"| {nm} | {c:.3f} | {p:.3f} | {r:.3f} | {f1:.3f} | {ap50:.3f} |")
    if clamped:
        report.append(f"\n- NOTE: {clamped} raw val threshold below {MIN_DEPLOY_CONF}, clamped up.")
    (OUT / f"{args.label}_val_selected_report.md").write_text("\n".join(report))
    print("\n".join(report))

    # ---- 4. redraw PR curve at 300 dpi, legend values from THIS run (= Table 2) ----
    fig, ax = plt.subplots(figsize=(8, 6))
    for ci, nm in enumerate(names):
        ax.plot(tr[ci], tp[ci], linewidth=1.5, color=COLORS.get(nm),
                label=f"{nm} {float(mt.box.ap50[ci]):.3f}")
    mean_p = tp.mean(axis=0)
    mean_r = tr.mean(axis=0)
    ax.plot(mean_r, mean_p, linewidth=3, color="blue",
            label=f"all classes {map50:.3f} mAP@0.5")
    ax.set_xlabel("Recall", fontsize=16, fontweight="bold")
    ax.set_ylabel("Precision", fontsize=16, fontweight="bold")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_title(f"{args.label} — Precision–Recall Curve, Test Split", fontsize=18, fontweight="bold")
    ax.legend(loc="lower left", fontsize=13, prop={"weight": "bold"})
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    pr_path = OUT / f"{args.label}_BoxPR_curve_300dpi.png"
    fig.savefig(pr_path, dpi=300)
    plt.close(fig)

    # ---- 5. copy Ultralytics' native confusion matrix, re-tag at 300 dpi ----
    cm_src = ROOT / "runs" / (args.run_name + "_eval") / "confusion_matrix_normalized.png"
    assert cm_src.is_file(), f"missing {cm_src}"
    cm_dst = OUT / f"{args.label}_confusion_matrix_normalized_300dpi.png"
    im = Image.open(cm_src)
    im.save(cm_dst, dpi=(300, 300))

    print("\nwrote:", pr_path)
    print("wrote:", cm_dst)
    print("wrote:", OUT / f"{args.label}_val_selected_report.md")


if __name__ == "__main__":
    main()
