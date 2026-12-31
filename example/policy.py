"""Interface-only example. No trained checkpoint and never eligible for control."""
import json
from example_policy import HistoryExample


def make_policy(weights, runtime):
    cfg=json.loads((weights/'settings.json').read_text())
    assert cfg['fixture'] is True
    return HistoryExample(cfg['history_frames'])
