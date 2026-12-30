# 口播花字渲染流程

这是一个独立的本地流程。它用真实口播和产品实拍素材，生成带字幕和花字的 1080×1920 竖屏视频。每个视频或平台使用一份配置。

这个流程不连接 DaVinci Resolve（达芬奇剪辑软件），也不使用仓库根目录的命令行工具和 `skills/` 下的技能。它不上传文件，不添加音乐，输出 MP4、SRT 字幕、透明花字图片和质检报告，不生成 FCPXML（Final Cut Pro 交换格式）。

## 安装

本流程需要 Python 3.10 或更高版本。仓库根目录的工具仍支持 Python 3.9。

此外还需要：

- FFmpeg 和 ffprobe（视频处理工具）。质检使用 `-fps_mode passthrough`，旧版 FFmpeg 可能不支持。
- Node.js 18 或更高版本。
- Chrome 或 Chromium 浏览器。
- 使用者自行提供的字体文件。不要把字体提交到仓库。

在本目录安装依赖：

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-asr.txt   # 成片重新转写时需要
npm ci                                 # 安装 package-lock.json 固定的 puppeteer-core 23.11.1；node_modules 不提交
```

把以下字体放进同一个目录，再用下文的 `KOUBO_FONT_DIR` 指定该目录：

- `MiSans-Heavy.ttf`
- `Geist-VariableFont_wght.ttf`

## 运行新产品

1. 确认本次产品、活动价格、截止时间和最终脚本。不要沿用旧活动。
2. 建立素材索引。排除废片、场记板、遮挡标签的镜头和该品牌禁用的画面。
3. 把 `examples/demo.json` 复制到仓库外的私有项目目录。每个平台单独一份配置。
4. 填写原片中保留的音频区间、镜头、字幕、花字和已确认脚本。配置中的时间都是原始口播粗剪的秒数。程序负责拼接，并按 `speed` 加速（默认 1.15 倍）。把音频切点选在静音低谷。
5. 设置环境并运行：

```sh
export KOUBO_FONT_DIR="/path/to/fonts"
export KOUBO_CHROME="/path/to/chrome"              # 可选，默认自动查找
export KOUBO_NODE_MODULES="/path/to/node_modules"  # 可选

python3 run.py validate --config "$PROJECT/video.json"
python3 run.py overlay  --config "$PROJECT/video.json" --work "$PROJECT/preview-work"
python3 run.py all      --config "$PROJECT/video.json" --media-root "$PROJECT/media" --work "$PROJECT/video-work"
```

单独重跑质检：

```sh
python3 run.py qa --config "$PROJECT/video.json" --media-root "$PROJECT/media" --work "$PROJECT/video-work"
```

`--skip-asr` 跳过成片转写，只用于调试。使用它时，质检结果标记为 `incomplete`（未完成）。

输出保存在工作目录中，包括以配置中 `name` 命名的 MP4 和 SRT、`qa_report.json`、`qa_sheet.jpg`、`transcript.txt`、`script-check.md` 和中间文件。`overlay`、`render` 和 `all` 各自使用新的空目录，`base` 为中间视频保留名。只有 `qa` 复用成片目录。它通过 `render_hashes.json` 核对配置、成片、字体和排版报告，旧版缺少指纹时需在新目录重新渲染。成片音视频时长相差超过两帧会报错。

在已确认脚本中用“日常价99元，活动价79元”这样的明确标签分别标注两种价。每种价格只允许一个金额。价格仅上屏。转写检查可识别跨段禁词及常见带元或块的价格，中文数字和同音词仍需人工复核。

## 配置

| 字段 | 说明 |
|---|---|
| `schema` | 固定为 `1` |
| `name`、`product`、`platform` | 输出文件名、产品、平台 |
| `speed` | 默认 `1.15`。口播画面和音频同步加速，B-roll（插入的实拍镜头）保持原速 |
| `audio` | `source`，以及按顺序保留的 `segments: [[开始, 结束], ...]` |
| `offer` | 本次活动字段，值都是字符串，包括 `daily`、`promo`、`unit`、`activity_time` |
| `confirmed_script` | 本次确认的完整脚本文字 |
| `shots` | `id`、`type`、`start`、`source`。每个镜头持续到下一个镜头开始 |
| `callouts` | `shot`、`elements`，可选 `start`、`end`、`position`。默认占满所属镜头 |
| `subtitles` | `start`、`end`、`lines`。每条一至两行，按实际口播填写 |
| `checks` | 排除的素材、其他平台禁词、必需的活动字段和逐行脚本核对表 |

素材路径必须相对于 `--media-root`。

镜头类型：

- `talking_head`：真人口播，与口播原片同步。
- `broll`、`price`、`gift`：实拍插镜，用 `in` 指定素材入点。
- `cta`：结尾行动引导。如果 `source` 是口播原片，也与口播同步。

画面只支持满屏裁切，可选参数如下：

- `zoom`：不小于 1。
- `anchor`：0 到 1 之间的裁切位置，默认居中。
- `rotate`：`none`、`cw` 或 `ccw`，用于没有旋转元数据的横向存储素材。
- `source_duration`：B-roll 取用的时长，会调整到镜头长度。

不支持平移、补边或模糊填充。

花字元素：

| `type` | 字段 |
|---|---|
| `h1`、`h2`、`line` | `text`；可选 `size`、`color`（white、yellow、lime）、`spacing` |
| `chip` | `text`、`color`（lime、yellow、red、dark）；可选 `size`、`padding`、`radius` |
| `chips` | `items` 数组 |
| `count` | `value`、`text` |
| `date` | 读取 `offer.activity_time`；可选 `label` |
| `daily`、`struck`、`hero` | 读取本次 `offer` 的价格和数量 |

文字中可以用 `{字段名}` 引用 `offer`，所以改一次日期会更新所有引用处。上半部默认从 y=312 开始，第一个元素可以用 `top` 微调。下半部的下沿是 y=1196。

`checks.script_rows` 的每一行包含 `script`，以及 `subtitles` 和 `callouts` 的索引（从 0 开始）。可选的 `required` 列出必须出现的画面文字。如果字幕按实际口播填写，与脚本有差异，在 `confirmed` 中写原脚本句，并在 `note` 中说明。

风格规范见[口播花字风格规范](STYLE.md)。

## 检查与限制

自动检查会阻止三种情况：花字越出所属镜头、花字使用脚本中没有的数字、画面或口播出现其他平台禁词。

有些问题只能提示，仍需人工看片。边缘暗色检测只能发现偏暗的填充。蓝色检测只能提示疑似包装。转写检查以阿拉伯数字为主，并补充检测常见的中文百位数价格。

`examples/demo.json` 是虚构示例。真实配置、素材、字体和成片放在仓库外。

## 单元测试

单元测试只使用 Python 标准库，不需要上面的渲染依赖：

```sh
python3 -m unittest discover -s tests -v
```

在仓库根目录运行 `sh checks.sh` 时，也会运行这些测试。
