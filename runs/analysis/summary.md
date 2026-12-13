# DRoP audit: analysis summary

Generated 2026-12-13 09:24. All test numbers are at the **last epoch** of the final model. Accuracies in %. "worst" = lowest per-class recall.

Checks passed: 27 results files complete; 27 subsets have the right size, no duplicate and no out-of-range index; 25 runs match manifest.csv; 15 DRoP runs match the recomputed quota (largest random top-up 3 images in one class).

## 1. Every run

| d | method | seed | avg | worst | worst class | recall gap | recall SD | time (min) |
|---|---|---|---|---|---|---|---|---|
| 0.3 | Random | 0 | 87.48 | 77.2 | cat | 0.170 | 0.062 | 88 |
| 0.3 | Random | 1 | 87.52 | 76.4 | cat | 0.186 | 0.057 | 88 |
| 0.3 | Random | 2 | 87.22 | 74.6 | cat | 0.196 | 0.066 | 88 |
| 0.3 | DRoP K=5 | 0 | 87.48 | 78.4 | cat | 0.182 | 0.049 | 146 |
| 0.3 | DRoP K=5 | 1 | 87.60 | 73.0 | cat | 0.208 | 0.054 | 163 |
| 0.3 | DRoP K=5 | 2 | 87.02 | 81.0 | cat | 0.114 | 0.037 | 168 |
| 0.5 | Random | 0 | 89.70 | 77.8 | cat | 0.186 | 0.055 | 93 |
| 0.5 | Random | 1 | 90.92 | 79.6 | cat | 0.160 | 0.053 | 103 |
| 0.5 | Random | 2 | 90.20 | 80.0 | cat | 0.156 | 0.052 | 93 |
| 0.5 | DRoP K=1 | 0 | 89.66 | 83.6 | cat | 0.116 | 0.037 | 117 |
| 0.5 | DRoP K=1 | 1 | 88.10 | 74.6 | frog | 0.226 | 0.058 | 98 |
| 0.5 | DRoP K=1 | 2 | 89.24 | 71.6 | cat | 0.242 | 0.062 | 101 |
| 0.5 | DRoP K=3 | 0 | 89.30 | 84.0 | cat | 0.112 | 0.037 | 128 |
| 0.5 | DRoP K=3 | 1 | 89.22 | 79.0 | cat | 0.148 | 0.041 | 116 |
| 0.5 | DRoP K=3 | 2 | 90.20 | 84.0 | cat | 0.106 | 0.033 | 132 |
| 0.5 | DRoP K=5 | 0 | 89.48 | 78.6 | cat | 0.166 | 0.044 | 148 |
| 0.5 | DRoP K=5 | 1 | 90.40 | 80.2 | cat | 0.160 | 0.042 | 146 |
| 0.5 | DRoP K=5 | 2 | 90.14 | 83.0 | cat | 0.130 | 0.037 | 169 |
| 0.8 | Random | 0 | 92.14 | 81.8 | cat | 0.148 | 0.049 | 100 |
| 0.8 | Random | 1 | 92.32 | 84.4 | cat | 0.124 | 0.041 | 99 |
| 0.8 | Random | 2 | 92.26 | 83.4 | cat | 0.120 | 0.038 | 99 |
| 0.8 | DRoP K=5 | 0 | 92.48 | 85.4 | cat | 0.116 | 0.033 | 157 |
| 0.8 | DRoP K=5 | 1 | 92.70 | 82.8 | cat | 0.142 | 0.039 | 146 |
| 0.8 | DRoP K=5 | 2 | 92.10 | 82.6 | cat | 0.140 | 0.040 | 178 |
| 1.0 | Full | 0 | 92.12 | 84.6 | dog | 0.114 | 0.042 | 117 |
| 1.0 | Full | 1 | 92.76 | 85.8 | cat | 0.108 | 0.041 | 193 |
| 1.0 | Full | 2 | 93.06 | 82.2 | cat | 0.154 | 0.044 | 154 |

