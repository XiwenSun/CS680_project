"""Tests for tools/analyze.py, on small fake run folders.

Run from the Project folder:  .venv\\Scripts\\python drop-data-pruning\\tests\\test_analyze.py
"""
import hashlib
import importlib
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT)
an = importlib.import_module('drop-data-pruning.tools.analyze')

EPOCHS = 3


def res_name(seed, method, K=1, d=0.5):
    quoter = 'DRoP' if method == 'DRoP' else 'Auto'
    return f'{seed}_1_1_{K}_Random_{quoter}_VGG16_CIFAR10_Linear_1.0_{d}_Auto.json'


def epoch_metrics(recalls):
    return {'overall': {'accuracy': sum(recalls) / len(recalls)},
            'classwise': [{'recall': r} for r in recalls]}


def make_pool_member(seed, recalls):
    # two val epochs; the better one (higher accuracy) is what DRoP uses
    return {'init_id': 0, 'seed': seed, 'train_time_s': 60.0,
            'val': {'0': epoch_metrics([0.1] * 10), '1': epoch_metrics(recalls)}}


def write_run(folder, seed, method, recalls, counts, K=1, d=0.5, epochs=EPOCHS, query_seeds=None,
              test_series=None, val_series=None, idxs=None):
    """test_series / val_series: one list of 10 recalls per epoch (default: `recalls` every epoch)."""
    S = round(d * an.TRAIN_SIZE)
    test_series = test_series or [recalls] * epochs
    val_series = val_series or [recalls] * epochs
    r = {'metrics': {'test': {str(e): epoch_metrics(rec) for e, rec in enumerate(test_series)},
                     'val': {str(e): epoch_metrics(rec) for e, rec in enumerate(val_series)}},
         'class_counts': counts, 'final_epochs': EPOCHS, 'time_final_s': 600.0,
         'idxs': list(range(S)) if idxs is None else idxs}
    if method == 'DRoP':
        r['query_seeds'] = query_seeds
        r['time_query_s'] = 60.0 * K
    os.makedirs(os.path.join(folder, 'res'), exist_ok=True)
    with open(os.path.join(folder, 'res', res_name(seed, method, K, d)), 'w') as f:
        json.dump({str(S): r}, f)


def write_pool(folder, seed, members):
    os.makedirs(os.path.join(folder, 'pool'), exist_ok=True)
    with open(os.path.join(folder, 'pool', f'pool_CIFAR10_VGG16_seed{seed}_q16.json'), 'w') as f:
        json.dump(members, f)


QUERY_RECALLS = [0.9, 0.95, 0.6, 0.5, 0.8, 0.55, 0.85, 0.9, 0.92, 0.9]


def drop_run_counts(members, d=0.5):
    """Counts a real run would have: the quota plus the random top-up (put on class 0)."""
    c = an.drop_counts(members, d)
    c[0] += round(d * an.TRAIN_SIZE) - sum(c)
    return c


def make_folder(folder, with_random=True):
    pool = [make_pool_member(1001, QUERY_RECALLS)]
    write_pool(folder, 0, pool)
    if with_random:
        write_run(folder, 0, 'Random', [0.9] * 9 + [0.7], [2500] * 10)
    write_run(folder, 0, 'DRoP', [0.88] * 9 + [0.8], drop_run_counts(pool), K=1, query_seeds=[1001])


def run_main(folder):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = an.main(['--runs', folder])
    return code, buf.getvalue()


def hashes(folder):
    out = {}
    for root, _, files in os.walk(folder):
        for f in files:
            p = os.path.join(root, f)
            if 'analysis' not in p:
                with open(p, 'rb') as fh:
                    out[p] = hashlib.sha256(fh.read()).hexdigest()
    return out


# ---------------------------------------------------------------- tests

def test_parse_name():
    r = an.parse_name('2_1_1_1_Random_Auto_VGG16_CIFAR10_Linear_1.0_0.5_Auto.json')
    assert (r['seed'], r['method'], r['K'], r['d']) == (2, 'Random', None, 0.5), r
    r = an.parse_name('1_1_1_5_Random_DRoP_VGG16_CIFAR10_Linear_1.0_0.8_Auto.json')
    assert (r['seed'], r['method'], r['K'], r['d']) == (1, 'DRoP', 5, 0.8), r
    r = an.parse_name('0_1_1_1_Random_Auto_VGG16_CIFAR10_Linear_1.0_1.0_Auto.json')
    assert (r['seed'], r['method'], r['K'], r['d']) == (0, 'Full', None, 1.0), r
    for bad in ('notes.json', '0_1_1_1_EL2N_DRoP_VGG16_CIFAR10_Linear_1.0_0.5_Auto.json'):
        try:
            an.parse_name(bad)
        except an.AnalysisError:
            continue
        raise AssertionError(f'{bad} should be rejected')


