"""Offline JAX adapter for the original ActiveLab π0.5 All40 step 99999."""
from hashlib import sha256
from pathlib import Path

import numpy as np


_CAMERAS = {
    "head.active_view": "base_0_rgb",
    "left.wrist": "left_wrist_0_rgb",
    "right.wrist": "right_wrist_0_rgb",
}
_TOKENIZER = "8986bb4f423f07f8c7f70d0dbe3526fb2316056c17bae71b1ea975e77a168fc6"
_STATS = "43cd38b49f3917eaa72617fc483be616878010c04bdd5005c4248b7126843fd0"


def _verified(path: Path, expected: str) -> bytes:
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"All40 inference asset fingerprint mismatch: {path.name}")
    return raw


def _sample(obs):
    state = np.asarray(obs["state"])
    if state.shape != (20,) or state.dtype != np.float32 or not np.isfinite(state).all():
        raise ValueError("All40 requires a measured float32[20] state")
    prompt = obs["prompt"]
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Missing task instruction")
    images = {}
    for source, slot in _CAMERAS.items():
        frames = np.asarray(obs["images"][source])
        if frames.shape != (2, 480, 640, 3) or frames.dtype != np.uint8:
            raise ValueError(f"Expected a pair of 640x480 RGB frames for {source}")
        images[slot] = frames[-1]
    return {"image": images, "image_mask": {k: np.bool_(True) for k in images},
            "state": state, "prompt": prompt}


class Pi05:
    """Construct once in a worker with a single visible device and packaged OpenPI."""

    def __init__(self, checkpoint: Path, runtime: Path):
        from jax import numpy as jnp
        import sentencepiece
        from openpi import transforms as T
        from openpi.models.model import restore_params
        from openpi.models.pi0_config import Pi0Config
        from openpi.models.tokenizer import PaligemmaTokenizer
        from openpi.policies.policy import Policy
        from openpi.shared.normalize import deserialize_json

        # Keep the original tokenization implementation while replacing its
        # gs:// lookup with a mandatory, hash-pinned in-package model.
        class LocalTokenizer(PaligemmaTokenizer):
            def __init__(self, max_len):
                self._max_len = max_len
                raw = _verified(runtime / "var/weights/paligemma_tokenizer.model", _TOKENIZER)
                self._tokenizer = sentencepiece.SentencePieceProcessor(model_proto=raw)

        stats_file = checkpoint / "assets/all40_active3_joint20/norm_stats.json"
        stats = deserialize_json(_verified(stats_file, _STATS).decode("utf-8"))
        cfg = Pi0Config(pi05=True, action_dim=32, action_horizon=50, max_token_len=200)
        tokenizer = LocalTokenizer(cfg.max_token_len)
        model = cfg.load(restore_params(checkpoint / "params", dtype=jnp.bfloat16))
        self.policy = Policy(
            model,
            transforms=[
                T.Normalize(stats, use_quantiles=True),
                T.ResizeImages(224, 224),
                T.TokenizePrompt(tokenizer, discrete_state_input=True),
                T.PadStatesAndActions(cfg.action_dim),
            ],
            output_transforms=[
                T.Unnormalize(stats, use_quantiles=True),
                # Only the 18 joint targets were trained as deltas. Each is
                # relative to this measured state, never to the previous step.
                T.AbsoluteActions(T.make_bool_mask(6, -1, 6, -1, 6)),
            ],
        )

    def predict(self, obs, noise):
        noise = np.asarray(noise, dtype=np.float32)
        if noise.shape != (50, 32) or not np.isfinite(noise).all():
            raise ValueError("Expected finite π0.5 noise [50,32]")
        actions = np.asarray(self.policy.infer(_sample(obs), noise=noise)["actions"])
        if actions.shape != (50, 32):
            raise ValueError(f"Unexpected π0.5 output shape {actions.shape}")
        # Remove only the model padding. The adapter selects the requested
        # prefix from the 50 targets. Never clamp or repair an invalid value.
        return np.ascontiguousarray(actions[:, :20], dtype=np.float32)