## 2. Mean ± SD over seeds (paper in last columns)

| d | method | n | avg | worst | paper avg | paper worst |
|---|---|---|---|---|---|---|
| 0.3 | Random | 3 | 87.41 ± 0.16 | 76.1 ± 1.3 | – | – |
| 0.3 | DRoP K=5 | 3 | 87.37 ± 0.31 | 77.5 ± 4.1 | – | – |
| 0.5 | Random | 3 | 90.27 ± 0.61 | 79.1 ± 1.2 | 89.6 | 80.1 |
| 0.5 | DRoP K=1 | 3 | 89.00 ± 0.81 | 76.6 ± 6.2 | 89.5 | 85.9 |
| 0.5 | DRoP K=3 | 3 | 89.57 ± 0.54 | 82.3 ± 2.9 | 89.5 | 85.9 |
| 0.5 | DRoP K=5 | 3 | 90.01 ± 0.47 | 80.6 ± 2.2 | 89.5 | 85.9 |
| 0.8 | Random | 3 | 92.24 ± 0.09 | 83.2 ± 1.3 | – | – |
| 0.8 | DRoP K=5 | 3 | 92.43 ± 0.30 | 83.6 ± 1.6 | – | – |
| 1.0 | Full | 3 | 92.65 ± 0.48 | 84.2 ± 1.8 | 92.8 | 84.8 |

## 3. Paired difference DRoP − Random (same seed)

| d | K | n | Δavg mean ± SD | Δworst mean ± SD | Δworst min … max | Δgap mean ± SD | same worst class | paper Δworst |
|---|---|---|---|---|---|---|---|---|
| 0.3 | 5 | 3 | -0.04 ± 0.14 | +1.40 ± 4.90 | -3.4 … +6.4 | -0.016 ± 0.057 | 3/3 | – |
| 0.5 | 1 | 3 | -1.27 ± 1.42 | -2.53 ± 7.41 | -8.4 … +5.8 | +0.027 ± 0.085 | 2/3 | +5.8 |
| 0.5 | 3 | 3 | -0.70 ± 0.89 | +3.20 ± 3.47 | -0.6 … +6.2 | -0.045 ± 0.031 | 3/3 | +5.8 |
| 0.5 | 5 | 3 | -0.27 ± 0.23 | +1.47 ± 1.33 | +0.6 … +3.0 | -0.015 ± 0.014 | 3/3 | +5.8 |
| 0.8 | 5 | 3 | +0.19 ± 0.30 | +0.40 ± 2.80 | -1.6 … +3.6 | +0.002 ± 0.029 | 3/3 | – |

Per seed:

| d | K | seed | Δavg | Δworst | Δgap |
|---|---|---|---|---|---|
| 0.3 | 5 | 0 | +0.00 | +1.2 | +0.012 |
| 0.3 | 5 | 1 | +0.08 | -3.4 | +0.022 |
| 0.3 | 5 | 2 | -0.20 | +6.4 | -0.082 |
| 0.5 | 1 | 0 | -0.04 | +5.8 | -0.070 |
| 0.5 | 1 | 1 | -2.82 | -5.0 | +0.066 |
| 0.5 | 1 | 2 | -0.96 | -8.4 | +0.086 |
| 0.5 | 3 | 0 | -0.40 | +6.2 | -0.074 |
| 0.5 | 3 | 1 | -1.70 | -0.6 | -0.012 |
| 0.5 | 3 | 2 | +0.00 | +4.0 | -0.050 |
| 0.5 | 5 | 0 | -0.22 | +0.8 | -0.020 |
| 0.5 | 5 | 1 | -0.52 | +0.6 | +0.000 |
| 0.5 | 5 | 2 | -0.06 | +3.0 | -0.026 |
| 0.8 | 5 | 0 | +0.34 | +3.6 | -0.032 |
| 0.8 | 5 | 1 | +0.38 | -1.6 | +0.018 |
| 0.8 | 5 | 2 | -0.16 | -0.8 | +0.020 |

