"""Analysis of the audit runs.

RQ1: paired DRoP vs Random (same seed, same density), seed-level and mean/SD.
RQ2: DRoP class quotas from the first K = 1/3/5 query models of each seed's
     pool, computed with the repo's own DRoP quoter (no training needed).
Full = Random scorer at d=1.0 (no pruning): compared with the pruned runs of the
     same seed, and used for "how much of Random's worst-class loss DRoP wins back".

All test metrics are taken at the LAST epoch of the final model.
Sections 8-12 of summary.md (added after the report draft, post-hoc) are extra checks:
  8  the same paired comparison under other epoch rules chosen on the VALIDATION half
  9  DRoP with different K compared directly (same seed, same d)
  10 class difficulty seen by the query models vs. by the Full model
  11 cost in full-data epochs and minutes
  12 the repo's DRoP quota vs. an exact water-filling of Eq. (1)

Reads  <runs>/res/*.json, <runs>/pool/*.json, <runs>/manifest.csv (if present).
Writes <runs>/analysis/ only. Nothing else is modified.
If any check fails, it prints the problem, writes nothing and exits 1.

Run from the Project folder:
    .venv\\Scripts\\python -m drop-data-pruning.tools.analyze --runs runs/main
"""
import argparse
import csv
import glob
import importlib
import itertools
import json
import os
import re
import statistics
import sys
import warnings
from datetime import datetime

from scipy.stats import spearmanr

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)
_drop = importlib.import_module('drop-data-pruning.quoters.drop')

CLASSES = ['plane', 'car', 'bird', 'cat', 'deer', 'dog', 'frog', 'horse', 'ship', 'truck']
NUM_CLASSES = 10
TRAIN_SIZE = 50000          # CIFAR-10 training set
TRAIN_PER_CLASS = 5000
QUOTA_KS = (1, 3, 5)
QUOTA_DENSITIES = (0.3, 0.5, 0.8)
# Paper, CIFAR-10 / VGG-16, (average acc, worst-class acc) in %
PAPER = {0.5: {'Random': (89.6, 80.1), 'DRoP': (89.5, 85.9)},
         1.0: {'Full': (92.8, 84.8)}}
METHOD_RANK = {'Random': 0, 'DRoP': 1, 'Full': 2}

# seed_strategy_iterations_numinits_scorer_quoter_model_dataset_scheduler_startfrac_finalfrac_diversifier
NAME_RE = re.compile(
    r'^(?P<seed>\d+)_(?P<strategy>\d+)_(?P<iters>\d+)_(?P<inits>\d+)_(?P<scorer>[^_]+)_'
    r'(?P<quoter>[^_]+)_(?P<model>[^_]+)_(?P<dataset>[^_]+)_(?P<sched>[^_]+)_'
    r'(?P<start>[\d.]+)_(?P<final>[\d.]+)_(?P<div>[^_]+)\.json$')


class AnalysisError(Exception):
    pass


# ---------------------------------------------------------------- loading

def parse_name(fname):
    m = NAME_RE.match(os.path.basename(fname))
    if not m:
        raise AnalysisError(f'unrecognised results file name: {fname}')
    g = m.groupdict()
    if g['scorer'] != 'Random' or g['quoter'] not in ('Auto', 'DRoP'):
        raise AnalysisError(f'only Random/Auto and Random/DRoP runs are supported: {fname}')
    is_drop = g['quoter'] == 'DRoP'
    d = float(g['final'])
    if is_drop:
        method = 'DRoP'
    elif d == 1.0:
        method = 'Full'      # Random scorer keeping everything = no pruning
    else:
        method = 'Random'
    return {
        'seed': int(g['seed']),
        'method': method,
        'K': int(g['inits']) if is_drop else None,
        'd': d,
        'model': g['model'],
        'dataset': g['dataset'],
        'name': os.path.basename(fname)[:-len('.json')]}


def load_run(path):
    """Read one results file and check it is complete. Returns a run dict."""
    info = parse_name(path)
    where = os.path.basename(path)
    try:
        with open(path) as f:
            res = json.load(f)
    except Exception as e:
        raise AnalysisError(f'{where}: cannot read ({e})')
    if len(res) != 1:
        raise AnalysisError(f'{where}: expected 1 subset size, found {len(res)}')
    size_key, r = next(iter(res.items()))
    S = int(size_key)
    if S != round(info['d'] * TRAIN_SIZE):
        raise AnalysisError(f'{where}: subset size {S} does not match density {info["d"]}')
    E = r.get('final_epochs')
    test = r.get('metrics', {}).get('test', {})
    if not E or len(test) != E or str(E - 1) not in test:
        raise AnalysisError(f'{where}: incomplete, {len(test)} test epochs recorded, final_epochs={E}')
    last = test[str(E - 1)]
    classwise = last.get('classwise', [])
    if len(classwise) != NUM_CLASSES:
        raise AnalysisError(f'{where}: last epoch has {len(classwise)} classes')
    counts = r.get('class_counts', [])
    if len(counts) != NUM_CLASSES or sum(counts) != S:
        raise AnalysisError(f'{where}: class_counts missing or does not add up to {S}')
    if any(len(test.get(str(e), {}).get('classwise', [])) != NUM_CLASSES for e in range(E)):
        raise AnalysisError(f'{where}: test metrics incomplete for some epoch')
    val = r['metrics'].get('val', {})
    if len(val) != E or any(len(val.get(str(e), {}).get('classwise', [])) != NUM_CLASSES for e in range(E)):
        raise AnalysisError(f'{where}: validation metrics incomplete ({len(val)} epochs, final_epochs={E})')
    idxs = r.get('idxs')
    if not isinstance(idxs, list) or len(idxs) != S:
        n = len(idxs) if isinstance(idxs, list) else 'no'
        raise AnalysisError(f'{where}: subset indices: {n} stored, expected {S}')
    if len(set(idxs)) != S:
        raise AnalysisError(f'{where}: subset indices contain duplicates')
    if min(idxs) < 0 or max(idxs) >= TRAIN_SIZE:
        raise AnalysisError(f'{where}: subset indices out of range 0..{TRAIN_SIZE - 1}')
    if 'time_final_s' not in r:
        raise AnalysisError(f'{where}: time_final_s missing')
    if info['method'] == 'DRoP':
        if len(r.get('query_seeds', [])) != info['K'] or 'time_query_s' not in r:
            raise AnalysisError(f'{where}: query model info missing or wrong K')
    recalls = [c['recall'] for c in classwise]
    return {**info,
            'S': S,
            'epoch': E - 1,
            'acc': last['overall']['accuracy'],
            'recalls': recalls,
            'counts': counts,
            'query_seeds': r.get('query_seeds', []),
            'time_final_s': r['time_final_s'],
            'time_query_s': r.get('time_query_s', 0.0),
            'val_series': _series(val, E),
            'test_series': _series(test, E)}


