"""Native context-two ActiveLab-VLA adapter for offline observations."""
import os
import json
from threading import Lock
from pathlib import Path

import numpy as np


def cpu_policy(checkpoint, pick8):
    """Build the archive's native graph on CPU, retaining the original session logic."""
    import jax
    import flax.nnx as nnx
    from activelab_vla.models.model import observation
    from activelab_vla.training.checkpoint import load_model, metadata
    from activelab_vla.training.config import Recipe

    class CPU(pick8.Pick8Policy):
        def __init__(self, path):
            if jax.default_backend() != "cpu" or os.environ["CUDA_VISIBLE_DEVICES"]:
                raise RuntimeError("Expected CPU only")
            self.path = path
            self.metadata = metadata(path)
            recipe = Recipe.load(path / "assets/recipe.json")
            self.context = recipe.stage(self.metadata["completed_updates"] - 1).context
            self.mask_image_padding = recipe.mask_image_padding
            self.decision_stride_frames = recipe.decision_stride_frames
            self.execution_horizon = pick8.HORIZON
            self.device_lock = Lock()
            model = load_model(path)
            graph, self.params = nnx.split(model)
            self.start_memory = model.initial_memory(1)
            self.stats = pick8.Normalization(path / "assets/norm_stats.json")
            self.tokenize = pick8.PromptEncoder()
            self.prompts = {r["instruction"] for r in json.loads((path/"assets/tasks.json").read_text())}
            self.predict = jax.jit(lambda p,b,m,z: nnx.merge(graph,p).predict_step(b,m,z))
            @jax.jit
            def remember(p,b,m):
                return nnx.merge(graph,p).prepare_context(observation(b),b,m)[1]
            self.remember_step = remember
    return CPU(checkpoint)


class History:
    """Run native decisions. History comes from the preceding 50-step decision."""

    def __init__(self, checkpoint: Path, runtime: Path):
        from activelab_vla.policies import pick8

        if not Path(pick8.__file__).resolve().is_relative_to(runtime.resolve()):
            raise RuntimeError("ActiveLab-VLA policy was imported outside the packaged runtime")
        if os.environ["JAX_PLATFORMS"] == "cpu":
            self.policy = cpu_policy(checkpoint, pick8)
        else:
            self.policy = pick8.Pick8Policy(checkpoint, verified_gpu_uuid=os.environ["CUDA_VISIBLE_DEVICES"])
        if (self.policy.context, self.policy.decision_stride_frames, self.policy.execution_horizon) != (2, 50, 50):
            raise ValueError("Expected a context-two All40 policy with stride and horizon 50")
        self.session_class = pick8.EpisodeSession
        self.cameras = tuple(pick8.CAMERAS)
        self.reset()

    def reset(self):
        self.session = self.session_class(self.policy)
        self.info = {}
        self._records = {}

    def predict(self, obs, noise):
        self.info = {}
        if obs["horizon"] != 50:
            raise ValueError("UNSUPPORTED_WINDOW: native ActiveLab-VLA requires K=50")
        # The SDK identifies out-of-training prompts in the diagnostic log.
        # Pass them verbatim to the native language encoder, including long tasks.
        # Keep the encoder's own validation and fail on unsupported input.
        noise = np.asarray(noise, dtype=np.float32)
        if noise.shape != (50, 32) or not np.isfinite(noise).all():
            raise ValueError("Expected fixed finite [50,32] sampling noise")
        # Keep native RGB. EpisodeSession derives the letterbox geometry and
        # reconstructs the previous decision's TTT write inside the model.
        req = {key: obs[key] for key in ("episode_id", "decision_id", "horizon", "state",
                                         "prompt", "camera_joints", "camera_joints_valid")}
        req.update(images={key: obs["images"][key][-1] for key in self.cameras},
                   frame_ids=obs["frame_ids"][-1], camera_times=obs["camera_times"][-1],
                   noise=noise)
        index = req["decision_id"]
        new_episode = self.session.episode != req["episode_id"]
        previous = [] if new_episode else list(self.session.previous_decisions)
        actions, omega = self.session.decide(req)
        if actions.shape != (50, 20) or actions.dtype != np.float32 or not np.isfinite(actions).all():
            raise ValueError("Expected finite native float32[50,20] absolute targets")
        if omega.shape != (3, 256) or not np.isfinite(omega).all():
            raise ValueError("Invalid ActiveLab-VLA attention maps")
        if new_episode:
            self._records.clear()
        if index in self._records:
            # Native retries return cached arrays without committing memory.
            self.info = dict(self._records[index], retry=True)
            return actions
        steps = int(self.session.memory.steps[0])
        before = int(self.session.last_input[0].steps[0])
        if before != len(previous) or steps != before + 1:
            raise RuntimeError("Unexpected number of memory writes in the decision window")
        deviations = np.max(np.abs(omega - 1), axis=1)
        self.info = dict(
            decision_id=index, context=int(self.policy.context), history_length=len(previous),
            history_frame_ids=[row.ids.tolist() for row in previous],
            memory_steps_before=before, memory_steps=steps, retry=False,
            head_omega_range=[float(omega[0].min()), float(omega[0].max())],
            head_omega_max_deviation=float(deviations[0]),
            wrist_omega_max_deviation=float(deviations[1:].max()),
        )
        self._records[index] = dict(self.info)
        return actions