## 4. Compared with Full (no pruning), same seed

Full and the pruned runs of a seed start from the same model weights.

| d | method | n | Δavg vs Full | Δworst vs Full |
|---|---|---|---|---|
| 0.3 | Random | 3 | -5.24 ± 0.60 | -8.1 ± 1.1 |
| 0.3 | DRoP K=5 | 3 | -5.28 ± 0.71 | -6.7 ± 5.8 |
| 0.5 | Random | 3 | -2.37 ± 0.51 | -5.1 ± 2.5 |
| 0.5 | DRoP K=1 | 3 | -3.65 ± 1.11 | -7.6 ± 5.7 |
| 0.5 | DRoP K=3 | 3 | -3.07 ± 0.40 | -1.9 ± 4.4 |
| 0.5 | DRoP K=5 | 3 | -2.64 ± 0.28 | -3.6 ± 3.8 |
| 0.8 | Random | 3 | -0.41 ± 0.41 | -1.0 ± 2.0 |
| 0.8 | DRoP K=5 | 3 | -0.22 ± 0.67 | -0.6 ± 2.1 |

**How much of the worst-class loss DRoP wins back.** Random loses (Full − Random) on the worst class; DRoP gains (DRoP − Random). Recovered = mean gain / mean loss over the seeds that have all three runs. 100% = as good as Full; above 100% = better than Full.

| d | K | seeds | Random loss | DRoP gain | recovered | per seed | paper |
|---|---|---|---|---|---|---|---|
| 0.3 | 5 | 3 | 8.1 | +1.4 | 17% | s0: 16%, s1: -36%, s2: 84% | – |
| 0.5 | 1 | 3 | 5.1 | -2.5 | -50% | s0: 85%, s1: -81%, s2: -382% | 123% |
| 0.5 | 3 | 3 | 5.1 | +3.2 | 63% | s0: 91%, s1: -10%, s2: 182% | 123% |
| 0.5 | 5 | 3 | 5.1 | +1.5 | 29% | s0: 12%, s1: 10%, s2: 136% | 123% |
| 0.8 | 5 | 3 | 1.0 | +0.4 | 40% | s0: 129%, s1: -114%, s2: – | – |

Per-seed ratios are unstable when the loss is small; read the pooled column first.

## 5. Per-class recall change DRoP − Random, mean over seeds (points)

| d | K | n | plane | car | bird | cat | deer | dog | frog | horse | ship | truck |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.3 | 5 | 3 | -2.9 | -3.5 | +5.2 | +1.4 | +0.1 | +4.9 | -2.5 | -0.5 | -0.0 | -2.6 |
| 0.5 | 1 | 3 | -0.1 | +0.1 | +5.5 | +1.3 | -2.1 | +3.3 | -9.2 | -3.2 | -4.7 | -3.7 |
| 0.5 | 3 | 3 | -1.5 | -1.9 | +3.2 | +3.2 | +0.0 | +2.5 | -4.5 | -2.1 | -2.7 | -3.3 |
| 0.5 | 5 | 3 | -1.8 | -1.1 | +2.7 | +1.5 | +0.0 | +3.6 | -2.5 | -2.3 | -1.5 | -1.3 |
| 0.8 | 5 | 3 | +0.7 | -1.0 | +0.0 | +0.4 | -0.1 | +3.1 | -1.9 | +0.5 | +0.1 | +0.0 |

## 6. DRoP quota (images kept per class) from the query pool, d = 0.5

Other densities are in `quotas.csv`. Random keeps about 2500 per class at d = 0.5.

