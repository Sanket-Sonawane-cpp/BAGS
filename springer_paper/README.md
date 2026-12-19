# Springer paper — reviewer-fix artifacts (branch `springerbags`)

This branch holds everything needed to reproduce and continue the fixes made in
response to the Reviewer #2 / Reviewer #4 comments on Paper ID 450
("Multi-Class Road Hazard Detection System for Vehicles with Smart Navigation",
i-TRANS 2027). It is a snapshot, not the app code — `lib/`, `server/`, etc. are
unchanged from `sankets_branch`, which this branch was created from.

## Layout

```
springer_paper/
  paper/                     Paper.tex, ref.bib, svproc.cls, Figures/, Reviewer_Comments.md,
                             Paper_ID_450_P2P_Response_Sheet.docx
  eval/                      scripts that re-derive Table 2 / Fig. 2 from the weights below
    YOLO26n_val_selected_report.md / YOLO11n_val_selected_report.md
                             the corrected (validation-split) tau_c + P/R/F1/AP@50 numbers
    yolo26n_results/         full test-split eval images for the run Table 2/Fig. 2 come
    yolo11n_results/         from: BoxPR/F1/P/R curves, confusion matrices (raw Ultralytics
                             output, not the bold-title versions in paper/Figures/), and
                             val_batch*_labels.jpg / val_batch*_pred.jpg (ground truth vs.
                             actual model predictions on sample test images)
  weights/
    yolo26n/                best.pt + exports (onnx/tflite/torchscript), eval_report.md
                             (original, leaky-threshold result — kept for comparison)
      training_artifacts/    args.yaml (hyperparams), labels.jpg (class distribution),
                             results.csv + results.png (training curves, real logged data),
                             train_batch*.jpg (sample augmented training batches)
    yolo11n/                same layout as yolo26n/
```

`paper/Paper.tex` compiles standalone with `pdflatex, bibtex, pdflatex, pdflatex`
(needs `svproc.cls` and `ref.bib` alongside it, figures in `Figures/`).

## What was fixed (see `paper/Reviewer_Comments.md` for the full writeup)

1. **τc was leaking test-split info.** Per-class deployment thresholds were
   being picked on the test split (see `weights/*/eval_report.md`, which is the
   old, leaky result). They're now picked on the **validation** split and
   applied unchanged to the held-out test split — see
   `eval/YOLO26n_val_selected_report.md` / `eval/YOLO11n_val_selected_report.md`
   for the corrected numbers, which are what Table 2 in the paper now reports.
2. **Fig. 1 referenced an undefined equation** (`Eq. (??)`) for pass-end
   localisation. A real equation (mean of pass-end sightings) is now defined in
   Section 3.2 of `Paper.tex` and cross-referenced correctly.
3. **The conclusion's "62 m → 7.5 m" localisation claim wasn't shown anywhere
   in the evaluation.** A "Localisation" paragraph was added to Section 5.2
   with the full derivation (62 m naive → 17 m after one pass → 7.5 m after
   four passes), matching an earlier, longer project report's own analysis.
4. **Fig. 2's legend mAP (0.841/0.852) didn't match Table 2 (0.845/0.855).**
   Fig. 2 was regenerated directly from the same evaluation run behind Table 2
   (`eval/combined_eval.py`), so they now agree exactly, at 300 dpi.
5. **Bibliography style** switched from a generic numbered style to Springer's
   `splncs04` (LNCS), per the formatting comment.

## Reproducing the validation-split re-evaluation

No retraining needed — `eval/combined_eval.py` just re-runs `model.val()` on
the existing weights, once on `val` (to pick τc) and once on `test` (to read
P/R/F1/AP@50 at that τc), then redraws the PR-curve figure from the same run:

```bash
pip install ultralytics matplotlib pyyaml pillow numpy
python eval/combined_eval.py \
  --root <path-with-runs/hazard_v2_y26n/weights/best.pt-and-a-data/hazard_v2-dataset> \
  --run-name hazard_v2_y26n \
  --data <path-to-data.yaml> \
  --label YOLO26n \
  --out-dir eval/fixed_figs
```

Same invocation with `--run-name hazard_v2_y11n --label YOLO11n` for the other
model. `eval/confmat_bold.py` (same arguments) regenerates the bold-titled
confusion matrix from the same weights.

**Note:** `--root` must contain `runs/<run-name>/weights/best.pt` and `--data`
must point at a `data.yaml` for a dataset laid out as `train/`, `val/`,
`test/` each with `images/`+`labels/`, 4 classes
(`accident, non_accident, fallen_object, flood`). The dataset itself
(~1 GB, 14,659 images) is **not** included in this branch — it's built from
Roboflow exports plus the STURM-FloodDepth flooded-cars set, both cited in
`paper/Paper.tex`'s Experimental Work section; rebuild it from those sources
and the clean-road negatives described there.

## Weights

| Model | File | Size | Notes |
|---|---|---|---|
| YOLO26n | `weights/yolo26n/best.pt` | ~10.5 MB | trained 2026-09-25, used for all paper results |
| YOLO11n | `weights/yolo11n/best.pt` | ~5.5 MB | trained 2026-10-02, used for all paper results |

Both also have ONNX/TorchScript (and YOLO26n has TFLite) exports, matching the
sizes quoted in the paper's Experimental Work section (9.8 MB / 10.6 MB
deployed exports).

**Note on `weights/yolo26n/training_artifacts/results.png`:** the original
training run for YOLO26n never saved this plot (only `results.csv`, the raw
per-epoch log). It was reconstructed here by plotting that same real
`results.csv` data — no numbers were invented, it just wasn't rendered as an
image at training time the way YOLO11n's was.