def test_equal_recalls_give_equal_quotas():
    c = an.drop_counts([make_pool_member(1, [0.9] * 10)], 0.5)
    assert c == [2500] * 10, c


def test_quota_capped_at_class_size():
    # one very weak class at d=0.8 asks for more than its 5000 images
    c = an.drop_counts([make_pool_member(1, [0.0] + [0.99] * 9)], 0.8)
    assert c[0] == 5000, c
    assert sum(c) <= 40000 and sum(c) > 40000 - 20, sum(c)


def test_k_models_are_averaged():
    a, b = [0.9] * 5 + [0.5] * 5, [0.5] * 5 + [0.9] * 5
    c = an.drop_counts([make_pool_member(1, a), make_pool_member(2, b)], 0.5)
    assert c == [2500] * 10, c   # the average is flat


def test_end_to_end_and_inputs_unchanged():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        before = hashes(d)
        code, out = run_main(d)
        assert code == 0, out
        assert hashes(d) == before, 'input files were modified'
        files = sorted(os.listdir(os.path.join(d, 'analysis')))
        assert files == ['cost.csv', 'difficulty.csv', 'epoch_rules.csv', 'epoch_rules_paired.csv', 'k_compare.csv',
                         'paired.csv', 'paired_summary.csv', 'quota_compare.csv', 'quota_ideal.csv',
                         'quotas.csv', 'runs.csv', 'summary.md'], files
        with open(os.path.join(d, 'analysis', 'paired.csv')) as f:
            row = f.read().splitlines()[1].split(',')
        assert abs(float(row[4]) - 0.10) < 1e-6, row   # worst-class gain 0.8 - 0.7


def test_incomplete_run_is_an_error_and_writes_nothing():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        write_run(d, 1, 'Random', [0.9] * 10, [2500] * 10, epochs=EPOCHS - 1)
        code, out = run_main(d)
        assert code == 1 and 'incomplete' in out, out
        assert not os.path.exists(os.path.join(d, 'analysis')), 'wrote output despite failure'


def test_missing_random_is_a_note_not_a_crash():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d, with_random=False)
        code, out = run_main(d)
        assert code == 0, out
        assert 'left unpaired' in out, out


def test_quota_mismatch_is_an_error():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        pool = [make_pool_member(1001, QUERY_RECALLS)]
        wrong = drop_run_counts(pool)
        wrong[0] -= 50
        wrong[1] += 50
        write_run(d, 0, 'DRoP', [0.88] * 10, wrong, K=1, query_seeds=[1001])
        code, out = run_main(d)
        assert code == 1 and 'does not match' in out, out


def test_manifest_mismatch_is_an_error():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        name = res_name(0, 'Random')[:-len('.json')]
        with open(os.path.join(d, 'manifest.csv'), 'w') as f:
            f.write('run,status,test_acc,worst_recall,worst_class\n')
            f.write(f'{name},done,0.5,0.7,truck\n')   # wrong average accuracy
        code, out = run_main(d)
        assert code == 1 and 'manifest' in out, out


def test_tied_worst_class_picks_lower_index():
    # bird (2) and dog (5) tie for lowest recall; check_result.py picks the first
    rec = [0.9, 0.9, 0.7, 0.8, 0.9, 0.7, 0.9, 0.9, 0.9, 0.9]
    m = an.run_metrics({'recalls': rec, 'acc': 0.85, 'time_final_s': 0.0, 'time_query_s': 0.0})
    assert m['worst_class'] == 'bird' and abs(m['worst'] - 0.7) < 1e-12, m


def test_constant_quota_gives_empty_rho_not_crash():
    assert an.spearman([2500] * 10, [2500] * 10) is None
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        write_pool(d, 1, [make_pool_member(1002, [0.9] * 10)])   # flat recalls -> flat quota
        code, out = run_main(d)
        assert code == 0, out
        with open(os.path.join(d, 'analysis', 'quota_compare.csv')) as f:
            rows = [r.split(',') for r in f.read().splitlines()[1:]]
        across = [r for r in rows if r[1] == 'across_seeds']
        assert across and all(r[6] == '' for r in across), across