def _series(block, E):
    """[(overall accuracy, [10 class recalls]) for epoch 0 .. E-1]"""
    return [(block[str(e)]['overall']['accuracy'], [c['recall'] for c in block[str(e)]['classwise']])
            for e in range(E)]


def run_metrics(run):
    rec = run['recalls']
    w = min(range(NUM_CLASSES), key=lambda i: rec[i])  # first class on ties, like check_result.py
    return {
        'avg': run['acc'],
        'worst': rec[w],
        'worst_class': CLASSES[w],
        'gap': max(rec) - min(rec),
        'sd': statistics.pstdev(rec),      # spread across the 10 classes of one model
        'time_total_s': run['time_final_s'] + run['time_query_s']}


def load_pools(runs_dir):
    """{(dataset, model, seed): list of pool members}"""
    pools = {}
    for path in glob.glob(os.path.join(runs_dir, 'pool', 'pool_*_seed*_q*.json')):
        m = re.match(r'^pool_(?P<ds>[^_]+)_(?P<model>[^_]+)_seed(?P<seed>\d+)_q\d+\.json$',
                     os.path.basename(path))
        if not m:
            continue
        key = (m['ds'], m['model'], int(m['seed']))
        if key in pools:
            raise AnalysisError(f'more than one pool file for {key}')
        with open(path) as f:
            pools[key] = json.load(f)
    return pools


# ---------------------------------------------------------------- quotas

class _FullTrainSet:
    """Stand-in for the data object the DRoP quoter needs: the pool is the
    whole CIFAR-10 training set, 5000 images per class."""
    num_classes = NUM_CLASSES

    def get_pool_dataset(self, aug_key):
        return [(None, k) for k in range(NUM_CLASSES) for _ in range(TRAIN_PER_CLASS)]


def drop_counts(members, d):
    """Images per class DRoP asks for, exactly as main.py + get_idxs_from_scores
    compute it. The few images lost to int() are later filled at random by
    dosample(), so a run's real class_counts can be slightly higher."""
    S = round(d * TRAIN_SIZE)
    quoter = _drop.DRoP(quoter_metric='recall')
    quotas = quoter(data=_FullTrainSet(), metrics=[m['val'] for m in members], select_size=S)
    return [int(q * S) for q in quotas]


def check_counts(run, members):
    """The run's class_counts must equal the recomputed quota plus the random
    top-up, i.e. never below the quota and the extras add up to the leftover."""
    expected = drop_counts(members, run['d'])
    actual = run['counts']
    leftover = run['S'] - sum(expected)
    extra = [a - e for a, e in zip(actual, expected)]
    if min(extra) < 0 or sum(extra) != leftover:
        raise AnalysisError(
            f'{run["name"]}: recomputed DRoP quota does not match the run\n'
            f'  recomputed {expected}\n  actual     {actual}')
    return max(extra)


