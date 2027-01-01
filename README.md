# ActiveLab 项目主页

这是 ActiveLab 的 GitHub Pages 网站源码，正式地址为 [yuzhaoshu.github.io/activelab/](https://yuzhaoshu.github.io/activelab/)。页面使用静态 HTML、CSS 和原生 JavaScript，所有字体、脚本和媒体随仓库发布。

## 网站内容

- 首页按论文题名、研究问题、任务演示、数据采集、ActiveLab-VLA 和实验结果组织。论文图中的森林绿与鼠尾草绿用于正文界面，金色标出结果表中的 ActiveLab-VLA。Challenge 页工作站照片以及视角定位、精细插入、目标跟踪三个并列示例使用项目首图 PPT 的原始图像。导航品牌和章节标题使用 JetBrains Mono，论文标题、导航和正文使用 Inter，部分数据标注使用 Courier Prime。三款字体和 SIL OFL 授权均在 `assets/vendor/`，由网站自行托管。Challenge 页的 Labels 控制工作站照片中的相机和夹爪标注。
- 全文口径为 53 项任务和 15,600 条轨迹。真机遥操作有 5,600 条，手持 UMI 有 10,000 条。模型使用头部主动相机与左右腕共三路视图。
- 演示目录含 40 项原子技能、10 项组合任务与 3 项长程实验。每个有采集记录的任务与本体组合各选一条示范，共 53 条 PiperX 和 50 条 UMI。长程实验展示真机记录。原子技能样例选自 Clean 条件，结果区同时报告 Clean 与 Random。
- 结果切换显示论文 Fig. 3 的两种背景条件和 Table II 的两个任务层级均值。原子技能仅报告任务成功率。研究图与结果的具体数值分别保存在本站图片及 HTML 表格中。

首页作者和单位直接写在 `index.html` 的 `#project-meta` 内，姓名按论文顺序排列，单位统一列在名单下方。星号标注共同第一作者 Sen Wang 和 Zhaoshu Yu，† 标注通讯作者 Xuanhan Wang，‡ 标注项目负责人 Jingkuan Song 和 Heng Tao Shen。调整署名时请同步更新页尾 BibTeX 的 `author` 字段。引用目前指向项目主页。

### 单位徽标

首页使用带中英文名称的横版标识，按署名顺序链接到各单位官网。图片随网站存放在 `assets/media/affiliations/`，不依赖外部图片服务。以下为原图来源。

- [同济大学](https://www.tongji.edu.cn/images/ylogo.svg)
- [电子科技大学](https://www.uestc.edu.cn/dfiles/12894/logo.png)
- [成都考拉悠然科技有限公司参展资料](https://www.agicexpo.com/ExhibitorView-6409)（[原图](https://s1.iotexpo.com.cn/IOTE/CoLogo/SZ202508/9073B7D0BDEF08D9.png)）

## 细粒度标注展示

首页 [Fine-grained Annotations](https://yuzhaoshu.github.io/activelab/#annotations) 使用两条 PiperX 实录。页面统计只含 40 项原子技能和 10 项组合任务的实际标注段，分别为 4,000 + 2,797 个技能段与 10,400 + 6,594 个操作原语。未执行的示范没有分段。长程标注仍在进行，UMI 不计入分段统计。

- 试管转移取自组合任务 T8 的第 0 号轨迹。头部画面、实例掩码和运动热图来自同一轨迹的 comparison 与 foreground_overlay 视频。热图显示相机运动补偿后相邻帧三维位移的相对大小。按 tracking_complete 的标签顺序从 1 起匹配 instances.npy，在 valid.npy 为真的位置逐帧统计各实例像素数，逐项与 verification.json 的 observed_pixels、observed_frames 核对。掩码覆盖帧数单独取 segmented_frames。
- 玻璃棒交接取自原子技能 pass_the_glass_rod_from_one_gripper_to_the_other 的第 74 号轨迹。用轨迹索引对齐头部和双腕视频。接触文字依据 contact_note 简写，开度曲线来自 observation.state 的第 6 和 13 列（从 0 计），以归一化值的千分之一存储。
- 两条轨迹均按 30 Hz 和轨迹内从 0 开始的帧号展示。meta/sidecar.json 的首尾帧都包含在内，技能与原语名称为便于阅读做了缩写。置信度来自原语的 confidence 字段。三个视图横向合成一条视频以保持同步，封面取自对应示例的第 460 帧和第 146 帧。对外只保留播放素材和页面用到的数值，见 assets/media/annotations/ 和 assets/annotation-data.js。

## 本地预览

在网站仓库中运行以下命令，修改本地 HTML、CSS 或 JavaScript 后刷新浏览器即可查看效果。

```sh
python3 scripts/preview.py
```

打开 [本地项目页](http://127.0.0.1:8000/activelab/)。轻量仓库保留源码和字体，`assets/media/` 下已发布的图片、封面和视频由浏览器直接从 GitHub Pages 加载。预览这些素材需要联网。可用 `--port 8080` 更换端口，按 Ctrl+C 结束预览。

在新设备上重新建立轻量仓库时，使用以下命令。日常在该目录中运行 `git pull --ff-only`、编辑并推送即可。

```sh
git clone --filter=blob:none --no-checkout https://github.com/YuZhaoshu/activelab.git
cd activelab
git sparse-checkout set --no-cone '/*' '!/assets/media/'
git checkout main
```

## Challenge 与榜单

- [Challenge](https://yuzhaoshu.github.io/activelab/challenge.html) 展示 8 项原子技能、5 项组合技能和 3 项长程实验的 PiperX 示范、建议时限、参赛和评测规则。每题 10 轮，共 160 轮。使用 `challenge.html?task=T8#tasks` 直达组合题，`?task=L-T1#tasks` 直达长程题。原子任务按评测台编号，组合任务按 RSS 论文编号。
  修改赛题时运行 `python3 scripts/sync-challenge.py /path/to/protocol.json` 从内部协议生成仅含公开字段的 `assets/pilot.js`，加 `--check` 可校验一致性。随后用 `python3 scripts/refresh-assets.py` 刷新引用。无需复制内部协议和视频到网站。
- [RSS 论文榜单](https://yuzhaoshu.github.io/activelab/leaderboard.html) 默认展示五个模型，按 Clean TSR 降序排列。可切换排序指标，展开模型查看 8 类原子技能、10 项组合任务和 3 项长程实验。数据在 `assets/paper-results.js`，对应 RSS Stage 1 稿第 4 页 Fig. 3 的绘图数据和 Table II。保留原稿均值和精度，各层级单列，任务编号按论文定义。
- [Challenge 榜单](https://yuzhaoshu.github.io/activelab/leaderboard.html?board=challenge) 目前显示 Coming Soon。待有通过审核的真机评测结果后，再接入新协议的公开成绩导出，保留长程实验单列。两个榜单由 `assets/leaderboard.js` 按网址选择。首页保留论文结果摘要。
- [Submit model](https://yuzhaoshu.github.io/activelab/submit.html) 展示[模型包规范](https://yuzhaoshu.github.io/activelab/submit.html#package)和[离线自测示例](https://yuzhaoshu.github.io/activelab/submit.html#quickstart)。正式收件仍为 Coming Soon，网页不接收权重。
- [Participant SDK v1.1 源码](https://github.com/YuZhaoshu/activelab/tree/participant-sdk-v1.1.0) · [完整 ZIP](https://github.com/YuZhaoshu/activelab/archive/refs/tags/participant-sdk-v1.1.0.zip) · [提交规范](https://github.com/YuZhaoshu/activelab/blob/participant-sdk-v1.1.0/specification.md)。发布在独立的 `participant-sdk` 分支，官网固定链接到 `participant-sdk-v1.1.0` 标签。更新时核验参赛者文件清单、样本和校验值，使用新标签并同步更新首页、Challenge 和 Submit model 页面。
- 三个页面共用 `assets/site.css`、`assets/challenge.css` 和 `assets/reading.js`。正式开放比赛前需确认最终规则、申请渠道和成绩来源。预览阶段保留页面的 `noindex` 声明。

## 更新内容和视频

| 文件 | 维护内容 |
| --- | --- |
| `index.html` | 首页署名与单位、论文图和图注、数据集、模型、训练和实验结果表。 |
| `assets/site.css`、`assets/results.css` | 版式、字体、颜色、响应式布局和交互状态。 |
| `assets/tasks.js` | 53 个任务标题、任务族与层级。任务 ID 来自标题，修改前核对已有深链。 |
| `assets/demo-index.js` | 网站任务 ID 对应的真机与 UMI 样例文件名。每一行是一项任务，最后一列可选。 |
| `assets/content.js` | 任务静帧、实验步骤、配对视频与可选 BibTeX。 |
| `assets/media/` | 论文图、示范静帧和本地视频。在 HTML 与数据配置中使用以 `./assets/` 开头的相对路径。 |

### 首页论文信息

首页通栏展示论文标题，下方依次为作者和角色、单位和 Resources。Resources 包含论文全文（PDF）、Dataset、参赛 SDK 和榜单。Dataset 暂不提供下载，开放时在对应的 `<a>` 上添加 `href` 并移除 `role`、`aria-disabled` 和占位提示 `title`。更新公开资源时修改 `index.html` 的 `#project-meta`，SDK 版本链接需与 Challenge 和 Submit model 页保持一致。原先的试管移架演示仍位于第 47 项任务中。

### 每项任务的样例

在任务目录点选任务可以取得可分享的 `?task=…#tasks` 链接。采集样例位于 `assets/media/demos/`。每个文件名前缀对应同一次采集。

真机示教优先选用 B 机。现有 47 项使用 B 机，编号 01、03、04、05、10、15 只有 A 机示教，沿用这 6 项原片。50 项手持 UMI 独立采集。编号对应 `assets/demo-index.js` 的任务顺序，文件名 `NN-piper-bEEE` 中的 `EEE` 是该任务合并数据集中的 episode 索引（从 0 开始）。同组封面、合成和三个单视角需一起更新。

| 后缀 | 内容 |
| --- | --- |
| `.mp4` | 同步三视角视频。左侧为头部，右上为左腕，右下为右腕。 |
| `-head.mp4`、`-left.mp4`、`-right.mp4` | 对应相机的独立视频，使用相同的起止位置和时间基准。 |
| `.webp` | 当前示范的合成视图封面。 |

样例以真实速度保留完整轨迹，网页版本为 H.264、15 fps。替换某条样例时，为整组视频与封面使用新的文件名前缀，并更新索引，避免浏览器复用旧缓存。同一次示范切换相机会保留播放进度，换本体后从头播放。页面只为当前选择加载视频。图库支持延时悬停预览、点击固定、移动端点选、按层级和本体筛选。

论文中的连续帧用 `taskDemos[id].frames` 保存，格式为 `{label, image}`。独立静帧与视频可放在 `taskDemos[id].views`。既有的 `comparisons`、`skills` 与 `rollouts` 也可接入额外发布的视频对比、技能演示和带时间戳的步骤。

## 同步和发布

1. 在网站仓库运行 `git status --short --branch`。本地工作区干净时，可先用 `git pull --ff-only` 同步远端。
2. 改完内容后运行以下命令。脚本用内容哈希更新 CSS、JavaScript 和子模块的引用，避免访问者继续看到缓存的老版本。

   ```sh
   python3 scripts/refresh-assets.py
   git diff --check
   git status --short
   ```

3. 在本地预览检查此次改动。用 `git add` 指定本次更新的文件，核对暂存区后提交并推送到 `main`。

   ```sh
   git diff --cached --stat
   git commit -m "Update ActiveLab project page"
   git push origin main
   ```

4. GitHub Pages 的发布源为 **main / (root)**。在部署成功后打开原始网址核验本次变更。部署及边缘缓存更新可能需要几分钟。 [发布设置](https://github.com/YuZhaoshu/activelab/settings/pages) · [部署记录](https://github.com/YuZhaoshu/activelab/actions) · [正式网站](https://yuzhaoshu.github.io/activelab/)
