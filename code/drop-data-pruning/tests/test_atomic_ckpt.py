"""A crash while saving a checkpoint must not destroy the previous checkpoint.

On 2026-10-28 a blue screen hit during torch.save at epoch ~214/240 and left a
truncated checkpoint that torch.load could not read, so the run had to restart
from scratch instead of resuming from the epoch before.

Run from the Project folder:  .venv\\Scripts\\python drop-data-pruning\\tests\\test_atomic_ckpt.py
"""
import importlib
import os
import sys
import tempfile
from types import SimpleNamespace

import torch

PROJECT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, PROJECT)
trainer_mod = importlib.import_module('drop-data-pruning.trainer')
Trainer = trainer_mod.Trainer

FILEID = 'run'
CKPT = FILEID + '_ckpt.pt'


def fake_trainer(ckpt_path, epoch):
    """Just enough of a Trainer for _save_checkpoint."""
    sd = lambda: {'w': torch.full((4,), float(epoch))}
    return SimpleNamespace(
        model=SimpleNamespace(state_dict=sd),
        optimizer=SimpleNamespace(state_dict=sd),
        lr_scheduler=SimpleNamespace(state_dict=sd),
        epoch=epoch, metrics={}, scores=None,
        weights=torch.ones(3), init_id=0, iter_id=0,
        data=SimpleNamespace(get_checkpoint_dict=lambda: {}),
        fileid=FILEID, ckpt_path=ckpt_path)


def crash_midway(obj, f, *a, **k):
    """Stand-in for torch.save that dies after writing part of the file."""
    if isinstance(f, (str, os.PathLike)):
        with open(f, 'wb') as fh:
            fh.write(b'PK\x03\x04 partial')
    else:
        f.write(b'PK\x03\x04 partial')
        f.flush()
    raise KeyboardInterrupt('simulated crash during save')


def test_crash_keeps_previous_checkpoint():
    with tempfile.TemporaryDirectory() as d:
        Trainer._save_checkpoint(fake_trainer(d, epoch=213))
        real_save = torch.save
        torch.save = crash_midway
        try:
            Trainer._save_checkpoint(fake_trainer(d, epoch=214))
        except KeyboardInterrupt:
            pass
        finally:
            torch.save = real_save
        try:
            ckpt = torch.load(os.path.join(d, CKPT), map_location='cpu')
        except Exception as e:
            raise AssertionError(f'previous checkpoint destroyed: {type(e).__name__}: {e}')
        assert ckpt['epoch'] == 213, f"expected epoch 213, got {ckpt['epoch']}"
        assert os.listdir(d) == [CKPT], f'leftover files: {os.listdir(d)}'


def test_normal_save_replaces_checkpoint():
    with tempfile.TemporaryDirectory() as d:
        Trainer._save_checkpoint(fake_trainer(d, epoch=1))
        Trainer._save_checkpoint(fake_trainer(d, epoch=2))
        ckpt = torch.load(os.path.join(d, CKPT), map_location='cpu')
        assert ckpt['epoch'] == 2 and torch.equal(ckpt['model']['w'], torch.full((4,), 2.0))
        assert os.listdir(d) == [CKPT], f'temporary file left behind: {os.listdir(d)}'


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
