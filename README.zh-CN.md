# ActiveLab Challenge · 参赛 SDK 1.1

[English](README.md) · [下载 SDK 和样本](https://github.com/YuZhaoshu/activelab/archive/refs/heads/participant-sdk.zip) · [接口与限位](specification.zh-CN.md) · [Eval](https://yuzhaoshu.github.io/activelab/eval.html)

**暂未开放提交。** 用 16 项任务的真实录制数据离线检查模型，每项 3 次请求。无需连接真机。

## 1. 跑通示例

Linux x86_64、Python 3.10+、libseccomp.so.2、Landlock ABI ≥ 3。在 SDK 根目录运行。

```bash
sha256sum -c SHA256SUMS --quiet
python -m pip install numpy pillow
python -B check.py
```

示例返回当前状态，预期为 `PASS 48/48`。默认使用 CPU。单卡运行时给 `check.py` 加 `--gpu GPU-完整UUID`，用 `nvidia-smi -L` 查询。

## 2. 接入模型

运行 `cp -R starter my`，编辑 [my/src/model.py](starter/src/model.py)。也可以直接复制 [XPolicyLab 适配器](participant/adapters/xpolicylab/) 为 `my/`。

- `load_model(weights)` 加载一次，返回实现 `reset()` 和 `predict(obs, previous_observations, rng)` 的对象。每回合重置，模板保留上一次观测。
- 输入为英文指令、20 维状态、头部及左右腕各两帧 RGB。返回有限的 `float32[15,20]` 绝对目标，通道顺序与状态一致。关节用弧度，夹爪范围为 [0, 1]。
- 在 `my/weights/` 放权重、配置和预处理资源，在 `my/python/` 放可迁移的 CPython 3.10–3.13、NumPy 和全部推理依赖。模型须能断网运行，不能依赖外部缓存或普通 venv。

## 3. 自测与打包

```bash
python -B prepare.py --id TEAM01 --version v1 --name MyPolicy --horizon 15 \
  --weights my/weights --policy my/policy.py --src my/src \
  --python-prefix my/python --out work/package
python -B check.py --model work/package --pack delivery/model.tar
```

`--pack` 在全量自测通过后自动打包，解包到新目录再测 48 次。单题调试用 `python -B check.py --model work/package --task 019 --request 2`。每次使用新路径，预留模型目录、归档和解包副本的空间。

- **PASS** 表示本轮离线检查通过。单独的首目标关节差超过 20° 会在 `summary.json` 中提示，允许交付，主办方复核。离线检查不代表任务成功或真机放行。
- **FAIL** 时查看 `report.json`、`requests.jsonl` 和 `model.log`。修复后重新检测。

## 4. 开放后提交

1. **GitHub PR** 以 `participant-sdk` 为目标分支，在 `policy/TEAM01/v1/` 提交与包内一致的 `policy.py` 和 `src/`，附环境说明和复现步骤。按 [PR 模板](policy/README.md) 填写。
2. **Hugging Face 私有仓库** 同一次提交上传原始 `delivery/model.tar` 和独立的 `delivery/model.recheck/recheck.json`，授权主办方只读。勿上传凭证或训练数据。归档上限 65 GiB，详见[规范](specification.zh-CN.md)。
3. **[Eval](https://yuzhaoshu.github.io/activelab/eval.html)** 填写展示队名和一家主要单位。Team ID 必须与 `--id` 和 PR 目录一致。登记 PR、模型仓库、各自 40 位提交 ID、文件路径和归档 SHA-256。代码、权重或环境变更后请更新版本并重测。