| seed | K | plane | car | bird | cat | deer | dog | frog | horse | ship | truck | query cost (min) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 2119 | 2045 | 5000 | 4530 | 1825 | 3824 | 1266 | 1119 | 1315 | 1948 | 22 |
| 0 | 3 | 2238 | 1290 | 3645 | 4177 | 2595 | 3914 | 1137 | 1807 | 2223 | 1968 | 39 |
| 0 | 5 | 1892 | 984 | 3966 | 3638 | 2247 | 4442 | 1335 | 2316 | 2238 | 1935 | 58 |
| 1 | 1 | 1986 | 2282 | 3783 | 5000 | 1838 | 4481 | 507 | 3297 | 865 | 950 | 10 |
| 1 | 3 | 2237 | 1547 | 3531 | 3218 | 2505 | 5000 | 1241 | 3034 | 1064 | 1616 | 28 |
| 1 | 5 | 2067 | 1278 | 3716 | 3134 | 2305 | 4836 | 2085 | 2350 | 1913 | 1309 | 47 |
| 2 | 1 | 2213 | 3023 | 4427 | 1853 | 2393 | 4139 | 1672 | 2933 | 1079 | 1259 | 13 |
| 2 | 3 | 2432 | 2606 | 3437 | 3583 | 2703 | 3277 | 2252 | 2363 | 914 | 1427 | 43 |
| 2 | 5 | 2144 | 2324 | 3418 | 3495 | 2585 | 3558 | 2585 | 2243 | 1089 | 1555 | 78 |

## 7. Quota stability

MAD = mean over classes of |difference in images kept|. ρ = Spearman rank correlation of the 10 class quotas. Each row averages over seeds (within seed) or seed pairs (across seeds).

| d | comparison | n | MAD mean | MAD max | ρ mean | ρ min |
|---|---|---|---|---|---|---|
| 0.3 | K=1 vs K=3 (same seed) | 3 | 373 | 423 | 0.77 | 0.68 |
| 0.3 | K=1 vs K=5 (same seed) | 3 | 414 | 467 | 0.57 | 0.44 |
| 0.3 | K=3 vs K=5 (same seed) | 3 | 187 | 262 | 0.84 | 0.79 |
| 0.3 | K=1: across seeds | 3 | 480 | 524 | 0.61 | 0.47 |
| 0.3 | K=3: across seeds | 3 | 397 | 402 | 0.76 | 0.73 |
| 0.3 | K=5: across seeds | 3 | 296 | 382 | 0.76 | 0.59 |
| 0.5 | K=1 vs K=3 (same seed) | 3 | 576 | 607 | 0.77 | 0.68 |
| 0.5 | K=1 vs K=5 (same seed) | 3 | 678 | 777 | 0.57 | 0.44 |
| 0.5 | K=3 vs K=5 (same seed) | 3 | 291 | 376 | 0.84 | 0.79 |
| 0.5 | K=1: across seeds | 3 | 772 | 835 | 0.61 | 0.47 |
| 0.5 | K=3: across seeds | 3 | 586 | 658 | 0.76 | 0.73 |
| 0.5 | K=5: across seeds | 3 | 493 | 636 | 0.76 | 0.59 |
| 0.8 | K=1 vs K=3 (same seed) | 3 | 563 | 668 | 0.72 | 0.59 |
| 0.8 | K=1 vs K=5 (same seed) | 3 | 777 | 915 | 0.46 | 0.43 |
| 0.8 | K=3 vs K=5 (same seed) | 3 | 394 | 614 | 0.84 | 0.82 |
| 0.8 | K=1: across seeds | 3 | 766 | 917 | 0.50 | 0.22 |
| 0.8 | K=3: across seeds | 3 | 675 | 860 | 0.72 | 0.66 |
| 0.8 | K=5: across seeds | 3 | 577 | 824 | 0.76 | 0.59 |

## 8. Epoch rule sensitivity (post-hoc)

Sections 1-7 use the last epoch. Here the same comparison is repeated with the epoch chosen on the **validation** half: highest validation average accuracy, or highest validation worst-class recall (ties: latest epoch). Test numbers never choose the epoch. "mean of last 5" averages the test numbers of the last 5 epochs (a stability check, not one model).