def mad(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def spearman(a, b):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')  # constant input: handled below as "no value"
        rho = spearmanr(a, b).statistic
    return None if rho != rho else float(rho)  # NaN when one vector is constant


# ---------------------------------------------------------------- summaries

def describe(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {'n': 0, 'mean': None, 'sd': None, 'min': None, 'max': None}
    return {'n': len(xs), 'mean': statistics.mean(xs),
            'sd': statistics.stdev(xs) if len(xs) > 1 else None,
            'min': min(xs), 'max': max(xs)}


def pair_runs(runs):
    """Each DRoP run against the Random run with the same seed and density."""
    randoms = {(r['seed'], r['d']): r for r in runs if r['method'] == 'Random'}
    pairs, notes = [], []
    for r in runs:
        if r['method'] != 'DRoP':
            continue
        base = randoms.get((r['seed'], r['d']))
        if base is None:
            notes.append(f'no Random run for seed {r["seed"]}, d={r["d"]}: '
                         f'{r["name"]} left unpaired')
            continue
        a, b = run_metrics(r), run_metrics(base)
        pairs.append({
            'd': r['d'], 'K': r['K'], 'seed': r['seed'],
            'd_avg': a['avg'] - b['avg'],
            'd_worst': a['worst'] - b['worst'],
            'd_gap': a['gap'] - b['gap'],
            'd_sd': a['sd'] - b['sd'],
            'same_worst_class': a['worst_class'] == b['worst_class'],
            'd_recalls': [x - y for x, y in zip(r['recalls'], base['recalls'])]})
    return pairs, notes


def compare_with_full(runs):
    """Each pruned run against the Full run of the same seed (same final-model init),
    and how much of Random's worst-class loss DRoP wins back."""
    fulls = {(r['dataset'], r['model'], r['seed']): r for r in runs if r['method'] == 'Full'}
    vs, notes = [], []
    for r in runs:
        if r['method'] == 'Full':
            continue
        f = fulls.get((r['dataset'], r['model'], r['seed']))
        if f is None:
            if fulls:
                notes.append(f'no Full run for seed {r["seed"]}: {r["name"]} not compared with Full')
            continue
        a, b = run_metrics(r), run_metrics(f)
        vs.append({'d': r['d'], 'method': r['method'], 'K': r['K'], 'seed': r['seed'],
                   'd_avg': a['avg'] - b['avg'], 'd_worst': a['worst'] - b['worst']})
    # recovered = mean(DRoP - Random) / mean(Full - Random), worst class, over seeds having all three
    by = {(v['d'], v['method'], v['K'], v['seed']): v for v in vs}
    recovery = []
    for d, K in sorted({(v['d'], v['K']) for v in vs if v['method'] == 'DRoP'}):
        seeds = sorted(s for (dd, m, k, s) in by if (dd, m, k) == (d, 'DRoP', K) and (d, 'Random', None, s) in by)
        if not seeds:
            continue
        loss = [-by[(d, 'Random', None, s)]['d_worst'] for s in seeds]           # Full - Random
        gain = [by[(d, 'DRoP', K, s)]['d_worst'] - by[(d, 'Random', None, s)]['d_worst'] for s in seeds]
        mean_loss = statistics.mean(loss)
        recovery.append({
            'd': d, 'K': K, 'seeds': seeds, 'loss': loss, 'gain': gain,
            'mean_loss': mean_loss, 'mean_gain': statistics.mean(gain),
            'recovered': statistics.mean(gain) / mean_loss if mean_loss > 0 else None,
            'per_seed': [g / l if l > 0 else None for g, l in zip(gain, loss)]})
    return vs, recovery, notes


def paper_recovery(d):
    p = PAPER.get(d, {})
    if 'DRoP' in p and 'Random' in p and 'Full' in PAPER.get(1.0, {}):
        loss = PAPER[1.0]['Full'][1] - p['Random'][1]
        return (p['DRoP'][1] - p['Random'][1]) / loss if loss > 0 else None
    return None


def quota_tables(pools, runs):
    """Quota counts per (seed, K, d) and the two kinds of comparison."""
    keys = sorted({(r['dataset'], r['model']) for r in runs})
    rows, comps = [], []
    for ds, model in keys:
        seeds = sorted(s for (pds, pm, s) in pools if (pds, pm) == (ds, model))
        table = {}
        for s in seeds:
            pool = pools[(ds, model, s)]
            for K in QUOTA_KS:
                if len(pool) < K:
                    continue
                cost = sum(m['train_time_s'] for m in pool[:K])
                for d in QUOTA_DENSITIES:
                    c = drop_counts(pool[:K], d)
                    table[(s, K, d)] = c
                    rows.append({'seed': s, 'K': K, 'd': d, 'counts': c, 'query_cost_s': cost})
        for d in QUOTA_DENSITIES:
            for s in seeds:          # same seed, different K
                for ka, kb in ((1, 5), (3, 5), (1, 3)):
                    if (s, ka, d) in table and (s, kb, d) in table:
                        a, b = table[(s, ka, d)], table[(s, kb, d)]
                        comps.append({'kind': 'within_seed', 'd': d, 'a': f'K={ka}', 'b': f'K={kb}',
                                      'seed_or_K': s, 'mad': mad(a, b), 'rho': spearman(a, b)})
            for K in QUOTA_KS:       # same K, different seeds
                for sa, sb in itertools.combinations(seeds, 2):
                    if (sa, K, d) in table and (sb, K, d) in table:
                        a, b = table[(sa, K, d)], table[(sb, K, d)]
                        comps.append({'kind': 'across_seeds', 'd': d, 'a': f'seed {sa}', 'b': f'seed {sb}',
                                      'seed_or_K': K, 'mad': mad(a, b), 'rho': spearman(a, b)})
    return rows, comps


def check_manifest(runs, runs_dir):
    """Our last-epoch numbers must equal what the queue recorded."""
    path = os.path.join(runs_dir, 'manifest.csv')
    if not os.path.isfile(path):
        return 0
    by_name = {r['name']: r for r in runs}
    checked = 0
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            if row.get('status') != 'done' or row['run'] not in by_name:
                continue
            m = run_metrics(by_name[row['run']])
            ok = (abs(round(m['avg'], 4) - float(row['test_acc'])) < 1e-9
                  and abs(round(m['worst'], 4) - float(row['worst_recall'])) < 1e-9
                  and m['worst_class'] == row['worst_class'])
            if not ok:
                raise AnalysisError(
                    f'{row["run"]}: differs from manifest ({m["avg"]:.4f}/{m["worst"]:.4f}/'
                    f'{m["worst_class"]} vs {row["test_acc"]}/{row["worst_recall"]}/{row["worst_class"]})')
            checked += 1
    return checked


# ---------------------------------------------------------------- extra checks (sections 8-12)

EPOCH_RULES = ('last', 'best_val_avg', 'best_val_worst', 'last5_mean')
LAST_N = 5
K_COMPARE = ((3, 5), (1, 5), (1, 3))


def pick_epoch(val_series, by):
    """Epoch with the best VALIDATION score (by='avg' accuracy or 'worst' class
    recall). On ties the latest such epoch wins."""
    best_e, best_v = None, None
    for e, (acc, rec) in enumerate(val_series):
        v = acc if by == 'avg' else min(rec)
        if best_v is None or v >= best_v:
            best_e, best_v = e, v
    return best_e


def rule_metrics(run, rule):
    """Test average and worst-class accuracy of one run under one epoch rule.
    Only validation numbers decide the epoch. last5_mean is the mean of the last
    5 epochs' test numbers (a stability check, not one model)."""
    ts = run['test_series']
    if rule == 'last5_mean':
        tail = ts[-LAST_N:]
        return {'epoch': f'last{len(tail)}',
                'avg': statistics.mean(acc for acc, _ in tail),
                'worst': statistics.mean(min(rec) for _, rec in tail)}
    if rule == 'last':
        e = len(ts) - 1
    elif rule == 'best_val_avg':
        e = pick_epoch(run['val_series'], 'avg')
    elif rule == 'best_val_worst':
        e = pick_epoch(run['val_series'], 'worst')
    else:
        raise ValueError(rule)
    acc, rec = ts[e]
    return {'epoch': e, 'avg': acc, 'worst': min(rec)}


def epoch_rule_tables(runs):
    """Run-level numbers under every rule, and DRoP - Random pairs under every rule."""
    rows = []
    by = {}
    for r in runs:
        for rule in EPOCH_RULES:
            m = rule_metrics(r, rule)
            rows.append({'d': r['d'], 'method': r['method'], 'K': r['K'], 'seed': r['seed'], 'rule': rule, **m})
            by[(r['d'], r['method'], r['K'], r['seed'], rule)] = m
        last, ref = by[(r['d'], r['method'], r['K'], r['seed'], 'last')], run_metrics(r)
        if last['avg'] != ref['avg'] or last['worst'] != ref['worst']:
            raise AnalysisError(f'{r["name"]}: last-epoch rule disagrees with the main analysis')
    pairs = []
    for r in runs:
        if r['method'] != 'DRoP':
            continue
        for rule in EPOCH_RULES:
            base = by.get((r['d'], 'Random', None, r['seed'], rule))
            if base is None:
                continue          # pair_runs() already notes the missing Random run
            a = by[(r['d'], 'DRoP', r['K'], r['seed'], rule)]
            pairs.append({'d': r['d'], 'K': r['K'], 'seed': r['seed'], 'rule': rule,
                          'd_avg': a['avg'] - base['avg'], 'd_worst': a['worst'] - base['worst']})
    return rows, pairs


def compare_k(runs):
    """DRoP with K=a minus DRoP with K=b, same seed and density, last epoch."""
    drops = {(r['d'], r['K'], r['seed']): r for r in runs if r['method'] == 'DRoP'}
    out, notes = [], []
    for (d, K, s) in sorted(drops):
        for ka, kb in K_COMPARE:
            if K != ka:
                continue
            other = drops.get((d, kb, s))
            if other is None:
                notes.append(f'no DRoP K={kb} run for seed {s}, d={d}: K={ka} vs K={kb} skipped')
                continue
            a, b = run_metrics(drops[(d, K, s)]), run_metrics(other)
            out.append({'d': d, 'a': ka, 'b': kb, 'seed': s,
                        'd_avg': a['avg'] - b['avg'], 'd_worst': a['worst'] - b['worst']})
    return out, notes


def query_recalls(members):
    """Mean validation recall per class over the members, each at its best
    validation-accuracy epoch: the repo's own function, i.e. what DRoP uses."""
    return [float(x) for x in _drop.aggregate_classwise_metrics(
        metrics=[m['val'] for m in members], num_classes=NUM_CLASSES, quoter_metric='recall')]


def hardest(recalls, n=4):
    return [CLASSES[i] for i in sorted(range(NUM_CLASSES), key=lambda i: (recalls[i], i))[:n]]


def difficulty_table(pools, runs):
    """Query models' class recalls vs. the Full model's last-epoch test recalls,
    same seed. Post-hoc diagnostic: nothing here feeds back into any quota."""
    fulls = {(r['dataset'], r['model'], r['seed']): r for r in runs if r['method'] == 'Full'}
    rows = []
    for key in sorted(pools):
        full = fulls.get(key)
        if full is None:
            continue
        for K in QUOTA_KS:
            if len(pools[key]) < K:
                continue
            q = query_recalls(pools[key][:K])
            rows.append({'seed': key[2], 'K': K, 'query': q, 'full': full['recalls'],
                         'rho': spearman(q, full['recalls'])})
    return rows


def cost_table(runs, pools):
    """Per (d, method, K): training work in full-data epochs (images seen / 50,000)
    and measured minutes. Query models train on the full set, so each of their
    epochs counts as one full-data epoch."""
    groups = {}
    for r in runs:
        groups.setdefault((r['d'], r['method'], r['K']), []).append(r)
    rows = []
    for (d, method, K), rs in groups.items():
        epochs = {r['epoch'] + 1 for r in rs}
        if len(epochs) != 1:
            raise AnalysisError(f'd={d} {method_name(method, K)}: runs have different epoch counts {sorted(epochs)}')
        E = epochs.pop()
        q_epochs = set()
        for r in rs:
            if method == 'DRoP':
                pool = pools[(r['dataset'], r['model'], r['seed'])]
                q_epochs.add(sum(len(m['val']) for m in pool[:K]))
            else:
                q_epochs.add(0)
        if len(q_epochs) != 1:
            raise AnalysisError(f'd={d} {method_name(method, K)}: seeds have different query epochs {sorted(q_epochs)}')
        final_equiv = rs[0]['S'] / TRAIN_SIZE * E
        query_equiv = q_epochs.pop()
        ms = [run_metrics(r) for r in rs]
        times = [m['time_total_s'] / 60 for m in ms]
        rows.append({'d': d, 'method': method, 'K': K, 'n': len(rs), 'final_epochs': E,
                     'final_equiv': final_equiv, 'query_equiv': query_equiv,
                     'total_equiv': final_equiv + query_equiv,
                     'time_mean': statistics.mean(times), 'time_min': min(times), 'time_max': max(times),
                     'avg': statistics.mean(m['avg'] for m in ms),
                     'worst': statistics.mean(m['worst'] for m in ms)})
    full = [c for c in rows if c['method'] == 'Full']
    for c in rows:
        c['vs_full'] = c['total_equiv'] / full[0]['total_equiv'] if len(full) == 1 else None
    rows.sort(key=lambda c: (c['d'], METHOD_RANK[c['method']], c['K'] or 0))
    return rows


def ideal_counts(scores, S, cap=TRAIN_PER_CLASS):
    """Exact water-filling of Eq. (1), no rounding: class k keeps S*score_k/sum,
    capped at `cap`; what capped classes cannot take is shared by the rest in the
    same proportions, repeated until nothing is over the cap."""
    C = len(scores)
    if S > cap * C:
        raise AnalysisError(f'cannot keep {S} images from {C} classes of {cap}')
    sat = set()
    while True:
        free = [k for k in range(C) if k not in sat]
        Z = sum(scores[k] for k in free)
        if Z <= 0:
            raise AnalysisError('every unsaturated class has zero error: quota undefined')
        left = S - cap * len(sat)
        q = [float(cap) if k in sat else left * scores[k] / Z for k in range(C)]
        over = {k for k in free if q[k] > cap}
        if not over:
            return q
        sat |= over


def quota_ideal_table(pools, runs):
    """The repo quoter's counts (before the random top-up) against ideal_counts(),
    for every pool seed, K and density. Shows the combined effect of int() rounding
    and of drop.py removing items from active_classes while looping over it."""
    keys = sorted({(r['dataset'], r['model']) for r in runs})
    trained = {(r['dataset'], r['model'], r['d'], r['K'], r['seed']) for r in runs if r['method'] == 'DRoP'}
    rows = []
    for ds, model in keys:
        for s in sorted(s for (pds, pm, s) in pools if (pds, pm) == (ds, model)):
            pool = pools[(ds, model, s)]
            for K in QUOTA_KS:
                if len(pool) < K:
                    continue
                scores = [1 - x for x in query_recalls(pool[:K])]
                for d in QUOTA_DENSITIES:
                    S = round(d * TRAIN_SIZE)
                    repo = drop_counts(pool[:K], d)
                    ideal = ideal_counts(scores, S)
                    diff = [a - b for a, b in zip(repo, ideal)]
                    rows.append({'d': d, 'seed': s, 'K': K, 'repo': repo, 'ideal': ideal,
                                 'trained': (ds, model, d, K, s) in trained,
                                 'max_abs': max(abs(x) for x in diff), 'sum_abs': sum(abs(x) for x in diff),
                                 'shortfall': S - sum(repo),
                                 'saturated': [CLASSES[k] for k in range(NUM_CLASSES)
                                               if ideal[k] >= TRAIN_PER_CLASS]})
    rows.sort(key=lambda q: (q['d'], q['K'], q['seed']))
    return rows


# ---------------------------------------------------------------- output

def fmt(x, nd=4):
    return '' if x is None else (f'{x:.{nd}f}' if isinstance(x, float) else str(x))


def pct(x, nd=2, sign=False):
    if x is None:
        return '–'
    return f'{x * 100:+.{nd}f}' if sign else f'{x * 100:.{nd}f}'


def mean_sd(st, nd=2, sign=False, scale=100):
    if st['n'] == 0:
        return '–'
    f = '+' if sign else ''
    s = f'{st["mean"] * scale:{f}.{nd}f}'
    return s + (f' ± {st["sd"] * scale:.{nd}f}' if st['sd'] is not None else ' (n=1)')


def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def method_name(method, K):
    return f'DRoP K={K}' if method == 'DRoP' else method


def method_label(r):
    return method_name(r["method"], r["K"])


def run_order(r):
    return (r['d'], METHOD_RANK[r['method']], r['K'] or 0, r['seed'])


def pct_or_dash(x):
    return '–' if x is None else f'{x * 100:.0f}%'


def build_summary(runs, pairs, notes, quota_rows, comps, checks, vs_full=(), recovery=()):
    L = []
    L.append('# DRoP audit: analysis summary\n')
    L.append(f'Generated {datetime.now():%Y-%m-%d %H:%M}. All test numbers are at the **last epoch** '
             'of the final model. Accuracies in %. "worst" = lowest per-class recall.\n')
    L.append('Checks passed: ' + '; '.join(checks) + '.\n')
    if notes:
        L.append('Notes:\n' + '\n'.join(f'- {n}' for n in notes) + '\n')

    L.append('## 1. Every run\n')
    L.append('| d | method | seed | avg | worst | worst class | recall gap | recall SD | time (min) |')
    L.append('|---|---|---|---|---|---|---|---|---|')
    for r in sorted(runs, key=run_order):
        m = run_metrics(r)
        L.append(f'| {r["d"]} | {method_label(r)} | {r["seed"]} | {pct(m["avg"])} | {pct(m["worst"], 1)} | '
                 f'{m["worst_class"]} | {m["gap"]:.3f} | {m["sd"]:.3f} | {m["time_total_s"] / 60:.0f} |')

    L.append('\n## 2. Mean ± SD over seeds (paper in last columns)\n')
    L.append('| d | method | n | avg | worst | paper avg | paper worst |')
    L.append('|---|---|---|---|---|---|---|')
    groups = {}
    for r in runs:
        groups.setdefault((r['d'], r['method'], r['K'] or 0), []).append(run_metrics(r))
    for (d, method, K), ms in sorted(groups.items(), key=lambda kv: (kv[0][0], METHOD_RANK[kv[0][1]], kv[0][2])):
        p = PAPER.get(d, {}).get(method)
        L.append(f'| {d} | {method_name(method, K)} | {len(ms)} | {mean_sd(describe([m["avg"] for m in ms]))} | '
                 f'{mean_sd(describe([m["worst"] for m in ms]), 1)} | '
                 f'{p[0] if p else "–"} | {p[1] if p else "–"} |')

    L.append('\n## 3. Paired difference DRoP − Random (same seed)\n')
    L.append('| d | K | n | Δavg mean ± SD | Δworst mean ± SD | Δworst min … max | Δgap mean ± SD | '
             'same worst class | paper Δworst |')
    L.append('|---|---|---|---|---|---|---|---|---|')
    pg = {}
    for p in pairs:
        pg.setdefault((p['d'], p['K']), []).append(p)
    for (d, K), ps in sorted(pg.items()):
        sw = describe([p['d_worst'] for p in ps])
        paper = PAPER.get(d, {})
        pd = f'{paper["DRoP"][1] - paper["Random"][1]:+.1f}' if 'DRoP' in paper and 'Random' in paper else '–'
        L.append(f'| {d} | {K} | {len(ps)} | {mean_sd(describe([p["d_avg"] for p in ps]), sign=True)} | '
                 f'{mean_sd(sw, sign=True)} | {pct(sw["min"], 1, True)} … {pct(sw["max"], 1, True)} | '
                 f'{mean_sd(describe([p["d_gap"] for p in ps]), 3, True, 1)} | '
                 f'{sum(p["same_worst_class"] for p in ps)}/{len(ps)} | {pd} |')
    L.append('\nPer seed:\n')
    L.append('| d | K | seed | Δavg | Δworst | Δgap |')
    L.append('|---|---|---|---|---|---|')
    for p in sorted(pairs, key=lambda p: (p['d'], p['K'], p['seed'])):
        L.append(f'| {p["d"]} | {p["K"]} | {p["seed"]} | {pct(p["d_avg"], 2, True)} | '
                 f'{pct(p["d_worst"], 1, True)} | {p["d_gap"]:+.3f} |')

    if vs_full:
        L.append('\n## 4. Compared with Full (no pruning), same seed\n')
        L.append('Full and the pruned runs of a seed start from the same model weights.\n')
        L.append('| d | method | n | Δavg vs Full | Δworst vs Full |')
        L.append('|---|---|---|---|---|')
        vg = {}
        for v in vs_full:
            vg.setdefault((v['d'], METHOD_RANK[v['method']], v['K'] or 0, v['method'], v['K']), []).append(v)
        for (d, _, _, method, K), vs in sorted(vg.items()):
            L.append(f'| {d} | {method_name(method, K)} | {len(vs)} | '
                     f'{mean_sd(describe([v["d_avg"] for v in vs]), sign=True)} | '
                     f'{mean_sd(describe([v["d_worst"] for v in vs]), 1, True)} |')
        if recovery:
            L.append('\n**How much of the worst-class loss DRoP wins back.** Random loses (Full − Random) on the '
                     'worst class; DRoP gains (DRoP − Random). Recovered = mean gain / mean loss over the seeds '
                     'that have all three runs. 100% = as good as Full; above 100% = better than Full.\n')
            L.append('| d | K | seeds | Random loss | DRoP gain | recovered | per seed | paper |')
            L.append('|---|---|---|---|---|---|---|---|')
            for rc in recovery:
                per = ', '.join(f's{s}: {pct_or_dash(x)}' for s, x in zip(rc['seeds'], rc['per_seed']))
                L.append(f'| {rc["d"]} | {rc["K"]} | {len(rc["seeds"])} | {rc["mean_loss"] * 100:.1f} | '
                         f'{rc["mean_gain"] * 100:+.1f} | {pct_or_dash(rc["recovered"])} | {per} | '
                         f'{pct_or_dash(paper_recovery(rc["d"]))} |')
            L.append('\nPer-seed ratios are unstable when the loss is small; read the pooled column first.')

    L.append('\n## 5. Per-class recall change DRoP − Random, mean over seeds (points)\n')
    L.append('| d | K | n | ' + ' | '.join(CLASSES) + ' |')
    L.append('|---|---|---|' + '---|' * NUM_CLASSES)
    for (d, K), ps in sorted(pg.items()):
        cells = [f'{statistics.mean(p["d_recalls"][i] for p in ps) * 100:+.1f}' for i in range(NUM_CLASSES)]
        L.append(f'| {d} | {K} | {len(ps)} | ' + ' | '.join(cells) + ' |')

    L.append('\n## 6. DRoP quota (images kept per class) from the query pool, d = 0.5\n')
    L.append('Other densities are in `quotas.csv`. Random keeps about 2500 per class at d = 0.5.\n')
    L.append('| seed | K | ' + ' | '.join(CLASSES) + ' | query cost (min) |')
    L.append('|---|---|' + '---|' * NUM_CLASSES + '---|')
    for q in sorted((q for q in quota_rows if q['d'] == 0.5), key=lambda q: (q['seed'], q['K'])):
        L.append(f'| {q["seed"]} | {q["K"]} | ' + ' | '.join(str(c) for c in q['counts'])
                 + f' | {q["query_cost_s"] / 60:.0f} |')

    L.append('\n## 7. Quota stability\n')
    L.append('MAD = mean over classes of |difference in images kept|. ρ = Spearman rank correlation of '
             'the 10 class quotas. Each row averages over seeds (within seed) or seed pairs (across seeds).\n')
    L.append('| d | comparison | n | MAD mean | MAD max | ρ mean | ρ min |')
    L.append('|---|---|---|---|---|---|---|')
    cg = {}
    for c in comps:
        label = f'K={c["seed_or_K"]}: across seeds' if c['kind'] == 'across_seeds' else f'{c["a"]} vs {c["b"]} (same seed)'
        cg.setdefault((c['d'], c['kind'] == 'across_seeds', label), []).append(c)
    for (d, _, label), cs in sorted(cg.items()):
        m, r = describe([c['mad'] for c in cs]), describe([c['rho'] for c in cs])
        rmean = '–' if r['n'] == 0 else f'{r["mean"]:.2f}'
        rmin = '–' if r['n'] == 0 else f'{r["min"]:.2f}'
        L.append(f'| {d} | {label} | {len(cs)} | {m["mean"]:.0f} | {m["max"]:.0f} | {rmean} | {rmin} |')
    return '\n'.join(L) + '\n'


RULE_TEXT = {'last': 'last epoch (main)', 'best_val_avg': 'best val avg', 'best_val_worst': 'best val worst',
             'last5_mean': f'mean of last {LAST_N}'}


def build_extra_summary(rule_rows, rule_pairs, kcomp, diff_rows, cost_rows, ideal_rows):
    L = []
    L.append('\n## 8. Epoch rule sensitivity (post-hoc)\n')
    L.append('Sections 1-7 use the last epoch. Here the same comparison is repeated with the epoch chosen '
             'on the **validation** half: highest validation average accuracy, or highest validation '
             'worst-class recall (ties: latest epoch). Test numbers never choose the epoch. "mean of last '
             f'{LAST_N}" averages the test numbers of the last {LAST_N} epochs (a stability check, not one model).\n')
    L.append('| d | K | rule | Δworst seed by seed | Δworst mean ± SD | positive | Δavg mean ± SD |')
    L.append('|---|---|---|---|---|---|---|')
    pg = {}
    for p in rule_pairs:
        pg.setdefault((p['d'], p['K'], EPOCH_RULES.index(p['rule'])), []).append(p)
    for (d, K, ri), ps in sorted(pg.items()):
        ps = sorted(ps, key=lambda p: p['seed'])
        seeds = ' / '.join(f'{p["d_worst"] * 100:+.1f}' for p in ps)
        L.append(f'| {d} | {K} | {RULE_TEXT[EPOCH_RULES[ri]]} | {seeds} | '
                 f'{mean_sd(describe([p["d_worst"] for p in ps]), sign=True)} | '
                 f'{sum(p["d_worst"] > 0 for p in ps)}/{len(ps)} | '
                 f'{mean_sd(describe([p["d_avg"] for p in ps]), sign=True)} |')
    L.append('\nMean over seeds of each method under each rule:\n')
    L.append('| d | method | rule | n | avg | worst |')
    L.append('|---|---|---|---|---|---|')
    rg = {}
    for r in rule_rows:
        rg.setdefault((r['d'], METHOD_RANK[r['method']], r['K'] or 0, EPOCH_RULES.index(r['rule']),
                       r['method'], r['K']), []).append(r)
    for (d, _, _, ri, method, K), rs in sorted(rg.items()):
        L.append(f'| {d} | {method_name(method, K)} | {RULE_TEXT[EPOCH_RULES[ri]]} | {len(rs)} | '
                 f'{mean_sd(describe([r["avg"] for r in rs]))} | {mean_sd(describe([r["worst"] for r in rs]), 1)} |')

    if kcomp:
        L.append('\n## 9. DRoP with different K, compared directly (same seed and d, last epoch)\n')
        L.append('| d | comparison | n | Δworst seed by seed | Δworst mean ± SD | Δavg mean ± SD |')
        L.append('|---|---|---|---|---|---|')
        kg = {}
        for c in kcomp:
            kg.setdefault((c['d'], c['a'], c['b']), []).append(c)
        for (d, a, b), cs in sorted(kg.items()):
            cs = sorted(cs, key=lambda c: c['seed'])
            L.append(f'| {d} | K={a} − K={b} | {len(cs)} | '
                     + ' / '.join(f's{c["seed"]} {c["d_worst"] * 100:+.1f}' for c in cs) + ' | '
                     f'{mean_sd(describe([c["d_worst"] for c in cs]), sign=True)} | '
                     f'{mean_sd(describe([c["d_avg"] for c in cs]), sign=True)} |')
        L.append('\nK=1 and K=3 use the first 1 and 3 models of the same 5-model pool, so their quotas are '
                 'not independent of the K=5 quota.')

    if diff_rows:
        L.append('\n## 10. Class difficulty: query models vs. Full model (post-hoc)\n')
        L.append('Query = mean validation recall of the first K query models (what DRoP uses). Full = test '
                 'recall of the Full run of the same seed, last epoch. ρ = Spearman over the 10 classes. '
                 'A diagnostic only; it does not feed back into any quota.\n')
        L.append('| seed | K | ρ | query: hardest 4 | Full: hardest 4 |')
        L.append('|---|---|---|---|---|')
        for r in sorted(diff_rows, key=lambda r: (r['K'], r['seed'])):
            rho = '–' if r['rho'] is None else f'{r["rho"]:.2f}'
            L.append(f'| {r["seed"]} | {r["K"]} | {rho} | {", ".join(hardest(r["query"]))} | '
                     f'{", ".join(hardest(r["full"]))} |')

    L.append('\n## 11. Cost\n')
    L.append('Work in full-data epochs = images seen / 50,000: final model d × epochs, plus 1 per query-model '
             'epoch (query models train on the full set). Minutes = query + final as measured on a shared '
             'laptop GPU, so they are noisy. With the code\'s schedule d × epochs ≈ 80(1 + d), so with K '
             '16-epoch query models Random+DRoP does less work than Full (160) only if d < 1 − 0.2K.\n')
    L.append('| d | method | n | epochs | final work | query work | total work | vs Full | minutes mean (min–max) | avg | worst |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|')
    for c in cost_rows:
        vs = '–' if c['vs_full'] is None else f'{c["vs_full"] * 100:.0f}%'
        L.append(f'| {c["d"]} | {method_name(c["method"], c["K"])} | {c["n"]} | {c["final_epochs"]} | '
                 f'{c["final_equiv"]:.1f} | {c["query_equiv"]} | {c["total_equiv"]:.1f} | {vs} | '
                 f'{c["time_mean"]:.0f} ({c["time_min"]:.0f}–{c["time_max"]:.0f}) | '
                 f'{pct(c["avg"])} | {pct(c["worst"], 1)} |')

    if ideal_rows:
        L.append('\n## 12. Repo DRoP quota vs. exact Eq. (1)\n')
        L.append('Ideal = exact water-filling of Eq. (1) with the same recalls, no rounding. Repo = the '
                 'released quoter before the random top-up; it differs by int() rounding and because '
                 '`quoters/drop.py` removes classes from `active_classes` while looping over it. '
                 'Shortfall = images the quoter leaves unassigned (filled at random by the code).\n')
        for label, qs in (('settings with a trained DRoP run', [q for q in ideal_rows if q['trained']]),
                          ('quota-only settings (no final model trained)', [q for q in ideal_rows if not q['trained']])):
            if qs:
                worst = max(qs, key=lambda q: q['max_abs'])
                L.append(f'- Largest per-class difference over the {len(qs)} {label}: {worst["max_abs"]:.1f} '
                         f'images (d={worst["d"]}, seed {worst["seed"]}, K={worst["K"]}).')
        L.append('\n| d | K | seed | trained | saturated (ideal) | max abs diff | sum abs diff | shortfall |')
        L.append('|---|---|---|---|---|---|---|---|')
        for q in ideal_rows:
            L.append(f'| {q["d"]} | {q["K"]} | {q["seed"]} | {"yes" if q["trained"] else "no"} | '
                     f'{", ".join(q["saturated"]) or "–"} | '
                     f'{q["max_abs"]:.1f} | {q["sum_abs"]:.1f} | {q["shortfall"]} |')
    return '\n'.join(L) + '\n'


def analyze(runs_dir):
    """Load, check and compute everything. Returns (outputs dict, messages). Writes nothing."""
    paths = sorted(glob.glob(os.path.join(runs_dir, 'res', '*.json')))
    if not paths:
        raise AnalysisError(f'no results files in {os.path.join(runs_dir, "res")}')
    runs = [load_run(p) for p in paths]
    pools = load_pools(runs_dir)
    checks = [f'{len(runs)} results files complete',
              f'{len(runs)} subsets have the right size, no duplicate and no out-of-range index']

    n_manifest = check_manifest(runs, runs_dir)
    checks.append(f'{n_manifest} runs match manifest.csv')

    n_quota, max_extra = 0, 0
    for r in runs:
        if r['method'] != 'DRoP':
            continue
        pool = pools.get((r['dataset'], r['model'], r['seed']))
        if pool is None or len(pool) < r['K']:
            raise AnalysisError(f'{r["name"]}: no pool with {r["K"]} members for seed {r["seed"]}')
        if [m['seed'] for m in pool[:r['K']]] != r['query_seeds']:
            raise AnalysisError(f'{r["name"]}: query model seeds differ from the pool file')
        max_extra = max(max_extra, check_counts(r, pool[:r['K']]))
        n_quota += 1
    checks.append(f'{n_quota} DRoP runs match the recomputed quota '
                  f'(largest random top-up {max_extra} images in one class)')

    pairs, notes = pair_runs(runs)
    vs_full, recovery, full_notes = compare_with_full(runs)
    notes += full_notes
    quota_rows, comps = quota_tables(pools, runs)

    out = {}
    out['runs.csv'] = (
        ['d', 'method', 'K', 'seed', 'avg', 'worst', 'worst_class', 'recall_gap', 'recall_sd', 'epoch']
        + [f'recall_{c}' for c in CLASSES] + [f'kept_{c}' for c in CLASSES]
        + ['time_final_min', 'time_query_min', 'time_total_min', 'file'],
        [[r['d'], r['method'], fmt(r['K']), r['seed'], fmt(m['avg']), fmt(m['worst']), m['worst_class'],
          fmt(m['gap']), fmt(m['sd']), r['epoch']] + [fmt(x) for x in r['recalls']] + r['counts']
         + [fmt(r['time_final_s'] / 60, 1), fmt(r['time_query_s'] / 60, 1), fmt(m['time_total_s'] / 60, 1),
            r['name']]
         for r in sorted(runs, key=run_order) for m in [run_metrics(r)]])
    out['paired.csv'] = (
        ['d', 'K', 'seed', 'd_avg', 'd_worst', 'd_gap', 'd_sd', 'same_worst_class']
        + [f'd_recall_{c}' for c in CLASSES],
        [[p['d'], p['K'], p['seed'], fmt(p['d_avg']), fmt(p['d_worst']), fmt(p['d_gap']), fmt(p['d_sd']),
          p['same_worst_class']] + [fmt(x) for x in p['d_recalls']]
         for p in sorted(pairs, key=lambda p: (p['d'], p['K'], p['seed']))])
    summ_rows = []
    pg = {}
    for p in pairs:
        pg.setdefault((p['d'], p['K']), []).append(p)
    for (d, K), ps in sorted(pg.items()):
        for metric in ('d_avg', 'd_worst', 'd_gap', 'd_sd'):
            st = describe([p[metric] for p in ps])
            summ_rows.append([d, K, metric, st['n'], fmt(st['mean']), fmt(st['sd']), fmt(st['min']), fmt(st['max'])])
    out['paired_summary.csv'] = (['d', 'K', 'metric', 'n', 'mean', 'sd', 'min', 'max'], summ_rows)
    out['quotas.csv'] = (
        ['d', 'seed', 'K'] + [f'kept_{c}' for c in CLASSES] + ['query_cost_min'],
        [[q['d'], q['seed'], q['K']] + q['counts'] + [fmt(q['query_cost_s'] / 60, 1)]
         for q in sorted(quota_rows, key=lambda q: (q['d'], q['seed'], q['K']))])
    out['quota_compare.csv'] = (
        ['d', 'kind', 'a', 'b', 'seed_or_K', 'mad', 'spearman_rho'],
        [[c['d'], c['kind'], c['a'], c['b'], c['seed_or_K'], fmt(c['mad'], 1), fmt(c['rho'], 3)]
         for c in comps])
    if vs_full:
        out['vs_full.csv'] = (
            ['d', 'method', 'K', 'seed', 'd_avg_vs_full', 'd_worst_vs_full'],
            [[v['d'], v['method'], fmt(v['K']), v['seed'], fmt(v['d_avg']), fmt(v['d_worst'])]
             for v in sorted(vs_full, key=lambda v: (v['d'], METHOD_RANK[v['method']], v['K'] or 0, v['seed']))])
        out['recovery.csv'] = (
            ['d', 'K', 'seed', 'random_loss', 'drop_gain', 'recovered'],
            [[rc['d'], rc['K'], s, fmt(l), fmt(g), fmt(x)]
             for rc in recovery for s, l, g, x in zip(rc['seeds'], rc['loss'], rc['gain'], rc['per_seed'])]
            + [[rc['d'], rc['K'], 'pooled', fmt(rc['mean_loss']), fmt(rc['mean_gain']), fmt(rc['recovered'])]
               for rc in recovery])
    rule_rows, rule_pairs = epoch_rule_tables(runs)
    kcomp, k_notes = compare_k(runs)
    notes += k_notes
    diff_rows = difficulty_table(pools, runs)
    cost_rows = cost_table(runs, pools)
    ideal_rows = quota_ideal_table(pools, runs)
    out['epoch_rules.csv'] = (
        ['d', 'method', 'K', 'seed', 'rule', 'epoch', 'avg', 'worst'],
        [[r['d'], r['method'], fmt(r['K']), r['seed'], r['rule'], r['epoch'], fmt(r['avg']), fmt(r['worst'])]
         for r in sorted(rule_rows, key=lambda r: (run_order(r), EPOCH_RULES.index(r['rule'])))])
    out['epoch_rules_paired.csv'] = (
        ['d', 'K', 'seed', 'rule', 'd_avg', 'd_worst'],
        [[p['d'], p['K'], p['seed'], p['rule'], fmt(p['d_avg']), fmt(p['d_worst'])]
         for p in sorted(rule_pairs, key=lambda p: (p['d'], p['K'], EPOCH_RULES.index(p['rule']), p['seed']))])
    out['k_compare.csv'] = (
        ['d', 'K_a', 'K_b', 'seed', 'd_avg', 'd_worst'],
        [[c['d'], c['a'], c['b'], c['seed'], fmt(c['d_avg']), fmt(c['d_worst'])] for c in kcomp])
    out['difficulty.csv'] = (
        ['seed', 'K', 'spearman_rho'] + [f'query_recall_{c}' for c in CLASSES] + [f'full_recall_{c}' for c in CLASSES],
        [[r['seed'], r['K'], fmt(r['rho'], 3)] + [fmt(x) for x in r['query']] + [fmt(x) for x in r['full']]
         for r in sorted(diff_rows, key=lambda r: (r['K'], r['seed']))])
    out['cost.csv'] = (
        ['d', 'method', 'K', 'n', 'final_epochs', 'final_work', 'query_work', 'total_work', 'work_vs_full',
         'minutes_mean', 'minutes_min', 'minutes_max', 'avg_mean', 'worst_mean'],
        [[c['d'], c['method'], fmt(c['K']), c['n'], c['final_epochs'], fmt(c['final_equiv'], 1), c['query_equiv'],
          fmt(c['total_equiv'], 1), fmt(c['vs_full'], 3), fmt(c['time_mean'], 1), fmt(c['time_min'], 1),
          fmt(c['time_max'], 1), fmt(c['avg']), fmt(c['worst'])] for c in cost_rows])
    out['quota_ideal.csv'] = (
        ['d', 'seed', 'K', 'trained'] + [f'repo_{c}' for c in CLASSES] + [f'ideal_{c}' for c in CLASSES]
        + ['max_abs_diff', 'sum_abs_diff', 'shortfall'],
        [[q['d'], q['seed'], q['K'], q['trained']] + q['repo'] + [fmt(x, 1) for x in q['ideal']]
         + [fmt(q['max_abs'], 1), fmt(q['sum_abs'], 1), q['shortfall']] for q in ideal_rows])
    out['summary.md'] = (build_summary(runs, pairs, notes, quota_rows, comps, checks, vs_full, recovery)
                         + build_extra_summary(rule_rows, rule_pairs, kcomp, diff_rows, cost_rows, ideal_rows))
    return out, checks + notes


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--runs', default='runs/main', help='run folder with res/ and pool/')
    a = p.parse_args(argv)
    try:
        out, messages = analyze(a.runs)
    except AnalysisError as e:
        print(f'ANALYSIS FAILED, nothing written:\n{e}')
        return 1
    out_dir = os.path.join(a.runs, 'analysis')
    os.makedirs(out_dir, exist_ok=True)
    for name, content in out.items():
        path = os.path.join(out_dir, name)
        if name.endswith('.csv'):
            write_csv(path, *content)
        else:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
    for msg in messages:
        print('-', msg)
    print(f'wrote {len(out)} files to {out_dir}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
