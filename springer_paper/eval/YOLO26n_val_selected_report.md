# YOLO26n - validation-selected thresholds, test-split readout

- weights: `C:\Users\avadhi\Desktop\HazardNet\runs\hazard_v2_y26n\weights\best.pt`
- tau_c selected on: `val` split (target precision 0.85, floor 0.25)
- P / R / F1 / AP@50 reported on: `test` split (held out, never used to pick tau_c)

**mAP@50 = 0.8548  |  mAP@50-95 = 0.6234**

| class | tau_c (val-selected) | P (test) | R (test) | F1 (test) | AP@50 (test) |
|---|---|---|---|---|---|
| accident | 0.365 | 0.820 | 0.859 | 0.839 | 0.903 |
| non_accident | 0.429 | 0.862 | 0.596 | 0.704 | 0.746 |
| fallen_object | 0.436 | 0.830 | 0.672 | 0.742 | 0.775 |
| flood | 0.250 | 0.989 | 1.000 | 0.994 | 0.995 |

- NOTE: ['flood'] raw val threshold below 0.25, clamped up.