"""Copy this file and replace the loader and model in src/model.py."""
from activelab_check.base_policy import BasePolicy
from model import load_model


class Submission(BasePolicy):
    def __init__(self, weights):
        self.model = load_model(weights)

    def clear_memory(self):
        self.history = []
        self.model.reset()

    def infer(self, obs):
        # The current RGB image is obs['images']['head.active_view'][-1].
        # Decode and denormalize inside your adapter. Never mask a violation.
        result = self.model.predict(obs, self.history, self.rng)
        self.history[:] = [obs]
        return result


def make_policy(weights, runtime):
    return Submission(weights)
