# Reel Edit

简体中文 · [English](README.en.md)

Reel Edit 是面向 DaVinci Resolve 剪辑团队的本地命令行工具。它帮助剪辑师在制作前检查镜头清单，在交接时追溯每个版本使用的时间线、成片和素材。

例如，同一条产品短片可能有多个开场，每个开场又经过几轮修改。Reel Edit 使用创意编号和修订号区分这些版本，检查工程文件与成片是否配套，并可通过 SHA-256 核实文件是否发生变化。

## 功能与适用范围

- **选择剪辑规则**。按[内容类型与风格](docs/index.md)选择检查项。当前提供产品实拍配音促销流程，以及真人演示、访谈两套示例。
- **检查制作清单**。校验时间线命名、镜头区间、字幕、音轨长度和适用的商品信息。
- **回溯历史版本**。按创意、修订号或风格查找项目记录，检查父版本和文件引用。

工具只读取本地文件。实际剪辑和导出在 Resolve 中完成。镜头质量、口播准确性和最终验收仍需人工复核。

## 权利与授权

**保留所有权利。** 本仓库公开供查阅，未额外授予使用或商业化许可。详见[权利声明](NOTICE.md)。

维护者 [Eric (@whereseric)](https://github.com/whereseric) · [授权与商业合作咨询](https://github.com/czh-org/reel-edit/issues/new?title=Licensing%20inquiry)（公开渠道，请勿提交敏感信息）

## 快速开始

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

- **剪辑师与审片人**　从私有项目根目录的 `00-剪辑索引.md` 查看当前版本、审片状态和交接记录。
- **AI 助手**　从 [AGENTS.md](AGENTS.md) 选择任务，按[项目交接说明](docs/agents/handoff.md)恢复上下文。
- **开发者**　参阅[贡献指南](CONTRIBUTING.md)。提交问题时请使用[GitHub Issues](https://github.com/czh-org/reel-edit/issues)，并提供脱敏示例。

[术语表](GLOSSARY.md) · [路线图](ROADMAP.md) · [变更记录](CHANGELOG.md)
