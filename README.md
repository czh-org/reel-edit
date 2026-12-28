# Reel Edit

简体中文 · [English](README.en.md)

面向 DaVinci Resolve 竖屏短视频的本地剪辑检查工具。0.1.0 提供只读清单校验和口播转换草稿。剪辑师或代理通过 Resolve MCP 实施剪辑，工具本身不操作时间线。

## 快速开始

使用 Python 3.9+，无需安装第三方 Python 包。在仓库根目录运行：

```sh
python3 -m unittest discover -s tests
python3 reel.py /path/to/plan.json
```

用 [fixture()](tests/test_gate.py) 查看最小样例。时间区间左闭右开，时间线固定 30 fps，源入出点用原片帧率。校验失败返回非零，停止写入。通过只代表字段和约束合格，仍需核验实际媒体和成片。

## 工作流

1. 读取目标项目、现有时间线和 SKU 参考，建立私有清单。
2. 分开维护字幕、口播和只上屏信息。核对单位、数值和限定词。
3. 检查动作和构图，执行预检。仅创建新版本，复用源文件。
4. 回读轨道，抽帧、试听并复核导出。保留清单和 DRT。

[执行与复盘](docs/workflow.md) · [路线图](ROADMAP.md) · [变更记录](CHANGELOG.md) · [术语](GLOSSARY.md)

生产文件保存在仓库外。提交前运行 `sh checks.sh`，需要 Gitleaks 8.24+。公开仓库仅放通用代码、脱敏文档和合成测试数据。
