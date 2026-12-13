"""Check that a finished run's results file is complete. Used by run_queue.ps1.

Prints one JSON line with a short summary and exits 0 if the file is fine,
or prints the problems and exits 1.
"""
import argparse
import json
import os
import sys

TRAIN_SIZE = 50000  # CIFAR-10 training set
NUM_CLASSES = 10

p = argparse.ArgumentParser()
p.add_argument('--res', required=True)
p.add_argument('--frac', type=float, required=True)
p.add_argument('--epochs', type=int, required=True, help='expected final-model epochs')
p.add_argument('--quoter', required=True, choices=['Auto', 'DRoP'])
p.add_argument('--k', type=int, default=1, help='query models used (DRoP only)')
p.add_argument('--pool', default=None, help='pool file (DRoP only)')
a = p.parse_args()

problems = []


def fail(msg):
    problems.append(msg)


try:
    with open(a.res) as f:
        res = json.load(f)
except Exception as e:  # missing, truncated or not JSON
    print(json.dumps({'ok': False, 'problems': [f'cannot read results: {e}']}))
    sys.exit(1)

summary = {}
if len(res) != 1:
    fail(f'expected 1 subset size in results, found {len(res)}')
else:
    size_key, r = next(iter(res.items()))
    size = int(size_key)
    if abs(size - a.frac * TRAIN_SIZE) > 1:
        fail(f'subset size {size} does not match density {a.frac}')
    m = r.get('metrics', {})
    for split in ('train', 'val', 'test'):
        n = len(m.get(split, {}))
        if n != a.epochs:
            fail(f'{split}: {n} epochs recorded, expected {a.epochs}')
    if len(r.get('idxs', [])) != size:
        fail('selected index list has wrong length')
    if r.get('final_epochs') != a.epochs:
        fail(f"final_epochs is {r.get('final_epochs')}, expected {a.epochs}")
    counts = r.get('class_counts', [])
    if len(counts) != NUM_CLASSES or sum(counts) != size:
        fail('class_counts missing or does not add up to the subset size')
    if 'time_final_s' not in r:
        fail('time_final_s missing')
    if a.quoter == 'DRoP':
        if len(r.get('query_seeds', [])) != a.k:
            fail(f"used {len(r.get('query_seeds', []))} query models, expected {a.k}")
        if len(r.get('query_recalls', [])) != NUM_CLASSES:
            fail('query_recalls missing')
        if a.pool:
            try:
                with open(a.pool) as f:
                    pool = json.load(f)
                if len(pool) < a.k:
                    fail(f'pool file has {len(pool)} members, expected at least {a.k}')
            except Exception as e:
                fail(f'cannot read pool file: {e}')
    else:
        if 'query_seeds' in r:
            fail('Random run unexpectedly used query models')

    # short summary of the last epoch, for the console and the manifest
    try:
        last = m['test'][str(a.epochs - 1)]
        recalls = [c['recall'] for c in last['classwise']]
        worst = min(range(NUM_CLASSES), key=lambda i: recalls[i])
        summary = {
            'test_acc': round(last['overall']['accuracy'], 4),
            'worst_recall': round(recalls[worst], 4),
            'worst_class': worst}
    except Exception as e:
        fail(f'last-epoch test metrics unreadable: {e}')

out = {'ok': not problems, **summary}
if problems:
    out['problems'] = problems
print(json.dumps(out))
sys.exit(0 if not problems else 1)
