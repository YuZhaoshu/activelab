# ActiveLab Challenge  ·  Participant SDK 1.1

**目标**　把自己的模型、权重和依赖装进可搬迁的提交包，用打包后的文件再完整运行一次。全程使用已录制的公开观测，无需机器人、相机或主办方账号。

[提交规范](specification.zh-CN.md)　·　[策略模板](starter/policy.py)　·　[两套真实模型适配示例](participant/adapters/README.md)　·　[16 题协议](config/protocol.json)

## 1　检查本机

在 Linux x86_64 解压 SDK 并进入根目录。主控需要 Python 3.10+、NumPy、Pillow、libseccomp.so.2 和 Landlock ABI ≥ 3。模型依赖由你提供。以下示例默认 CPU，使用单卡时请在 doctor、debug、selfcheck、pack 和 recheck 命令中加上 `--gpu "$GPU_UUID"`。用 `nvidia-smi -L` 查自己获分配的 GPU 完整 UUID。所有输出路径都要是新路径。

```bash
sha256sum -c SHA256SUMS --quiet
python3 -B doctor.py
python3 -B debug.py --model example --task 019 --request 2 --out runs/example
```

示例直接返回观测状态，只用于核对工具与数据，不能参加比赛。第一次运行前请预留工作目录、归档和解包目录三份空间，另留日志、缓存和原始模型空间。一个 20 GiB 的模型在源文件之外建议至少预留 65 GiB。

## 2　接入自己的策略

复制 `starter/policy.py` 和 `starter/src/`，在 `src/model.py` 实现模型加载、清空历史和预测。把权重、配置、归一化统计、分词器准备到 `my/weights/`，将独立 Python 解释器与依赖导出到 `my/python/`，不要依赖开发机上已激活的环境。模型可以使用任意框架，需自行处理版本和扩展库。

```bash
python3 -B prepare.py --id TEAM01 --version v1 --name MyPolicy --horizon 15 \
  --weights my/weights --policy my/policy.py --src my/src \
  --python-prefix my/python --out work/package
python3 -B doctor.py --model work/package
```

## 3　调试、自测、打包

```bash
python3 -B debug.py --model work/package --task 019 --request 2 --out runs/debug
python3 -B selfcheck.py --model work/package --all --out runs/check
python3 -B pack.py --model work/package --report runs/check/report.json --out delivery/TEAM01-v1.tar
```

- **调试**　单题从第一次请求开始回放，保留该题历史，直到指定请求。省略 `--request` 跑完整题。调试结果不能用于提交。
- **自测**　先预热两次，随后每题重置一次，共 16 题 × 3 次推理。检查断网启动、加载、时序、输出协议与动作。动作与示范不一样也可以通过。
- **打包**　先核验自测报告与目录摘要，生成 tar。随后自动解到全新目录，用包内解释器重新加载并回放 48 次，核对两次公开输入、动作摘要和分级差异。解包后产生独立回执。不要修改或再次压缩原 tar。

**最终只交下面两件文件**，并在提交渠道填写原 tar 的 SHA-256。其他日志、样本、原始动作和解包目录留在本机。

```text
delivery/TEAM01-v1.tar
delivery/TEAM01-v1.recheck/recheck.json
```

同名 `.tar.json` 是本地打包凭据。若解包阶段因空间不足等中断，保留它和原 tar，解决问题后用下方命令重试。提交本次新目录下的 `recheck.json`。更换代码、环境或权重后，需重新生成目录、自测和打包。

```bash
python3 -B recheck.py --archive delivery/TEAM01-v1.tar --out runs/retry
```

## 4　读懂结果

| 结果 | 含义与处理 |
| --- | --- |
| SMOKE_OK | 48 条严格通过。确认解包复测也完成，再交付两件文件。 |
| REVIEW | 含首目标衔接警告，允许提交。检查单位、参考系、历史初始化和动作顺序，主办方会独立复核。 |
| REJECTED | 存在阻断项或推理中断。修复再测，不生成有效的交付回执。 |

`report.json` 中的 `valid / review / failed` 分别是严格通过、待复核和阻断的已返回请求数。还要检查 `error` 和 `completed`，启动失败时可能一条动作都没有。退出码 0 表示流程完成，可能含 REVIEW，1 表示拒绝，2 表示命令、输入或验包失败。提交前以 `recheck.json` 的综合结论为准。

遇到问题时，先看 `model.log` 中的加载错误，再查 `requests.jsonl` 对应任务和请求。原始预测保存在 `actions.npz`，例如 `r031`。请求从 1 编号，动作步与通道从 0 编号。打包后复测日志位于 `*.recheck/public/`。

离线回放只检查能否部署和输出动作。主办方会在独立目录复测公开集和留出集。真机测试需另外审批，比赛表现由现场评测决定。
