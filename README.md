# Reel Edit

简体中文 · [English](README.en.md)

DaVinci Resolve 剪辑前的只读检查工具。先选风格，再查历史和检查清单。实际剪辑、字幕和工程导出由剪辑师或代理在 Resolve 中完成。

从[剪辑类型索引](docs/index.md)开始。产品实拍配音促销有单片案例。真人同期声演示和访谈是用来验证规则隔离的示例。

## 快速开始

Python 3.9+，仅用标准库。在仓库根目录运行以下示例。

```sh
python3 -m unittest discover -s tests
python3 reel.py list
python3 reel.py route in-feed/product-vo@1
```

将 PROJECT 设为私有项目目录。以下示例适用于已有索引的产品配音促销项目。新项目可跳过历史查询。

```sh
python3 reel.py history "$PROJECT/reel-index.json" --variant ep1 --verify
python3 reel.py check in-feed/product-vo@1 "$PROJECT/plan.json"
```

失败时停止写入。通过后仍须回放选段、核对实际工程和验收成片。旧版清单需按[执行流程](docs/workflow.md)复制迁移到 schema 2。生产数据留在仓库外。提交前执行 `sh checks.sh`，需要 Gitleaks 8.24+。

[样例与测试](tests/test_gate.py) · [路线图](ROADMAP.md) · [变更记录](CHANGELOG.md) · [术语](GLOSSARY.md)
