# All40 真实权重离线接入示例

适用于 π0.5 All40 第 99,999 步和 ActiveLab-VLA All40 第 60,000 步。两套适配器复用各自原始推理路径。示例不附带 checkpoint、模型依赖、机器人驱动或主办方留出样本。请在准备好原始授权材料后操作。

## 1. 准备只读输入

使用已验过摘要并解包的 M2 运行环境和模型。环境目录、checkpoint 目录都要真实存在，目录内不允许软链接、设备节点或管道。下方的 `M2_ROOT` 和 `WORK` 分别指向已解包的只读目录和另一处有足够空间的工作目录。

```text
M2_ROOT/
├── runtime/
│   ├── python/bin/python3.11
│   ├── src/activelab_vla/
│   ├── third_party/openpi/
│   └── var/weights/paligemma_tokenizer.model
└── weights/
    ├── 99999/                        # π0.5
    │   ├── _CHECKPOINT_METADATA
    │   ├── assets/all40_active3_joint20/norm_stats.json
    │   └── params/
    └── 60000/                        # ActiveLab-VLA
        ├── metadata.json
        ├── assets/                   # 含 recipe、tasks、norm_stats 等原始文件
        └── params/
```

## 2. 生成参赛目录

在 SDK 根目录运行以下命令。将 `M2_ROOT` 和 `WORK` 设为自己的真实绝对路径。命令逐份复制选中模型和完整的离线环境，目标目录必须是新目录，不会改写原件。

```bash
python3 -B participant/adapters/prepare_real.py pi05 "$M2_ROOT" "$WORK/pi05/package"
python3 -B participant/adapters/prepare_real.py history "$M2_ROOT" "$WORK/history/package"
```

生成的每个 `package/` 含 `manifest.json`、`policy.py`、`weights/<step>/` 和 `runtime/`。适配脚本放在 `runtime/adapter_native.py`，训练范围说明放在 `runtime/adapter.json`。环境中保留解释器、依赖以及 NVCC 工具的执行权限。权重目录不复制训练器状态。两个模型分别自测和打包。pack.py 自动解包复测，每次仅交付原 tar 与对应的 recheck.json。

默认窗口 K=15。可用 `--horizon 50` 在相同回放输入上检查完整预测块，报告和制品需重新生成。换队伍编号或版本使用 `--submission-id TEAM01 --version v2`。只有另行准备了同一获审 Python 层的开发者才可使用 `--without-python`，离线迁移测试保留默认配置。

## 3. 按 SDK 主说明依次调试和自测

先用 019 单题检查模型加载、时序和输出，随后使用全部 16 题检查接口。每题 3 次决策，源观测间隔 50 帧。两个 checkpoint 均原生预测 50 步。K=15 时仅返回前 15 步，不插值、不限幅、不修改目标值。短窗口结果无法证明在每 15 帧反馈一次的闭环系统中也能正常运行。

| 适配器 | 实际推理 | 建议核对的日志 |
|---|---|---|
| π0.5 | 三路当前 RGB、20 维状态和原始指令输入 OpenPI。按训练统计量反归一化，18 个关节恢复为绝对目标，夹爪保留绝对开度，去除 12 个填充通道。 | `Loaded Pi05 99999`、`request` |
| ActiveLab-VLA | 传递当前画面、帧编号、曝光时间和相机对应的关节状态。原生会话保留前一次决策，上下文长度为 2。每次 reset 创建新会话。 | `Loaded History 60000`。三次决策的 `memory` 末列应依次为 1、2、2。 |

两套模型使用同一组 All40 原子任务训练。工具按原文对照 `tasks.json`，训练目录匹配的任务标为 `All40`，其余标为 `OOD`。仅有 π0.5 层时按原子任务分组推定训练范围，`coverage_source` 会注明依据。所有指令都按协议原文送入模型。组合和长程指令属于训练范围外的诊断，分词失败、超时或动作越界须如实记录，不能替换成短指令或跳过。48 次请求全通过只表明离线接口和动作检查通过。

## 4. 排查问题

- 加载前失败时查解释器与 `ptxas` 可执行权限、文件路径、设备分配和 SDK 的驱动检查。禁止在模型进程中联网安装或拉取权重。
- `All40 inference asset fingerprint mismatch` 表示分词器或归一化文件与该版本不匹配。重新核对来源，保留原有校验。
- 出现 `Training instruction list changed` 时核对权重和任务目录是否来自同一版本。
- 在有 NumPy 的 Python 环境运行 `python3 -B participant/adapters/test_adapters.py -v` 可做轻量接口回归。此测试使用小型替身，真实推理以 SDK 自测及主办方复测日志为准。
