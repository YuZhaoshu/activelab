# ActiveLab Challenge · Participant SDK 1.1

[Challenge](https://yuzhaoshu.github.io/activelab/challenge.html) · [Download the SDK with public samples](https://github.com/YuZhaoshu/activelab/archive/refs/tags/participant-sdk-v1.1.0.zip) · [Submission specification](specification.md) · [中文指南](README.zh-CN.md) · [中文规范](specification.zh-CN.md)

**Offline preview. Submissions are not open yet.** Use these tools to replay three observations for each of the 16 tasks, check your policy's actions and test the exact archive you will deliver. No robot or camera is required. Do not send checkpoints in GitHub issues or pull requests.

## Try the example

Download the ZIP above and enter the extracted directory containing `doctor.py`. Alternatively, get the same version with Git.

```bash
git clone --depth 1 --branch participant-sdk-v1.1.0 https://github.com/YuZhaoshu/activelab.git activelab-sdk
cd activelab-sdk
```

Use Linux x86_64 with Python 3.10+, NumPy, Pillow, libseccomp.so.2 and Landlock ABI 3 or later. Keep the SDK outside the model directory, the interpreter prefix and system library paths. Run the following commands from the SDK root. Install the host dependencies before disconnecting from the network.

```bash
sha256sum -c SHA256SUMS --quiet
python3 -m venv .sdk-env
. .sdk-env/bin/activate
python -m pip install numpy pillow
python -B doctor.py
python -B debug.py --model example --task 019 --request 2 --out runs/example
python -B selfcheck.py --model example --all --out runs/example-all
```

Expect `DEBUG_OK 2/2` and `SMOKE_OK 48/48`. The example repeats the measured state and cannot be submitted. Use new output paths for each run. A failed host check should be fixed before loading a policy. A virtual environment works for the SDK controller. The submitted model needs a separate, relocatable Python installation.

## Test your model

1. Start with [policy.py](starter/policy.py) and [model.py](starter/src/model.py). Replace the loader, reset logic and inference implementation. The [adapter examples](participant/adapters/) illustrate stateless and history-dependent policies. Their weights and training code are not included.
2. Collect all inference assets in `my/weights/`, the policy in `my/policy.py`, and your model code in `my/src/`. Put an independent CPython prefix with NumPy and your model's dependencies under `my/python/`. Check the [interface and environment requirements](specification.md).
3. Run the following commands. CPU is the default. To use one assigned GPU, append `--gpu "$GPU_UUID"` to doctor, debug, selfcheck and pack using the full UUID from `nvidia-smi -L`.

```bash
python -B prepare.py --id TEAM01 --version v1 --name MyPolicy --horizon 15 \
  --weights my/weights --policy my/policy.py --src my/src \
  --python-prefix my/python --out work/package
python -B doctor.py --model work/package
python -B debug.py --model work/package --task 019 --request 2 --out runs/debug
python -B selfcheck.py --model work/package --all --out runs/check
python -B pack.py --model work/package --report runs/check/report.json --out delivery/TEAM01-v1.tar
```

`pack.py` verifies the model and the first report, builds the tar, extracts it in a fresh directory, starts a new process and replays all 48 requests again. Reserve space for the model directory, tar and extracted copy, plus temporary files. Only run code and interpreters you trust.

## Check the result

- **SMOKE_OK** means all 48 requests passed the offline checks.
- **REVIEW** means an initial joint target needs inspection. The package can be prepared for review. Check units, joint order and any state initialized at reset.
- **REJECTED** means a blocking error or incomplete run. Inspect `model.log`, `requests.jsonl` and `report.json`. The original actions are in `actions.npz`. Correct the issue and repeat the checks.

Keep the original tar and its adjacent `.tar.json` locally. If extraction was interrupted, retry with `python -B recheck.py --archive delivery/TEAM01-v1.tar --out runs/retry` and use the new receipt in `runs/retry/`. Any change to weights, policy or runtime requires a fresh self-check and archive.

When private intake opens, provide only **the original tar** and **the matching recheck.json**. For the example above, these are `delivery/TEAM01-v1.tar` and `delivery/TEAM01-v1.recheck/recheck.json`. Record the archive SHA-256 for verification. Do not put the second receipt inside the tar. The organizers will repeat the checks on public and held-out observations. Offline results are separate from robot scores.
