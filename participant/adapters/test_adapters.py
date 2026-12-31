"""Lightweight contract checks only. No JAX, checkpoints, network or hardware."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prepare_real = load("prepare_real")
Policy = load("policy").All40Policy
Pi05 = load("pi05").Pi05
History = load("history").History


class TestAdapters(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "release"
        for f in ("runtime/python/bin/python3.11", "runtime/src/entry.py",
                  "runtime/third_party/lib.py", "runtime/var/weights/paligemma_tokenizer.model",
                  "weights/60000/metadata.json", "weights/60000/params/test",
                  "weights/99999/_CHECKPOINT_METADATA", "weights/99999/params/test",
                  "weights/99999/assets/example", "weights/99999/trainer/ignored"):
            file = self.source / f
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"test")
        (self.source / "runtime/python/bin/python3.11").chmod(0o700)
        rows = json.loads(prepare_real.PROTOCOL.read_bytes())["tasks"]
        self.known = [t["instruction"] for t in rows if t["group"] == "atomic"]
        self.ood = rows[-1]["instruction"]
        catalogue = self.source / "weights/60000/assets/tasks.json"
        catalogue.parent.mkdir()
        prepare_real.save(catalogue, [{"instruction": p} for p in self.known + list(map(str, range(32)))])
        stdio = contextlib.ExitStack()
        self.addCleanup(stdio.close)
        stdio.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stdio.enter_context(contextlib.redirect_stderr(io.StringIO()))

    def test_package_structure_and_exclusions(self):
        for mode, step in [("history", "60000"), ("pi05", "99999")]:
            dest = prepare_real.prepare(mode, self.source, self.root / mode)
            self.assertEqual({f.name for f in dest.iterdir()}, {"policy.py", "weights", "manifest.json", "runtime"})
            self.assertEqual([p.name for p in (dest / "weights").iterdir()], [step])
            self.assertFalse((dest / "weights" / step / "trainer").exists())
            self.assertTrue((dest / "runtime/python/bin/python3.11").stat().st_mode & 0o100)
            info = json.loads((dest / "runtime/adapter.json").read_bytes())
            self.assertEqual(len(info["all40_tasks"]), 8)
            self.assertEqual(len(info["ood_tasks"]), 8)
            self.assertEqual(info["task_by_prompt"][self.ood], "L-T3")
            self.assertEqual((dest / "runtime/adapter_native.py").read_bytes(),
                             Path(__file__).with_name(mode + ".py").read_bytes())
            with self.assertRaises(ValueError):
                prepare_real.prepare(mode, self.source, dest)

    def test_no_links_no_partial_package(self):
        (self.source / "runtime/src/redirect").symlink_to(self.source / "weights")
        out = self.root / "participant"
        with self.assertRaises(ValueError):
            prepare_real.prepare("history", self.source, out)
        self.assertFalse(out.exists())
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def test_history_policy_keeps_raw_prompt_and_prefix(self):
        known = set(self.known)

        class Session:
            def __init__(self):
                self.policy = SimpleNamespace(prompts=known)
                self.info = {"history_length": 0, "memory_steps_before": 0, "memory_steps": 1}
                self.resets = 0
            def reset(self):
                self.resets += 1
            def predict(self, obs, noise):
                self.obs, self.noise = obs, noise
                return np.arange(50 * 20, dtype="<f4").reshape(50, 20)
        model = Session()
        policy = Policy(model, prepare_real.describe(self.source, "history", 15))
        obs = dict(episode_id="a", decision_id=0, horizon=15, prompt=self.ood)
        with self.assertRaises(ValueError):
            policy.predict(obs)
        self.assertEqual(policy.reset("a", 77), dict(episode_id="a", decision_id=0))
        result = policy.predict(obs)
        np.testing.assert_array_equal(result, np.arange(300, dtype="<f4").reshape(15, 20))
        self.assertEqual(model.obs["horizon"], 50)
        self.assertEqual(obs["horizon"], 15)
        self.assertEqual(model.obs["prompt"], self.ood)
        noise = model.noise.copy()
        with self.assertRaises(ValueError):
            policy.predict(obs)
        policy.predict(dict(obs, decision_id=1))
        self.assertFalse(np.array_equal(noise, model.noise))
        policy.reset("b", 77)
        policy.predict(dict(obs, episode_id="b"))
        np.testing.assert_array_equal(noise, model.noise)
        self.assertEqual(model.resets, 2)

    def test_history_uses_real_previous_decision_window(self):
        # Exercise the adapter's native session boundary with a tiny stand-in.
        class Session:
            def __init__(self, policy):
                self.episode = None
                self.previous_decisions = []

            def decide(self, request):
                before = len(self.previous_decisions)
                self.episode = request["episode_id"]
                self.last_input = [SimpleNamespace(steps=[before])]
                self.memory = SimpleNamespace(steps=[before + 1])
                self.previous_decisions = [SimpleNamespace(ids=np.array(request["frame_ids"]))]
                self.request = request
                return np.zeros((50, 20), np.float32), np.ones((3, 256))

        history = object.__new__(History)
        history.session_class = Session
        history.cameras = ("head.active_view", "left.wrist", "right.wrist")
        history.policy = SimpleNamespace(prompts=set(self.known), context=2)
        history.reset()
        for i in range(3):
            obs = dict(episode_id="a", decision_id=i, horizon=50, state=np.zeros(20, np.float32),
                       prompt=self.ood, camera_joints=np.zeros((3, 6)), camera_joints_valid=[True]*3,
                       images={c: [None, c] for c in history.cameras},
                       frame_ids=[[i*50]*3, [i*50+15]*3], camera_times=[[i]*3, [i+.5]*3])
            history.predict(obs, np.zeros((50, 32), np.float32))
            self.assertEqual(history.session.request["images"], {c: c for c in history.cameras})
            self.assertEqual(history.session.request["prompt"], self.ood)
            self.assertEqual(history.info["history_length"], min(i, 1))
            self.assertEqual(history.info["memory_steps"], min(i + 1, 2))
            if i:
                self.assertEqual(history.info["history_frame_ids"], [[(i-1)*50+15]*3])
        history.reset()
        self.assertFalse(history.session.previous_decisions)

    def test_pi05_mapping_and_padding(self):
        model = object.__new__(Pi05)
        full = np.arange(1600, dtype=np.float32).reshape(50, 32)
        captured = {}
        def infer(inputs, noise):
            captured.update(inputs)
            return {"actions": full}
        model.policy = SimpleNamespace(infer=infer)
        cameras = ("head.active_view", "left.wrist", "right.wrist")
        views = {k: np.zeros((2, 480, 640, 3), dtype=np.uint8) for k in cameras}
        for i, camera in enumerate(cameras):
            views[camera][-1].fill(i + 1)
        state = np.zeros(20, np.float32)
        got = model.predict(dict(state=state, images=views, prompt=self.ood), np.zeros((50, 32)))
        np.testing.assert_array_equal(got, full[:, :20])
        self.assertEqual(captured["prompt"], self.ood)
        for i, slot in enumerate(("base_0_rgb", "left_wrist_0_rgb", "right_wrist_0_rgb")):
            np.testing.assert_array_equal(captured["image"][slot], views[cameras[i]][-1])

    def test_reject_nonfinite_tail(self):
        raw = np.zeros((50, 20), np.float32)
        raw[-1, 9] = np.nan
        model = SimpleNamespace(predict=lambda obs, noise: raw)
        policy = Policy(model, prepare_real.describe(self.source, "pi05", 15))
        policy.reset("a", 1)
        with self.assertRaises(ValueError):
            policy.predict(dict(episode_id="a", decision_id=0, horizon=15, prompt=self.known[0]))


if __name__ == "__main__":
    unittest.main()