def test_two_pool_files_for_one_seed_is_an_error():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        with open(os.path.join(d, 'pool', 'pool_CIFAR10_VGG16_seed0_q20.json'), 'w') as f:
            json.dump([make_pool_member(1001, QUERY_RECALLS)], f)
        code, out = run_main(d)
        assert code == 1 and 'more than one pool file' in out, out
        assert not os.path.exists(os.path.join(d, 'analysis')), 'wrote output despite failure'


def test_several_densities_and_k_are_grouped_separately():
    with tempfile.TemporaryDirectory() as d:
        pool = [make_pool_member(1001, QUERY_RECALLS),
                make_pool_member(2001, [0.8] * 5 + [0.6] * 5),
                make_pool_member(3001, [0.7] * 10)]
        write_pool(d, 0, pool)
        for dens in (0.5, 0.8):
            n = round(dens * an.TRAIN_SIZE) // 10
            write_run(d, 0, 'Random', [0.9] * 9 + [0.7], [n] * 10, d=dens)
            write_run(d, 0, 'DRoP', [0.88] * 10, drop_run_counts(pool[:1], dens), K=1, d=dens,
                      query_seeds=[1001])
        write_run(d, 0, 'DRoP', [0.87] * 10, drop_run_counts(pool, 0.5), K=3, d=0.5,
                  query_seeds=[1001, 2001, 3001])
        code, out = run_main(d)
        assert code == 0, out
        with open(os.path.join(d, 'analysis', 'paired.csv')) as f:
            groups = sorted((r.split(',')[0], r.split(',')[1]) for r in f.read().splitlines()[1:])
        assert groups == [('0.5', '1'), ('0.5', '3'), ('0.8', '1')], groups
        with open(os.path.join(d, 'analysis', 'paired_summary.csv')) as f:
            ns = {(r.split(',')[0], r.split(',')[1], r.split(',')[2]): r.split(',')[3]
                  for r in f.read().splitlines()[1:]}
        assert all(ns[(dd, k, 'd_worst')] == '1' for dd, k in groups), ns
        with open(os.path.join(d, 'analysis', 'quotas.csv')) as f:
            qk = sorted({(r.split(',')[0], r.split(',')[2]) for r in f.read().splitlines()[1:]})
        assert qk == [(dd, k) for dd in ('0.3', '0.5', '0.8') for k in ('1', '3')], qk


def read_csv(folder, name):
    with open(os.path.join(folder, 'analysis', name)) as f:
        lines = f.read().splitlines()
    head = lines[0].split(',')
    return [dict(zip(head, l.split(','))) for l in lines[1:]]


def add_full(folder, seed, worst):
    write_run(folder, seed, 'Random', [0.95] * 9 + [worst], [5000] * 10, d=1.0)


def test_full_is_labelled_and_not_paired():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)                      # Random d=0.5 worst 0.7, DRoP K=1 worst 0.8
        add_full(d, 0, 0.9)
        code, out = run_main(d)
        assert code == 0, out
        runs = read_csv(d, 'runs.csv')
        assert [r['method'] for r in runs if r['d'] == '1.0'] == ['Full'], runs
        assert all(p['d'] == '0.5' for p in read_csv(d, 'paired.csv')), 'Full must not be paired with DRoP'
        with open(os.path.join(d, 'analysis', 'summary.md'), encoding='utf-8') as f:
            s = f.read()
        assert '| 1.0 | Full | 1 |' in s and '| 92.8 | 84.8 |' in s, s


def test_vs_full_and_recovery_numbers():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        add_full(d, 0, 0.9)                 # loss 0.9-0.7 = 0.2, gain 0.8-0.7 = 0.1 -> 50%
        code, out = run_main(d)
        assert code == 0, out
        vs = {(v['method'], v['K']): v for v in read_csv(d, 'vs_full.csv')}
        assert abs(float(vs[('Random', '')]['d_worst_vs_full']) + 0.2) < 1e-6, vs
        assert abs(float(vs[('DRoP', '1')]['d_worst_vs_full']) + 0.1) < 1e-6, vs
        rec = {r['seed']: r for r in read_csv(d, 'recovery.csv')}
        assert abs(float(rec['pooled']['recovered']) - 0.5) < 1e-6, rec
        assert abs(float(rec['0']['recovered']) - 0.5) < 1e-6, rec
        assert abs(an.paper_recovery(0.5) - 5.8 / 4.7) < 1e-9