| d | K | rule | Δworst seed by seed | Δworst mean ± SD | positive | Δavg mean ± SD |
|---|---|---|---|---|---|---|
| 0.3 | 5 | last epoch (main) | +1.2 / -3.4 / +6.4 | +1.40 ± 4.90 | 2/3 | -0.04 ± 0.14 |
| 0.3 | 5 | best val avg | +1.2 / -3.4 / +7.6 | +1.80 ± 5.52 | 2/3 | -0.30 ± 0.02 |
| 0.3 | 5 | best val worst | +3.4 / +1.0 / +6.2 | +3.53 ± 2.60 | 3/3 | +0.03 ± 0.59 |
| 0.3 | 5 | mean of last 5 | -0.6 / -3.2 / +5.8 | +0.67 ± 4.63 | 1/3 | -0.14 ± 0.25 |
| 0.5 | 1 | last epoch (main) | +5.8 / -5.0 / -8.4 | -2.53 ± 7.41 | 1/3 | -1.27 ± 1.42 |
| 0.5 | 1 | best val avg | +6.4 / +2.4 / -7.2 | +0.53 ± 6.99 | 2/3 | -0.96 ± 1.14 |
| 0.5 | 1 | best val worst | +5.6 / +1.0 / -2.2 | +1.47 ± 3.92 | 2/3 | -0.95 ± 1.84 |
| 0.5 | 1 | mean of last 5 | +5.8 / -5.1 / -9.0 | -2.77 ± 7.68 | 1/3 | -1.20 ± 1.34 |
| 0.5 | 3 | last epoch (main) | +6.2 / -0.6 / +4.0 | +3.20 ± 3.47 | 2/3 | -0.70 ± 0.89 |
| 0.5 | 3 | best val avg | +6.6 / +0.2 / +4.6 | +3.80 ± 3.27 | 3/3 | -0.21 ± 0.39 |
| 0.5 | 3 | best val worst | +5.0 / +1.8 / +3.2 | +3.33 ± 1.60 | 3/3 | -0.78 ± 1.40 |
| 0.5 | 3 | mean of last 5 | +5.5 / -0.4 / +4.4 | +3.17 ± 3.14 | 2/3 | -0.61 ± 0.72 |
| 0.5 | 5 | last epoch (main) | +0.8 / +0.6 / +3.0 | +1.47 ± 1.33 | 3/3 | -0.27 ± 0.23 |
| 0.5 | 5 | best val avg | +3.0 / +0.2 / +4.2 | +2.47 ± 2.05 | 3/3 | +0.02 ± 0.20 |
| 0.5 | 5 | best val worst | +3.2 / +1.0 / +2.0 | +2.07 ± 1.10 | 3/3 | -0.77 ± 0.83 |
| 0.5 | 5 | mean of last 5 | +3.0 / +0.6 / +3.8 | +2.45 ± 1.68 | 3/3 | -0.13 ± 0.21 |
| 0.8 | 5 | last epoch (main) | +3.6 / -1.6 / -0.8 | +0.40 ± 2.80 | 1/3 | +0.19 ± 0.30 |
| 0.8 | 5 | best val avg | +4.4 / +0.6 / +0.8 | +1.93 ± 2.14 | 3/3 | +0.19 ± 0.39 |
| 0.8 | 5 | best val worst | +3.4 / +2.4 / -1.6 | +1.40 ± 2.65 | 2/3 | +0.02 ± 0.73 |
| 0.8 | 5 | mean of last 5 | +3.2 / +1.0 / -1.5 | +0.92 ± 2.34 | 2/3 | +0.04 ± 0.38 |

Mean over seeds of each method under each rule:

