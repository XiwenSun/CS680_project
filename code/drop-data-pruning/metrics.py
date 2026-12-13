import json
import os


class Metrics:
    def __init__(self):
        self.metrics = {}

    def __len__(self):
        return len(self.metrics)

    def add(self, idxs, metrics):
        metrics = {
            'train': metrics['train'],
            'val': metrics['val'],
            'test': metrics['test']}
        self.metrics[len(idxs)] = {
            'metrics': metrics,
            'idxs': idxs}

    def save(self, path: str, filename: str):
        # [audit] atomic write (DEVIATIONS C9): main.py skips a run whose results
        # file exists, so a half-written file would hide a lost run.
        dump_path_filename = os.path.join(path, filename)
        tmp = dump_path_filename + '.tmp'
        try:
            with open(tmp, 'w') as f:
                json.dump(self.metrics, f)
                f.flush()
                os.fsync(f.fileno())
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise
        os.replace(tmp, dump_path_filename)
    
    def load(self, path: str, filename: str):
        load_path_filename = os.path.join(path, filename)
        f = open(load_path_filename)
        metrics = json.load(f)
        f.close()
        return metrics
