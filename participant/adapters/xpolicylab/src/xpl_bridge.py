"""Translate the SDK wire format to XPolicyLab's single-environment joint API."""
import numpy as np

from activelab_check.base_policy import BasePolicy


CAMERAS = ("head.active_view", "left.wrist", "right.wrist")
# ActiveLab SDK joint order. The camera arm has no gripper.
FIELDS = {
    "left_arm_joint_state": slice(0, 6),
    "left_ee_joint_state": slice(6, 7),
    "right_arm_joint_state": slice(7, 13),
    "right_ee_joint_state": slice(13, 14),
    "head_arm_joint_state": slice(14, 20),
}


def _vector(value, shape, label):
    if (not isinstance(value, np.ndarray) or value.shape != shape
            or value.dtype != "<f4" or not np.isfinite(value).all()):
        raise ValueError(f"{label} must be a finite float32 array of shape {shape}")
    return value


def observation(obs):
    state = _vector(obs["state"], (20,), "Measured state")
    if set(obs["images"]) != set(CAMERAS):
        raise ValueError("Expected the three ActiveLab model views")
    vision = {}
    for camera in CAMERAS:
        frames = obs["images"][camera]
        if (not isinstance(frames, np.ndarray) or frames.dtype != np.uint8
                or frames.shape != (2, 480, 640, 3)):
            raise ValueError(f"Expected two 480x640 uint8 RGB frames for {camera}")
        vision[camera] = {"color": frames[-1]}
    # Forward the complete SDK observation separately. A history-aware model
    # receives one update per decision and can read both frames and timestamps.
    return {
        "env_idx": 0,
        "instruction": obs["prompt"],
        "vision": vision,
        "state": {name: state[part] for name, part in FIELDS.items()},
        "activelab": obs,
    }


def targets(chunk, horizon):
    """Return a native prefix without padding, clipping or implicit unit changes."""
    if isinstance(chunk, np.ndarray):
        if chunk.ndim != 2 or len(chunk) < horizon:
            raise ValueError("Expected at least K absolute joint targets")
        return _vector(chunk[:horizon], (horizon, 20), "Action chunk").copy()
    if not isinstance(chunk, (list, tuple)) or len(chunk) < horizon:
        raise ValueError("get_action() must return at least K joint dictionaries")
    actions = np.empty((horizon, 20), dtype="<f4")
    for i, row in enumerate(chunk[:horizon]):
        if not isinstance(row, dict) or row.keys() != FIELDS.keys():
            raise ValueError(f"Action {i} must have exactly the five ActiveLab joint fields")
        for name, part in FIELDS.items():
            width = part.stop - part.start
            actions[i, part] = _vector(row[name], (width,), f"Action {i} {name}")
    return actions


class XPolicyAdapter(BasePolicy):
    def __init__(self, model, reset_model):
        self.model = model
        self.reset_model = reset_model

    def reset(self, episode_id, seed):
        self.episode_id = None
        self.reset_model(self.model, seed)
        return super().reset(episode_id, seed)

    def infer(self, obs):
        horizon = obs["horizon"]
        if type(horizon) is not int or horizon not in (15, 50):
            raise ValueError("Expected an agreed horizon of 15 or 50")
        self.model.update_obs(observation(obs))
        return targets(self.model.get_action(), horizon)
