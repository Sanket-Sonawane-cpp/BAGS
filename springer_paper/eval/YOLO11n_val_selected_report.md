# YOLO11n - validation-selected thresholds, test-split readout

- weights: `C:\Users\avadhi\Desktop\hazard_compare\runs\hazard_v2_y11n\weights\best.pt`
- tau_c selected on: `val` split (target precision 0.85, floor 0.25)
- P / R / F1 / AP@50 reported on: `test` split (held out, never used to pick tau_c)

**mAP@50 = 0.8446  |  mAP@50-95 = 0.6138**

| class | tau_c (val-selected) | P (test) | R (test) | F1 (test) | AP@50 (test) |
|---|---|---|---|---|---|
| accident | 0.364 | 0.778 | 0.869 | 0.821 | 0.875 |
| non_accident | 0.458 | 0.870 | 0.575 | 0.692 | 0.734 |
| fallen_object | 0.394 | 0.846 | 0.674 | 0.750 | 0.775 |
| flood | 0.250 | 0.956 | 1.000 | 0.978 | 0.995 |

- NOTE: ['flood'] raw val threshold below 0.25, clamped up.