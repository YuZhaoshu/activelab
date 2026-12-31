"""Adapter base for SDK 1.0. No implicit conversion or clipping of actions."""
from abc import ABC, abstractmethod
import numpy as np


class BasePolicy(ABC):
    episode_id = None

    def reset(self, episode_id, seed):
        self.episode_id = episode_id
        self.decision_id = 0
        self.rng = np.random.default_rng(seed)
        self.clear_memory()
        return dict(episode_id=episode_id,decision_id=0)

    def clear_memory(self):
        """Clear caches and history, keeping the loaded model intact."""

    @abstractmethod
    def infer(self, obs):
        """Return an absolute little-endian float32 array of shape (obs['horizon'],20)."""

    def predict(self, obs):
        if self.episode_id is None or obs['episode_id']!=self.episode_id or obs['decision_id']!=self.decision_id:
            raise ValueError('Unexpected episode or decision. Check reset() and history.')
        actions=self.infer(obs)
        if (not isinstance(actions,np.ndarray) or actions.dtype!='<f4'
                or actions.shape!=(obs['horizon'],20) or not np.isfinite(actions).all()):
            raise ValueError('Expected finite float32[K,20] absolute targets.')
        self.decision_id+=1
        return actions
