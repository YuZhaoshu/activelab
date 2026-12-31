"""ActiveLab Participant SDK adapter for the two All40 offline checkpoints."""
import importlib.util
import json
import os
from pathlib import Path
import sys

import numpy as np


class All40Policy:
    def __init__(self, model, info):
        self.model = model
        self.info = info
        self.episode = None

    def reset(self, episode_id, seed):
        if hasattr(self.model, "reset"):
            self.model.reset()
        self.episode = episode_id
        self.seed = seed
        self.index = 0
        return {"episode_id": episode_id, "decision_id": 0}

    def predict(self, obs):
        if self.episode is None or obs["episode_id"] != self.episode or obs["decision_id"] != self.index:
            raise ValueError("Expected reset and sequential decisions in one episode")
        window = obs["horizon"]
        if type(window) is not int or window != self.info["horizon"] or window not in (15, 50):
            raise ValueError("Requested action horizon differs from adapter settings")
        prompt = obs["prompt"]
        task = self.info["task_by_prompt"].get(prompt)
        if task is None:
            raise ValueError("Prompt differs from the Challenge protocol")
        in_training = task in self.info["all40_tasks"]
        if self.info["mode"] == "history" and (prompt in self.model.policy.prompts) != in_training:
            raise ValueError("Training instruction list changed")
        # A reset with the same seed reproduces the same sequence of sampling
        # noise independently of the episode ID and public / held-out run order.
        rng = np.random.default_rng([self.seed, self.index])
        noise = rng.standard_normal((50, 32), dtype=np.float32)
        print("request", task, self.index, "All40" if in_training else "OOD",
              "native=50", f"return={window}", file=sys.stderr, flush=True)
        # Keep the original 50-frame decision stride of both replay datasets.
        # K=15 tests only the prefix. This does not establish live K=15 support.
        actions = self.model.predict(dict(obs, horizon=50), noise)
        if (not isinstance(actions, np.ndarray) or actions.shape != (50, 20)
                or actions.dtype != "<f4" or not np.isfinite(actions).all()):
            raise ValueError("Expected finite float32[50,20] native absolute actions")
        if self.info["mode"] == "history":
            state = self.model.info
            print("memory", state["history_length"], state["memory_steps_before"],
                  state["memory_steps"], file=sys.stderr, flush=True)
        self.index += 1
        return actions[:window].copy()


def make_policy(weights, runtime):
    runtime = Path(runtime).resolve(strict=True)
    info = json.loads((runtime / "adapter.json").read_text(encoding="utf-8"))
    step, cls = {"pi05": ("99999", "Pi05"), "history": ("60000", "History")}[info["mode"]]
    roots = ("src", "third_party/openpi/src", "third_party/openpi/packages/openpi-client/src")
    sys.path[:0] = [str(runtime / path) for path in roots]
    import jax
    if info["mode"] == "pi05":
        from openpi import transforms
        if not Path(transforms.__file__).resolve().is_relative_to(runtime):
            raise RuntimeError("Expected OpenPI from the packaged runtime")
    devices = jax.devices()
    expected = "gpu" if os.environ["CUDA_VISIBLE_DEVICES"] else "cpu"
    if len(devices) != 1 or devices[0].platform != expected:
        raise RuntimeError(f"Expected one {expected} device, found {devices}")
    module_spec = importlib.util.spec_from_file_location("native_adapter", runtime / "adapter_native.py")
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    model = getattr(module, cls)(Path(weights) / step, runtime)
    print("Loaded", cls, step, jax.__version__, devices[0].device_kind,
          "OOD", info["ood_tasks"], file=sys.stderr, flush=True)
    return All40Policy(model, info)
