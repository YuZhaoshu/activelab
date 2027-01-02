# ActiveLab Challenge · 参赛 SDK 1.1

[English](README.md) · [下载 SDK 和公开样本](https://github.com/YuZhaoshu/activelab/archive/refs/heads/participant-sdk.zip) · [接口规范](specification.zh-CN.md) · [赛题与计分](https://yuzhaoshu.github.io/activelab/challenge.html)

**暂未开放提交。** 使用 16 项任务的录制数据，每项回放 3 次观测，无需连接真机。

## 1. 检查环境

使用 Linux x86_64、Python 3.10+、libseccomp.so.2 和 Landlock ABI ≥ 3。在解压后的 SDK 根目录运行以下命令。

```bash
sha256sum -c SHA256SUMS --quiet
python3 -m venv .sdk-env
. .sdk-env/bin/activate
python -m pip install numpy pillow
python -B doctor.py
python -B selfcheck.py --model example --all --out runs/example
```

示例只返回当前状态，预期结果为 `SMOKE_OK 48/48`。每次运行请使用新的输出路径。

## 2. 接入模型

将 [XPolicyLab 适配器](participant/adapters/xpolicylab/) 或[基础模板](starter/) 复制为 `my/`，接入加载、重置和推理逻辑。

- **输入**为英文指令、20 维状态及头部、左腕、右腕三路 RGB 图像，每路两帧。
- **输出**为形状 `[15, 20]` 的 float32 绝对目标，所有数值必须有限。通道顺序与状态相同，关节用弧度，夹爪取值为 [0, 1]。详见[通道与限位](specification.zh-CN.md)。
- **文件**包括 `my/weights/` 中的权重、配置、分词器和归一化参数，以及 `my/python/` 中可搬迁的 CPython 3.10–3.13 和全部依赖。模型需断网运行，不能依赖外部缓存或环境激活。

## 3. 调试、自测、打包

默认使用 CPU。单卡推理时，用 `nvidia-smi -L` 查询完整 UUID，在 doctor、debug、selfcheck、pack 和 recheck 命令后加 `--gpu "$GPU_UUID"`。

```bash
python -B prepare.py --id TEAM01 --version v1 --name MyPolicy --horizon 15 \
  --weights my/weights --policy my/policy.py --src my/src \
  --python-prefix my/python --out work/package
python -B doctor.py --model work/package
python -B debug.py --model work/package --task 019 --request 2 --out runs/debug
python -B selfcheck.py --model work/package --all --out runs/check
python -B pack.py --model work/package --report runs/check/report.json --out delivery/model.tar
```

`pack.py` 自动解包到新目录并复测 48 次。预留模型目录、归档和解包副本三份空间。中断时请在归档旁保留 `model.tar.json`，运行 `python -B recheck.py --archive delivery/model.tar --out runs/retry` 重试。

- **SMOKE_OK** 表示全部通过。
- **REVIEW** 表示首目标关节偏差超过 20°。请检查单位与初始状态，可提交人工复核。
- **REJECTED** 表示检测失败。查看 `model.log`、`requests.jsonl` 和 `report.json`，修复后重跑第 3 步。

## 4. 提交（待开放）

1. **Hugging Face 私有模型仓库**。同一版本只交 `delivery/model.tar` 和独立的 `delivery/model.recheck/recheck.json`，给主办方只读权限。保留未压缩原包，内容不超过 64 GiB，归档不超过 65 GiB，最多 25 万个条目。移除凭证、缓存和训练数据。
2. **GitHub 公开 PR**。Fork 本仓库，从 `participant-sdk` 新建分支，PR 也以 `participant-sdk` 为目标。用自己的队伍 ID 和版本建立 `policy/TEAM01/v1/`，放入与打包时完全一致的 `policy.py`、`src/`，以及 `requirements.txt` 或 `environment.yml`、复现说明 README。按 [PR 模板](policy/README.md) 填写，勿公开私有仓库信息、联系方式、令牌和权重。
3. **[Eval](https://yuzhaoshu.github.io/activelab/eval.html) 登记**。填写队伍和模型信息、PR 链接及最新提交 ID、Hugging Face 仓库 ID 及提交 ID、两个文件的相对路径和归档 SHA-256。两处提交 ID 均为完整 40 位。主办方核对代码与归档，独立复测公开集和留出集，再安排真机评测。

权重、代码或环境变更后，更新版本并重跑第 3、4 步。
