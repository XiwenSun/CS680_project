"""Print the results-file id main.py would use for each queue run. Used by run_queue.ps1
to check that its own file names match (e.g. density 1.0 must be '1.0', not '1').

Each --spec is "seed,K,quoter,final_frac", with final_frac given exactly as the queue
passes it to main.py. Values get the same types as main.py's argparse; settings the
queue does not pass are main.py's defaults / auto_config for VGG16 (CIFAR10).

Run from the Project folder:
    .venv\\Scripts\\python -m drop-data-pruning.tools.fileid --spec 0,5,DRoP,0.5
"""
import argparse
import importlib
import os
import sys
from types import SimpleNamespace

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)
_utils = importlib.import_module('drop-data-pruning.utils')


def fileid(seed, k, quoter, frac):
    args = SimpleNamespace(
        seed=int(seed), strategy=1, iterations=1, num_inits=int(k),
        scorer_name='Random', quoter_name=quoter, model_name='VGG16',
        dataset_name='CIFAR10', scheduler_name='Linear', start_frac=1.0,
        final_frac=float(frac), diversifier_name='Auto')
    return _utils.get_fileid(args)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--spec', action='append', required=True)
    a = p.parse_args(argv)
    for spec in a.spec:
        print(fileid(*spec.split(',')))


if __name__ == '__main__':
    main()
