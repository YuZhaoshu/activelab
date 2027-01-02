# ActiveLab Challenge · Submission specification 1.1

[Quick start](README.md) · [中文规范](specification.zh-CN.md) · [Submission page](https://yuzhaoshu.github.io/activelab/eval.html)

This preview defines the offline interface and package format. Dates, training split and competition resource quotas remain provisional. Submissions are closed. Prepare one checkpoint for all 16 tasks. Use a new version and repeat all tests if any part changes. Reports from SDK 1.0 do not include the required archive recheck.

## 1. Deliverables

Use [prepare.py](prepare.py) to build the model directory and [check.py](check.py) with `--pack` to check and archive it. The tar holds your model and initial report. The separate receipt is generated only after a successful or reviewable full replay from a clean extraction.

```text
TEAM01-v1.tar
├── package/
│   ├── manifest.json
│   ├── policy.py
│   ├── weights/
│   └── runtime/
│       ├── python/
│       └── src/
└── selfcheck.json

recheck.json
```

- **manifest.json** records team ID, model name, version, protocol digest, task order and action horizon. IDs and versions start with an alphanumeric character and may contain ASCII letters, digits, period, underscore or hyphen. Maximum length is 64. The generated `internal-adapter` field selects the loading interface. It conveys no approval.
- **weights/** contains the checkpoint, configuration, statistics, tokenizers and all offline assets required for inference. Do not ship training data, optimizers, credentials or personal caches.
- **runtime/** contains your Python prefix, source and native libraries. Preserve executable permissions. Only regular files and directories are allowed. Remove links, sockets, device nodes and pipes.
- **recheck.json** binds the archive SHA-256 to the model, original self-check and second public run. Repacking invalidates the receipt. The adjacent local `.tar.json` is a packing record, not a third submission file.

Limits are 64 GiB of content, 65 GiB per archive, 250,000 entries and 16 MiB per report. Only include assets you have permission to share.

## 2. Runtime

The current offline host is Linux x86_64, Ubuntu 22.04, glibc 2.35, one NVIDIA GeForce RTX 4090 and driver 580.196.07. The host provides the operating system, driver and evaluation runner. Competition memory and timing quotas have not been finalized.

Use a relocatable CPython 3.10–3.13 prefix containing the interpreter, standard library, NumPy, site-packages, framework, custom operators and any required runtime tools. Structural checks cover this version range. Real checkpoint runs used Python 3.11. A regular venv, Docker image or requirements file alone cannot be loaded. The organizer will not install packages or activate a shell environment.

The runner invokes the packaged interpreter with `-I -S` and adds packaged site-packages explicitly. Do not rely on .pth files, user site packages, network downloads, absolute development paths or system caches. Write temporary files only to the scratch space provided. The model must not access robot hardware, other submissions or the evaluator's data directory.

Preview defaults allow 600 seconds to start and 480 seconds per warm-up or debug request. The participant full check defaults to 120 seconds per request. Organizer offline replays default to 10 seconds after warm-up. These limits do not define the live control rate.

## 3. Policy interface

[policy.py](starter/policy.py) must expose `make_policy(weights, runtime)`. Both arguments are read-only pathlib.Path values. Load the model once and return an object with the following methods.

- `reset(episode_id, seed)` clears history, caches and per-episode random state. Return `dict(episode_id=episode_id, decision_id=0)`. Offline replay uses seed 0.
- `predict(obs)` returns a finite, little-endian float32 NumPy array of absolute targets with shape `[K, 20]`. Use K = 15 for the preview. Return 50 steps only when agreed with the organizers. Convert tensors, relative actions and normalized outputs in your adapter.

| Observation | Definition |
| --- | --- |
| images | Three RGB uint8 arrays of shape [2,480,640,3] keyed by head.active_view, left.wrist and right.wrist. Each pair contains an earlier frame, about half a second back, and the current frame. The external evidence camera is excluded. |
| state | float32 [20]. Indices 0–5 are left J1–J6, 6 is the left gripper, 7–12 are right J1–J6, 13 is the right gripper and 14–19 are camera arm J1–J6. Output uses the same order. |
| prompt | Original English instruction from the [task protocol](config/protocol.json). |
| horizon, bounds | Requested K and per-joint limits. Joint angles use radians. Gripper positions range from 0 to 1. |
| episode_id, decision_id, request_id | Episode identifier, zero-based decision index and request identifier. |
| frame_ids, camera_times, camera_joints, camera_joints_valid | Frame and exposure metadata, camera joint measurements and validity flags. See the [observation loader](activelab_check/suite.py) and [wire format](activelab_check/wire.py). |

## 4. Offline checks

Each replay uses three requests per task after warm-up. The 16 tasks cover eight atomic skills, five compositional tasks and three long-horizon experiments. Observations come from recorded demonstrations at a stride of 50 frames. A clip may start mid-motion. Actions do not change the next observation. Never look up answers by sample ID.

The CLI and local `summary.json` show **PASS** or **FAIL** for the current run. Warnings include the task, request, joint and initial gap. A debug pass covers only the requested observations. The raw per-request grades below remain in `report.json` and the archive receipt for organizer review.

| Grade | Rule | Outcome |
| --- | --- | --- |
| PASS | All protocol and action checks pass. | Counts as a strict pass. |
| REVIEW | The gap between a measured joint angle and the first target exceeds 20°, with all other checks passing. | Warning only. The original prediction is preserved for organizer review. |
| FAIL | Absolute joint limits, gripper tolerance or the 5° within-block step limit are violated, including alongside a large first gap. | Fix the policy and repeat the checks. |

Gripper overshoot of up to 0.03 is logged as a projection. Raw predictions are preserved. See [limits](activelab_check/lab_profile.json) and [grading code](participant/grading.py). Invalid shapes, wrong types, non-finite values, startup failures, timeouts and incomplete runs also block acceptance.

The most severe outcome across the two participant checks and two organizer checks determines the result. Public inputs must match. Floating-point differences are recorded separately. No offline report permits robot execution or determines a competition score.
