"""Edit these two hooks to match your model's loader and random generators."""
import random

import numpy as np

from xpl_bridge import CAMERAS


def build_model(weights, runtime):
    """Load weights and local assets once. Both directories are read-only."""
    from XPolicyLab.policy.TeamPolicy.model import Model

    return Model({
        "env_cfg_type": "activelab_b",
        "action_type": "joint",
        "camera_names": list(CAMERAS),
        "checkpoint_path": str(weights),
    })


def reset_model(model, seed):
    """Reset any additional framework or model-specific RNGs here as well."""
    random.seed(seed)
    np.random.seed(seed % (2**32))
    model.reset()
