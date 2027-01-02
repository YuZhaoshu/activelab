# XPolicyLab adapter

Copy this folder to `my/` in the SDK. Edit `src/xpl_factory.py` to load your
`Model` from local weights and seed any framework-specific generators.
Bundle the model, its licensed dependencies and any robot configuration in
`my/src/` or the standalone Python prefix. The SDK calls the model directly
in an offline worker. Do not start a server or access hardware.

```bash
python3 -B prepare.py --id TEAM01 --version v1 --name MyPolicy --horizon 15 \
  --weights my/weights --policy my/policy.py --src my/src \
  --python-prefix my/python --out work/package
python3 -B debug.py --model work/package --task 019 --request 2 --out runs/debug
```

- `reset()` clears model history each episode. Each decision makes one
  `update_obs(obs)` call followed by `get_action()`.
- `obs["instruction"]` holds the original prompt. `obs["vision"][camera]["color"]`
  holds current uint8 RGB `[480,640,3]`. For history, use the original SDK
  observation at `obs["activelab"]`, including both frames and their timestamps.
- Return a list of dictionaries matching `obs["state"]` or an array `[N,20]`.
  Use little-endian float32 absolute targets in left arm, left gripper, right arm,
  right gripper, camera arm order `[6,1,6,1,6]`. Joints use radians and grippers
  use `[0,1]`. The adapter takes the first K targets and rejects short chunks.
