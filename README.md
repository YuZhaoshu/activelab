# ActiveLab Challenge · Participant SDK 1.1

[中文](README.zh-CN.md) · [Download SDK and samples](https://github.com/YuZhaoshu/activelab/archive/refs/heads/participant-sdk.zip) · [Interface and limits](specification.md) · [Eval](https://yuzhaoshu.github.io/activelab/eval.html)

**Submissions are closed.** Test your policy offline with three recorded observations per task across 16 tasks. No robot is required.

## 1. Run the example

Use Linux x86_64, Python 3.10+, libseccomp.so.2 and Landlock ABI ≥ 3. From the SDK root, run

```bash
sha256sum -c SHA256SUMS --quiet
python -m pip install numpy pillow
python -B check.py
```

The example repeats the current state. Expect `PASS 48/48`. CPU is the default. For one GPU, append `--gpu "$GPU_UUID"` to `check.py` using the full UUID from `nvidia-smi -L`.

## 2. Connect your policy

Run `cp -R starter my` and edit [my/src/model.py](starter/src/model.py). For XPolicyLab, copy the [optional adapter](participant/adapters/xpolicylab/) to `my/` instead.

- Implement `load_model(weights)` once. Return an object with `reset()` for each episode and `predict(obs, previous_observations, rng)` for each request. The starter keeps one previous observation.
- Inputs include an English instruction, a 20-channel state and two RGB frames per camera (head and both wrists). Return finite `float32[15,20]` absolute targets in state order. Use radians for joints and [0, 1] for grippers.
- Put weights, configuration and preprocessing assets in `my/weights/`. Bundle a relocatable CPython 3.10–3.13, NumPy and all inference dependencies in `my/python/`. The model must run offline without external caches or a host-dependent venv.

## 3. Check and pack

```bash
python -B prepare.py --id TEAM01 --version v1 --name MyPolicy --horizon 15 \
  --weights my/weights --policy my/policy.py --src my/src \
  --python-prefix my/python --out work/package
python -B check.py --model work/package --pack delivery/model.tar
```

`--pack` checks all 48 requests, packs the model, extracts the archive into a fresh directory and repeats the check. To debug one task, run `python -B check.py --model work/package --task 019 --request 2`. Use new output paths and allow space for the package, archive and extracted copy.

- **PASS** covers this offline run only. An isolated initial joint gap over 20° appears as a warning in `summary.json`. You can submit it for review. Passing gives no task score or robot clearance.
- **FAIL** means the check is blocked. Inspect `report.json`, `requests.jsonl` and `model.log`, fix the issue and rerun.

## 4. When submissions open

1. **GitHub PR** — Target `participant-sdk`. Add `policy/TEAM01/v1/` with byte-identical `policy.py` and `src/`, the dependency file and reproduction instructions. Follow the [PR template](policy/README.md).
2. **Private Hugging Face repository** — Upload the original `delivery/model.tar` and separate `delivery/model.recheck/recheck.json` in one commit. Grant organizers read access. Exclude credentials and training data. See [archive limits](specification.md) including the 65 GiB cap.
3. **[Eval](https://yuzhaoshu.github.io/activelab/eval.html)** — Enter your display name and one primary organization. Team ID must match `--id` and the PR folder. Register the PR URL and repository ID, both full 40-character commit IDs, file paths and archive SHA-256. Bump the version and rerun if code, weights or dependencies change.
