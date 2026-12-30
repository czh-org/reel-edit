# Reel Edit

简体中文 · [English](README.en.md)

Reel Edit 是面向 DaVinci Resolve 的 AI 剪辑工作流。剪辑师把脚本、素材位置和交付要求交给 Agent。Agent 按内容类型选片、编排声音和字幕，通过 Resolve MCP 制作可编辑时间线，回查成片并按需导出。

> 用这段脚本和指定目录的素材剪一条 9∶16 产品促销片。保留原版，活动时间只上屏。做完给我一条可编辑时间线和审阅版。

## 从任务开始

[安装共享技能并连接 Resolve](docs/skills.md) 后，可以直接描述任务，也可以指定入口。整片制作会按需调用其他步骤。

| 任务 | 入口 | 结果 |
| --- | --- | --- |
| 发脚本、新剪或改版 | [reel-edit](skills/reel-edit/SKILL.md) | 新修订时间线和复核记录 |
| 挑镜头、排除废片 | [reel-select](skills/reel-select/SKILL.md) | 可追溯的源帧区间和拒用理由 |
| 只看成片、比较版本 | [reel-review](skills/reel-review/SKILL.md) | 轨道实测、问题位置与未验项 |
| 导出指定版本 | [reel-deliver](skills/reel-deliver/SKILL.md) | 按要求生成审阅文件、工程归档和校验记录 |

当前聚焦[产品实拍配音促销](docs/index.md)，另有真人演示和访谈示例。新组接脚本已做离线验证，真实工程写入与批量制作仍需验证。每个客户端需单独具备 Resolve MCP 能力。画面、声音和成片由人最终验收。

## 独立的口播花字流程

[pipelines/koubo-overlay](pipelines/koubo-overlay/README.md) 是一个独立的本地渲染流程。它用 HTML/CSS、无头 Chromium（浏览器内核）和 FFmpeg，把真实口播和产品实拍素材生成为带字幕和花字的竖屏视频。这个流程不使用 DaVinci Resolve，也不使用上面的命令和技能。它需要 Python 3.10 或更高版本。

## 权利与授权

**保留所有权利。** 本仓库公开供查阅，未额外授予使用或商业化许可。详见[权利声明](NOTICE.md)。

维护者 [Eric (@whereseric)](https://github.com/whereseric) · [授权与商业合作咨询](https://github.com/czh-org/reel-edit/issues/new?title=Licensing%20inquiry)（公开渠道，请勿提交敏感信息）

## 本地检查与历史查询

以下操作供有权使用本工具的人员参考。

使用 Python 3.9 或更高版本，无需安装第三方 Python 包。在仓库根目录运行以下命令，查看可选风格及其检查项。

```sh
python3 reel.py list
python3 reel.py route in-feed/product-vo@1
```

### 检查私有项目

将 `PROJECT` 设为仓库外的项目目录。以下示例检查一份产品促销清单，并核对已有索引中 ep1 的文件。首次制作可以跳过历史查询。

产品清单还需提供独立的审片记录和原片目录。将 `MEDIA_ROOT` 设为原片所在的可信目录，按[审片记录格式](docs/reviews.md)准备 `reviews.json`。检查会读取所选原片并计算指纹，云盘文件可能触发下载。

```sh
python3 reel.py check in-feed/product-vo@1 "$PROJECT/plan.json" \
  --reviews "$PROJECT/reviews.json" --media-root "$MEDIA_ROOT"
python3 reel.py history "$PROJECT/reel-index.json" --variant ep1 --verify
```

命令失败会返回非零退出码。修正问题后再写入工程。清单字段、旧版迁移和归档方法见[制作流程](docs/workflow.md)。

## 协作与支持

每台设备使用独立的 Git 工作副本。通过[项目索引与交接记录](docs/adr/0002-project-context.md)恢复进度。项目内的[剪辑偏好](docs/editing-preferences.md)可按需求人、风格和创意分别管理。

- **剪辑师与审片人**　从私有项目根目录的 `00-剪辑索引.md` 查看当前版本、审片状态和交接记录。
- **AI 助手**　从 [AGENTS.md](AGENTS.md) 选择任务，按[项目交接说明](docs/agents/handoff.md)恢复上下文。
- **开发者**　每次改动使用独立分支，通过 PR 交由维护者合并。参阅[贡献指南](CONTRIBUTING.md)。提交问题时请使用[GitHub Issues](https://github.com/czh-org/reel-edit/issues)，并提供脱敏示例。

[术语表](GLOSSARY.md) · [路线图](ROADMAP.md) · [变更记录](CHANGELOG.md)