def test_recovery_empty_when_random_loses_nothing():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        add_full(d, 0, 0.7)                 # Full worst = Random worst: nothing to recover
        code, out = run_main(d)
        assert code == 0, out
        rec = {r['seed']: r for r in read_csv(d, 'recovery.csv')}
        assert rec['pooled']['recovered'] == '' and rec['0']['recovered'] == '', rec


def test_missing_full_for_a_seed_is_a_note():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        add_full(d, 0, 0.9)
        write_run(d, 1, 'Random', [0.9] * 10, [2500] * 10)   # seed 1 has no Full run
        code, out = run_main(d)
        assert code == 0, out
        assert 'not compared with Full' in out, out


# ---------------------------------------------------------------- sections 8-12

def flat(worst, rest):
    return [worst] + [rest] * 9


# val:  e0 best average, e1 best worst class.  test: e2 is best on both (must NOT be chosen by a val rule)
VAL = [flat(0.5, 0.95), flat(0.7, 0.8), flat(0.6, 0.7)]
TEST = [flat(0.4, 0.6), flat(0.45, 0.65), flat(0.9, 0.95)]


def test_epoch_rules_choose_on_validation_only():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        write_run(d, 0, 'Random', None, [2500] * 10, test_series=TEST, val_series=VAL)
        code, out = run_main(d)
        assert code == 0, out
        rows = {r['rule']: r for r in read_csv(d, 'epoch_rules.csv') if r['method'] == 'Random'}
        assert rows['last']['epoch'] == '2' and abs(float(rows['last']['worst']) - 0.9) < 1e-9, rows
        assert rows['best_val_avg']['epoch'] == '0' and abs(float(rows['best_val_avg']['worst']) - 0.4) < 1e-9, rows
        assert rows['best_val_worst']['epoch'] == '1' and abs(float(rows['best_val_worst']['worst']) - 0.45) < 1e-9, rows
        assert rows['last5_mean']['epoch'] == 'last3', rows        # only 3 epochs exist
        assert abs(float(rows['last5_mean']['worst']) - (0.4 + 0.45 + 0.9) / 3) < 1e-4, rows   # csv has 4 decimals
        paired = {p['rule']: p for p in read_csv(d, 'epoch_rules_paired.csv')}
        assert abs(float(paired['best_val_avg']['d_worst']) - (0.8 - 0.4)) < 1e-9, paired   # DRoP is flat 0.8


def test_epoch_tie_takes_latest():
    assert an.pick_epoch([(0.9, flat(0.5, 0.9))] * 4, 'avg') == 3
    assert an.pick_epoch([(0.9, flat(0.5, 0.9))] * 4, 'worst') == 3
    assert an.pick_epoch([(0.9, flat(0.6, 0.9)), (0.8, flat(0.6, 0.8)), (0.7, flat(0.5, 0.7))], 'worst') == 1


def test_missing_validation_is_an_error():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        write_run(d, 1, 'Random', [0.9] * 10, [2500] * 10, val_series=[[0.9] * 10] * (EPOCHS - 1))
        code, out = run_main(d)
        assert code == 1 and 'validation metrics incomplete' in out, out
        assert not os.path.exists(os.path.join(d, 'analysis')), 'wrote output despite failure'


def test_bad_subset_indices_are_errors():
    S = round(0.5 * an.TRAIN_SIZE)
    bad = {'duplicates': [0] + list(range(1, S - 1)) + [1],
           'out of range': list(range(1, S)) + [an.TRAIN_SIZE],
           'expected': list(range(S - 1))}
    for msg, idxs in bad.items():
        with tempfile.TemporaryDirectory() as d:
            make_folder(d)
            write_run(d, 1, 'Random', [0.9] * 10, [2500] * 10, idxs=idxs)
            code, out = run_main(d)
            assert code == 1 and msg in out, (msg, out)
            assert not os.path.exists(os.path.join(d, 'analysis')), 'wrote output despite failure'


def five_member_folder(d):
    pool = [make_pool_member(1001 + 1000 * i, QUERY_RECALLS) for i in range(5)]
    write_pool(d, 0, pool)
    write_run(d, 0, 'Random', flat(0.7, 0.9), [2500] * 10)
    seeds = [m['seed'] for m in pool]
    write_run(d, 0, 'DRoP', flat(0.85, 0.88), drop_run_counts(pool[:3]), K=3, query_seeds=seeds[:3])
    write_run(d, 0, 'DRoP', flat(0.80, 0.88), drop_run_counts(pool), K=5, query_seeds=seeds)
    return pool


