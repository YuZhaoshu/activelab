# ActiveLab Challenge · Participant SDK 1.1

[中文](README.zh-CN.md) · [Download SDK + public samples](https://github.com/YuZhaoshu/activelab/archive/refs/heads/participant-sdk.zip) · [Interface specification](specification.md) · [Challenge](https://yuzhaoshu.github.io/activelab/challenge.html)

**Submissions are closed.** Test locally on 16 recorded tasks × 3 observations. No robot is required.

## 1. Check your setup

Use Linux x86_64, Python 3.10+, libseccomp.so.2 and Landlock ABI ≥ 3. From the extracted SDK directory, run

```bash
sha256sum -c SHA256SUMS --quiet
python3 -m venv .sdk-env
. .sdk-env/bin/activate
python -m pip install numpy pillow
python -B doctor.py
python -B selfcheck.py --model example --all --out runs/example
```

Expect `SMOKE_OK 48/48`. The example only repeats the observed state. Use a new output path for each run.

## 2. Connect your policy

Copy the [XPolicyLab adapter](participant/adapters/xpolicylab/) or [minimal adapter](starter/) to `my/`. Set up model loading, reset and prediction in the chosen adapter.

- **Input** · English instruction, 20 state values and two RGB frames per camera (head, left wrist, right wrist).
- **Output** · Absolute targets as a finite float32 array of shape `[15, 20]`. Follow the state order. Use radians for joints and [0, 1] for grippers. [Channel order and limits](specification.md)
- **Files** · Put checkpoints, configs, tokenizer and normalization data in `my/weights/`. Supply a relocatable CPython 3.10–3.13 installation with all dependencies in `my/python/`. The model runs offline without external caches or an activated environment.

## 3. Debug, test and pack

CPU is the default. For one GPU, append `--gpu "$GPU_UUID"` to doctor, debug, selfcheck, pack and recheck. Get the full UUID from `nvidia-smi -L`.

```bash
python -B prepare.py --id TEAM01 --version v1 --name MyPolicy --horizon 15 \
  --weights my/weights --policy my/policy.py --src my/src \
  --python-prefix my/python --out work/package
python -B doctor.py --model work/package
python -B debug.py --model work/package --task 019 --request 2 --out runs/debug
python -B selfcheck.py --model work/package --all --out runs/check
python -B pack.py --model work/package --report runs/check/report.json --out delivery/model.tar
```

`pack.py` extracts the archive into a clean directory and repeats all 48 requests. Allow space for the package, archive and extracted copy. If interrupted, keep `model.tar.json` beside the archive and run `python -B recheck.py --archive delivery/model.tar --out runs/retry`.

- **SMOKE_OK** · All checks passed.
- **REVIEW** · A first joint target differs by more than 20°. Check units and reset state. Eligible for manual review.
- **REJECTED** · Inspect `model.log`, `requests.jsonl` and `report.json`. Fix the error and repeat step 3.

## 4. Submit when Eval opens

1. **Hugging Face · private.** Upload only `delivery/model.tar` and `delivery/model.recheck/recheck.json` to one commit of a private model repository. Grant organizers read access. Keep the receipt separate. Use the original uncompressed tar (64 GiB contents, 65 GiB total, 250,000 entries maximum). Exclude credentials, caches and training data.
2. **GitHub · public.** Fork this repository, branch from `participant-sdk`, and open a PR **against that branch**. Add `policy/TEAM01/v1/` using your own team ID and version. Include the exact `policy.py` and `src/` used for packing, `requirements.txt` or `environment.yml`, and a README with reproduction steps. Use the [PR template](policy/README.md). Keep private repository details, contact data, credentials and weights out of Git.
3. **[Eval](https://yuzhaoshu.github.io/activelab/eval.html).** Enter team and model details, PR URL and head commit, Hugging Face repo ID and commit, both file paths and archive SHA-256. Use both full 40-character commit IDs. Organizers verify the code and archive, then replay public and held-out samples before robot testing.

For changes to code, weights or runtime, use a new version and repeat steps 3–4.
