# ActiveLab 项目主页

这是 ActiveLab 的 GitHub Pages 网站源码，正式地址为 [yuzhaoshu.github.io/activelab/](https://yuzhaoshu.github.io/activelab/)。页面使用静态 HTML、CSS 和原生 JavaScript，所有字体、脚本和媒体随仓库发布。

## 网站内容

- 首页按论文题名、研究问题、任务演示、数据采集、ActiveLab-VLA 和实验结果组织。论文图中的森林绿与鼠尾草绿用于正文界面，金色标出结果表中的 ActiveLab-VLA。首页工作站照片以及视角定位、精细插入、目标跟踪三个并列示例使用项目首图 PPT 的原始图像。标题和导航使用 JetBrains Mono，正文使用 Inter，图注使用 Courier Prime。三款字体和 SIL OFL 授权均在 `assets/vendor/`，由网站自行托管。首屏用 Setup 切换到三臂工作站照片，Labels 控制相机和夹爪标注，Demo 返回实拍。
- 全文口径为 53 项任务和 15,600 条轨迹。真机遥操作有 5,600 条，手持 UMI 有 10,000 条。模型使用头部主动相机与左右腕共三路视图。
- 演示目录含 40 项原子技能、10 项组合任务与 3 项长程实验。每个有采集记录的任务与本体组合各选一条示范，共 53 条 PiperX 和 50 条 UMI。长程实验展示真机记录。原子技能样例选自 Clean 条件，结果区同时报告 Clean 与 Random。
- 结果切换显示论文 Fig. 3 的两种背景条件和 Table II 的两个任务层级均值。原子技能仅报告任务成功率。研究图与结果的具体数值分别保存在本站图片及 HTML 表格中。

页尾 BibTeX 使用全文题名与项目主页 URL。正式作者、论文链接和发表信息确定后，可在 `assets/content.js` 的 `bibtex` 配置和 `index.html` 的静态引用中同步更新。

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

## 更新内容和视频

| 文件 | 维护内容 |
| --- | --- |
| `index.html` | 首页、论文图和图注、数据集、模型、训练和实验结果表。 |
| `assets/site.css`、`assets/results.css` | 版式、字体、颜色、响应式布局和交互状态。 |
| `assets/tasks.js` | 53 个任务标题、任务族与层级。任务 ID 来自标题，修改前核对已有深链。 |
| `assets/demo-index.js` | 网站任务 ID 对应的真机与 UMI 样例文件名。每一行是一项任务，最后一列可选。 |
| `assets/content.js` | 作者、机构、已公开资源、首页视频、任务静帧、实验步骤、配对视频与可选 BibTeX。 |
| `assets/media/` | 论文图、示范静帧和本地视频。在 HTML 与数据配置中使用以 `./assets/` 开头的相对路径。 |

### 首屏实拍与动作导览

首屏播放任务库中的 PiperX 试管移架实拍（`47-piper-b059.mp4`，23.8 秒）。左臂从左侧试管架取管，右臂接过后插入右侧试管架。以同一条视频同步展示主动相机、左腕与右腕。视口外、标签页隐藏或切换至工作站照片时自动暂停。启用减少动态或省流量时，按播放键开始。

`assets/content.js` 中的 `hero.task` 对应 `assets/demo-index.js` 中的任务 ID。三臂时间线由 `hero.tracks` 配置，每段为 `[起始秒, 结束秒, 英文短标签, 动作说明]`。时间是对公开录像的目视分段，仅用于观看和跳转，不作为基准标注或评测数据。更换任务时要同步核对视频、标题、说明和各段时间。设为 `hero: null` 可仅展示工作站照片。

### 每项任务的样例

在任务目录点选任务可以取得可分享的 `?task=…#tasks` 链接。采集样例位于 `assets/media/demos/`。每个文件名前缀对应同一次采集。

真机示教优先选用 B 机。现有 47 项使用 B 机，编号 01、03、04、05、10、15 只有 A 机示教，沿用这 6 项原片。50 项手持 UMI 独立采集。编号对应 `assets/demo-index.js` 的任务顺序，文件名 `NN-piper-bEEE` 中的 `EEE` 是该任务合并数据集中的 episode 索引（从 0 开始）。同组封面、合成和三个单视角需一起更新。第 47 项也用于首屏，更换时同步更新三臂动作导览。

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
