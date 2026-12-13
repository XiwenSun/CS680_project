"""Results must never be left half-written.

main.py skips a run when its results file already exists, so a truncated
file (crash or power loss during the write) would hide a lost run forever.

Run from the Project folder:  .venv\\Scripts\\python drop-data-pruning\\tests\\test_atomic_save.py
"""
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('metrics', os.path.join(HERE, '..', 'metrics.py'))
metrics_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics_mod)


def crash_midway(obj, f, *a, **k):
    """Stand-in for json.dump that dies after writing part of the file."""
    f.write('{"25000": {"metrics": ')
    f.flush()
    raise KeyboardInterrupt('simulated crash during write')


def test_crash_leaves_no_results_file():
    with tempfile.TemporaryDirectory() as d:
        m = metrics_mod.Metrics()
        m.metrics = {25000: {'x': 1}}
        real_dump = metrics_mod.json.dump
        metrics_mod.json.dump = crash_midway
        try:
            m.save(d, 'run.json')
        except KeyboardInterrupt:
            pass
        finally:
            metrics_mod.json.dump = real_dump
        assert 'run.json' not in os.listdir(d), 'half-written results file left behind'


def test_normal_save_is_complete():
    with tempfile.TemporaryDirectory() as d:
        m = metrics_mod.Metrics()
        m.metrics = {25000: {'x': 1}}
        m.save(d, 'run.json')
        with open(os.path.join(d, 'run.json')) as f:
            assert json.load(f) == {'25000': {'x': 1}}
        assert os.listdir(d) == ['run.json'], 'temporary file left behind'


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