| d | method | rule | n | avg | worst |
|---|---|---|---|---|---|
| 0.3 | Random | last epoch (main) | 3 | 87.41 ± 0.16 | 76.1 ± 1.3 |
| 0.3 | Random | best val avg | 3 | 87.41 ± 0.18 | 75.5 ± 2.3 |
| 0.3 | Random | best val worst | 3 | 86.91 ± 0.49 | 75.8 ± 1.1 |
| 0.3 | Random | mean of last 5 | 3 | 87.43 ± 0.14 | 76.2 ± 1.4 |
| 0.3 | DRoP K=5 | last epoch (main) | 3 | 87.37 ± 0.31 | 77.5 ± 4.1 |
| 0.3 | DRoP K=5 | best val avg | 3 | 87.11 ± 0.18 | 77.3 ± 4.1 |
| 0.3 | DRoP K=5 | best val worst | 3 | 86.94 ± 0.17 | 79.3 ± 1.9 |
| 0.3 | DRoP K=5 | mean of last 5 | 3 | 87.30 ± 0.39 | 76.9 ± 3.6 |
| 0.5 | Random | last epoch (main) | 3 | 90.27 ± 0.61 | 79.1 ± 1.2 |
| 0.5 | Random | best val avg | 3 | 90.04 ± 0.33 | 79.1 ± 0.6 |
| 0.5 | Random | best val worst | 3 | 89.76 ± 1.00 | 80.3 ± 0.8 |
| 0.5 | Random | mean of last 5 | 3 | 90.22 ± 0.52 | 79.3 ± 1.0 |
| 0.5 | DRoP K=1 | last epoch (main) | 3 | 89.00 ± 0.81 | 76.6 ± 6.2 |
| 0.5 | DRoP K=1 | best val avg | 3 | 89.08 ± 0.86 | 79.6 ± 6.6 |
| 0.5 | DRoP K=1 | best val worst | 3 | 88.81 ± 0.83 | 81.8 ± 3.2 |
| 0.5 | DRoP K=1 | mean of last 5 | 3 | 89.01 ± 0.83 | 76.5 ± 6.7 |
| 0.5 | DRoP K=3 | last epoch (main) | 3 | 89.57 ± 0.54 | 82.3 ± 2.9 |
| 0.5 | DRoP K=3 | best val avg | 3 | 89.83 ± 0.32 | 82.9 ± 2.9 |
| 0.5 | DRoP K=3 | best val worst | 3 | 88.98 ± 0.42 | 83.7 ± 0.9 |
| 0.5 | DRoP K=3 | mean of last 5 | 3 | 89.61 ± 0.41 | 82.4 ± 2.7 |
| 0.5 | DRoP K=5 | last epoch (main) | 3 | 90.01 ± 0.47 | 80.6 ± 2.2 |
| 0.5 | DRoP K=5 | best val avg | 3 | 90.06 ± 0.41 | 81.5 ± 2.0 |
| 0.5 | DRoP K=5 | best val worst | 3 | 88.99 ± 0.22 | 82.4 ± 0.5 |
| 0.5 | DRoP K=5 | mean of last 5 | 3 | 90.09 ± 0.43 | 81.7 ± 1.8 |
| 0.8 | Random | last epoch (main) | 3 | 92.24 ± 0.09 | 83.2 ± 1.3 |
| 0.8 | Random | best val avg | 3 | 92.23 ± 0.18 | 82.3 ± 1.3 |
| 0.8 | Random | best val worst | 3 | 91.86 ± 0.63 | 83.9 ± 2.2 |
| 0.8 | Random | mean of last 5 | 3 | 92.27 ± 0.10 | 82.4 ± 1.4 |
| 0.8 | DRoP K=5 | last epoch (main) | 3 | 92.43 ± 0.30 | 83.6 ± 1.6 |
| 0.8 | DRoP K=5 | best val avg | 3 | 92.42 ± 0.29 | 84.2 ± 1.3 |
| 0.8 | DRoP K=5 | best val worst | 3 | 91.88 ± 0.52 | 85.3 ± 0.5 |
| 0.8 | DRoP K=5 | mean of last 5 | 3 | 92.31 ± 0.36 | 83.3 ± 0.9 |
| 1.0 | Full | last epoch (main) | 3 | 92.65 ± 0.48 | 84.2 ± 1.8 |
| 1.0 | Full | best val avg | 3 | 92.71 ± 0.45 | 83.3 ± 0.6 |
| 1.0 | Full | best val worst | 3 | 92.21 ± 0.82 | 84.4 ± 1.6 |
| 1.0 | Full | mean of last 5 | 3 | 92.72 ± 0.40 | 84.1 ± 0.4 |

