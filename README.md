# Auditing DRoP: supplementary material

Supplementary material for the CS680 project report *Auditing DRoP: Are Worst-Class Gains Stable and Worth the Query Cost?*
It contains the code, configurations, seeds, raw results, query-model pools, quota vectors and the scripts that produce every table and figure in the report.
Model checkpoints (3.4 GB) are not included.

## Contents

| Path | What it is |
|---|---|
| `code/drop-data-pruning/` | The authors' code (https://github.com/avysogorets/drop-data-pruning, commit `11e02c0`, MIT license) with modifications for this project. `main_original.py` is the unchanged upstream `main.py`. |
| Project report (submitted separately) | Experimental methodology and limitations. |
| `code/changes_vs_upstream_11e02c0.diff` | Changes to the upstream implementation (`main.py`, `metrics.py`, `trainer.py`). New files (`tools/`, `tests/`, `main_original.py`) are included in full. |
| `code/requirements-freeze.txt` | `pip freeze` of the Python environment used for all runs. |
| `runs/res/` | Raw results: one JSON per final training (27 files), with per-epoch train/val/test metrics, class counts, DRoP query recalls, quotas and timing. |
| `runs/pool/` | Query-model pools, one per seed (5 query models each, 15 in total): per-epoch validation metrics and seeds of each member. |
| `runs/log/` | Training logs of every run. |
| `runs/manifest.csv` | One row per queued run: start/end time, exit status, SHA-256 of the results file, short summary. |
| `runs/analysis/` | Tables produced by `analyze.py` (`summary.md` is the readable overview). |
| `figures/` | The four report figures. |

## Settings

- CIFAR-10, VGG-16, `--auto_config` (SGD, momentum 0.9, batch 128, lr 0.1, weight decay 1e-4), Random scorer, single-round pruning (`--strategy 1`).
- Seeds 0, 1, 2. Densities d = 0.3, 0.5, 0.8 (Random and Random+DRoP with K = 5); K = 1 and 3 at d = 0.5; full data (d = 1.0).
- Query models: 16 epochs each; K = 1/3/5 use the first 1/3/5 members of the seed's pool.
- The main results in the report are at the last epoch of the final model, on the test half of the CIFAR-10 test set (last 500 images of each class). The first 500 images of each class are the validation half used for DRoP quotas.

Results file names follow the upstream `get_fileid`, e.g. `2_1_1_5_Random_DRoP_VGG16_CIFAR10_Linear_1.0_0.5_Auto` = seed 2, K = 5, Random scorer, DRoP quoter, d = 0.5. Random and full-data runs use the `Auto` quoter and K = 1. `runs/analysis/runs.csv` lists every file with its seed, method, K and d.

The seed-0 Random and seed-0 DRoP K = 1 runs at d = 0.5 were made in the pilot with the same configuration and were copied in, so `manifest.csv` has 25 rows for the 27 results files.

## Environment setup

Python 3.12 was used for the experiments.

Create and activate a Python 3.12 virtual environment before installing the recorded dependencies. From the repository root:

```bash
cd code
python -m pip install --extra-index-url https://download.pytorch.org/whl/cu118 -r requirements-freeze.txt
```

The recorded environment uses PyTorch with CUDA 11.8. Regenerating the tables and figures from the archived results does not require retraining the models.

## Reproducing the tables and figures

From the `code` folder, with the environment in `requirements-freeze.txt` (Python 3.12; numpy must stay at 1.26.4):

```
python -m drop-data-pruning.tools.analyze --runs ../runs
python -m drop-data-pruning.tools.make_figures --analysis ../runs/analysis --out ../figures
```

`analyze.py` checks every results file (complete, matches the manifest, DRoP quotas recomputed from the pool match the class counts used) and refuses to write if a check fails. Running it on this folder regenerates the CSV files in `runs/analysis/`.

Tests: `python drop-data-pruning/tests/test_analyze.py` (and `test_atomic_save.py`, `test_atomic_ckpt.py`).

## Re-running the experiments

One run, from the `code` folder (example: seed 0, DRoP with K = 5, d = 0.5):

```
python -m drop-data-pruning.main --auto_config --use_gpu --use_ckpt --query_pool --seed 0 --strategy 1 --model_name VGG16 --scorer_name Random --quoter_name DRoP --num_inits 5 --final_frac 0.5 --res_path <dir> --log_path <dir> --ckpt_path <dir> --pool_path <dir>
```

Use `--quoter_name Auto --num_inits 1` for Random. Without `--query_pool` the code behaves like upstream. Each final training took about 1.5 to 2 hours on an RTX 3060 laptop GPU (6 GB); a pool of five query models took 47 to 78 minutes.

