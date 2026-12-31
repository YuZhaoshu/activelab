"""M1 policy boundary. The loopback adapter only runs trusted test doubles."""
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from . import wire


class Policy(Protocol):
    """Construct once. Reset once per replay segment. Use only the supplied inputs."""

    def reset(self, episode_id: str, seed: int) -> dict:
        """Clear history and return episode_id and decision_id=0."""
        ...

    def predict(self, observation: dict) -> np.ndarray:
        """Return absolute little-endian float32[horizon,20] targets."""
        ...


def rgb_views(observation, *, history=False):
    """Expose named RGB pairs or just each current image to the model."""
    return {role: observation['images'][role] if history else observation['images'][role][-1]
            for role in wire.CAMERAS}


@dataclass
class Prediction:
    # The raw array is private evidence from the trusted fixture. The host
    # must always decode the wire reply before it can mark a request valid.
    raw: np.ndarray
    packet: bytes | None
    error: str | None


class LocalAdapter:
    def __init__(self, policy: Policy, *, simulate_stale=False):
        self.policy = policy
        self.simulate_stale = simulate_stale

    def reset(self, episode_id, seed):
        return self.policy.reset(episode_id, seed=seed)

    def respond(self, packet):
        obs = wire.decode_observation(packet)
        identity = {key: obs[key] for key in (*wire.ID_KEYS, 'horizon')}
        actions = self.policy.predict(obs)
        if self.simulate_stale and identity['decision_id'] == 1:
            identity['request_id'] -= 1
        try:
            return Prediction(actions, wire.encode_reply(actions, identity), None)
        except ValueError as exc:
            return Prediction(actions, None, str(exc))