## 9. DRoP with different K, compared directly (same seed and d, last epoch)

| d | comparison | n | Δworst seed by seed | Δworst mean ± SD | Δavg mean ± SD |
|---|---|---|---|---|---|
| 0.5 | K=1 − K=3 | 3 | s0 -0.4 / s1 -4.4 / s2 -12.4 | -5.73 ± 6.11 | -0.57 ± 0.81 |
| 0.5 | K=1 − K=5 | 3 | s0 +5.0 / s1 -5.6 / s2 -11.4 | -4.00 ± 8.32 | -1.01 ± 1.24 |
| 0.5 | K=3 − K=5 | 3 | s0 +5.4 / s1 -1.2 / s2 +1.0 | +1.73 ± 3.36 | -0.43 ± 0.66 |

K=1 and K=3 use the first 1 and 3 models of the same 5-model pool, so their quotas are not independent of the K=5 quota.

## 10. Class difficulty: query models vs. Full model (post-hoc)

Query = mean validation recall of the first K query models (what DRoP uses). Full = test recall of the Full run of the same seed, last epoch. ρ = Spearman over the 10 classes. A diagnostic only; it does not feed back into any quota.

| seed | K | ρ | query: hardest 4 | Full: hardest 4 |
|---|---|---|---|---|
| 0 | 1 | 0.52 | bird, cat, dog, plane | dog, cat, bird, deer |
| 1 | 1 | 0.76 | cat, dog, bird, horse | cat, bird, dog, horse |
| 2 | 1 | 0.19 | bird, dog, car, horse | cat, bird, dog, truck |
| 0 | 3 | 0.74 | cat, dog, bird, deer | dog, cat, bird, deer |
| 1 | 3 | 0.89 | dog, bird, cat, horse | cat, bird, dog, horse |
| 2 | 3 | 0.56 | cat, bird, dog, deer | cat, bird, dog, truck |
| 0 | 5 | 0.77 | dog, bird, cat, horse | dog, cat, bird, deer |
| 1 | 5 | 0.85 | dog, bird, cat, horse | cat, bird, dog, horse |
| 2 | 5 | 0.54 | dog, cat, bird, frog | cat, bird, dog, truck |

## 11. Cost

Work in full-data epochs = images seen / 50,000: final model d × epochs, plus 1 per query-model epoch (query models train on the full set). Minutes = query + final as measured on a shared laptop GPU, so they are noisy. With the code's schedule d × epochs ≈ 80(1 + d), so with K 16-epoch query models Random+DRoP does less work than Full (160) only if d < 1 − 0.2K.

| d | method | n | epochs | final work | query work | total work | vs Full | minutes mean (min–max) | avg | worst |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.3 | Random | 3 | 346 | 103.8 | 0 | 103.8 | 65% | 88 (88–88) | 87.41 | 76.1 |
| 0.3 | DRoP K=5 | 3 | 346 | 103.8 | 80 | 183.8 | 115% | 159 (146–168) | 87.37 | 77.5 |
| 0.5 | Random | 3 | 240 | 120.0 | 0 | 120.0 | 75% | 96 (93–103) | 90.27 | 79.1 |
| 0.5 | DRoP K=1 | 3 | 240 | 120.0 | 16 | 136.0 | 85% | 105 (98–117) | 89.00 | 76.6 |
| 0.5 | DRoP K=3 | 3 | 240 | 120.0 | 48 | 168.0 | 105% | 125 (116–132) | 89.57 | 82.3 |
| 0.5 | DRoP K=5 | 3 | 240 | 120.0 | 80 | 200.0 | 125% | 154 (146–169) | 90.01 | 80.6 |
| 0.8 | Random | 3 | 180 | 144.0 | 0 | 144.0 | 90% | 99 (99–100) | 92.24 | 83.2 |
| 0.8 | DRoP K=5 | 3 | 180 | 144.0 | 80 | 224.0 | 140% | 161 (146–178) | 92.43 | 83.6 |
| 1.0 | Full | 3 | 160 | 160.0 | 0 | 160.0 | 100% | 155 (117–193) | 92.65 | 84.2 |