def test_k_compare_numbers_and_missing_note():
    with tempfile.TemporaryDirectory() as d:
        five_member_folder(d)
        code, out = run_main(d)
        assert code == 0, out
        rows = {(c['K_a'], c['K_b']): c for c in read_csv(d, 'k_compare.csv')}
        assert list(rows) == [('3', '5')], rows
        assert abs(float(rows[('3', '5')]['d_worst']) - 0.05) < 1e-9, rows
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)                                   # only K=1
        code, out = run_main(d)
        assert code == 0, out
        assert 'no DRoP K=5 run' in out and 'no DRoP K=3 run' in out, out
        assert read_csv(d, 'k_compare.csv') == []


def test_quota_ideal_marks_trained_settings():
    with tempfile.TemporaryDirectory() as d:
        five_member_folder(d)                            # trained: d=0.5 with K=3 and K=5
        code, out = run_main(d)
        assert code == 0, out
        rows = read_csv(d, 'quota_ideal.csv')
        assert len(rows) == 9, rows                      # 3 K x 3 densities, one seed
        trained = sorted((r['d'], r['K']) for r in rows if r['trained'] == 'True')
        assert trained == [('0.5', '3'), ('0.5', '5')], trained


def test_cost_work_and_vs_full():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        add_full(d, 0, 0.9)
        code, out = run_main(d)
        assert code == 0, out
        cost = {(c['method'], c['K']): c for c in read_csv(d, 'cost.csv')}
        # 3 epochs on half the data = 1.5 full-data epochs; one query model with 2 epochs = 2
        assert float(cost[('Random', '')]['total_work']) == 1.5, cost
        assert float(cost[('DRoP', '1')]['query_work']) == 2 and float(cost[('DRoP', '1')]['total_work']) == 3.5, cost
        assert float(cost[('Full', '')]['total_work']) == 3.0, cost
        assert abs(float(cost[('DRoP', '1')]['work_vs_full']) - 3.5 / 3) < 1e-3, cost
        assert abs(float(cost[('DRoP', '1')]['minutes_mean']) - 11.0) < 1e-9, cost   # 600 s + 60 s


def test_difficulty_same_order_gives_rho_one():
    with tempfile.TemporaryDirectory() as d:
        make_folder(d)
        write_run(d, 0, 'Random', QUERY_RECALLS, [5000] * 10, d=1.0)   # Full ranks classes like the query
        code, out = run_main(d)
        assert code == 0, out
        rows = read_csv(d, 'difficulty.csv')
        assert len(rows) == 1 and float(rows[0]['spearman_rho']) == 1.0, rows
        assert an.hardest(QUERY_RECALLS, 2) == ['cat', 'dog'], an.hardest(QUERY_RECALLS, 2)


def test_ideal_counts_water_filling():
    S = 25000
    q = an.ideal_counts([1.0] * 10, S)
    assert all(abs(x - 2500) < 1e-9 for x in q), q
    scores = [1 - r for r in [0.0, 0.3, 0.6] + [0.95] * 7]
    q = an.ideal_counts(scores, S)
    assert abs(sum(q) - S) < 1e-6 and max(q) <= 5000, q
    assert q[:3] == [5000.0] * 3 and all(abs(x - 10000 / 7) < 1e-9 for x in q[3:]), q
    try:
        an.ideal_counts([1.0] * 10, 50001)
    except an.AnalysisError:
        pass
    else:
        raise AssertionError('more images than the classes hold must be an error')


def test_repo_quirk_shows_up_against_ideal():
    # drop.py removes saturated classes from active_classes while looping over it, so the
    # class after a removed one is skipped in that pass: here class 3 ends up ~420 short
    rec = [0.0, 0.3, 0.6] + [0.95] * 7
    repo = an.drop_counts([make_pool_member(1, rec)], 0.5)
    ideal = an.ideal_counts([1 - r for r in rec], 25000)
    assert ideal[3] - repo[3] > 400, (repo, ideal)
    flat_repo = an.drop_counts([make_pool_member(1, [0.9] * 10)], 0.5)
    assert flat_repo == [2500] * 10


if __name__ == '__main__':
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            try:
                fn()
                print(f'PASS {name}')
            except AssertionError as e:
                failed += 1
                print(f'FAIL {name}: {e}')
    sys.exit(1 if failed else 0)