## 12. Repo DRoP quota vs. exact Eq. (1)

Ideal = exact water-filling of Eq. (1) with the same recalls, no rounding. Repo = the released quoter before the random top-up; it differs by int() rounding and because `quoters/drop.py` removes classes from `active_classes` while looping over it. Shortfall = images the quoter leaves unassigned (filled at random by the code).

- Largest per-class difference over the 15 settings with a trained DRoP run: 2.0 images (d=0.5, seed 0, K=1).
- Largest per-class difference over the 12 quota-only settings (no final model trained): 1167.5 images (d=0.8, seed 1, K=1).

| d | K | seed | trained | saturated (ideal) | max abs diff | sum abs diff | shortfall |
|---|---|---|---|---|---|---|---|
| 0.3 | 1 | 0 | no | – | 1.0 | 6.0 | 6 |
| 0.3 | 1 | 1 | no | – | 0.9 | 4.0 | 4 |
| 0.3 | 1 | 2 | no | – | 0.9 | 5.0 | 5 |
| 0.3 | 3 | 0 | no | – | 1.0 | 4.0 | 4 |
| 0.3 | 3 | 1 | no | – | 1.5 | 7.0 | 7 |
| 0.3 | 3 | 2 | no | – | 1.0 | 7.0 | 7 |
| 0.3 | 5 | 0 | yes | – | 0.8 | 4.0 | 4 |
| 0.3 | 5 | 1 | yes | – | 2.0 | 5.0 | 5 |
| 0.3 | 5 | 2 | yes | – | 1.0 | 5.0 | 5 |
| 0.5 | 1 | 0 | yes | bird | 2.0 | 9.0 | 9 |
| 0.5 | 1 | 1 | yes | cat | 1.8 | 11.0 | 11 |
| 0.5 | 1 | 2 | yes | – | 1.9 | 9.0 | 9 |
| 0.5 | 3 | 0 | yes | – | 1.1 | 6.0 | 6 |
| 0.5 | 3 | 1 | yes | dog | 1.6 | 7.0 | 7 |
| 0.5 | 3 | 2 | yes | – | 1.3 | 6.0 | 6 |
| 0.5 | 5 | 0 | yes | – | 1.3 | 7.0 | 7 |
| 0.5 | 5 | 1 | yes | – | 1.0 | 7.0 | 7 |
| 0.5 | 5 | 2 | yes | – | 1.2 | 4.0 | 4 |
| 0.8 | 1 | 0 | no | bird, cat, dog | 1.7 | 8.0 | 8 |
| 0.8 | 1 | 1 | no | car, bird, cat, dog, horse | 1167.5 | 2328.1 | 7 |
| 0.8 | 1 | 2 | no | car, bird, dog, horse | 302.5 | 951.7 | 7 |
| 0.8 | 3 | 0 | no | bird, cat, dog | 1.9 | 10.0 | 10 |
| 0.8 | 3 | 1 | no | bird, cat, dog, horse | 474.2 | 1346.5 | 7 |
| 0.8 | 3 | 2 | no | bird, cat, dog | 1.9 | 9.0 | 9 |
| 0.8 | 5 | 0 | yes | bird, cat, dog | 1.7 | 9.0 | 9 |
| 0.8 | 5 | 1 | yes | bird, cat, dog | 1.9 | 11.0 | 11 |
| 0.8 | 5 | 2 | yes | bird, cat, dog | 1.5 | 7.0 | 7 |
