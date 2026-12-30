# 单条剪辑流程

先按[类型索引](index.md)选定 PROFILE。在仓库根目录运行命令，PROJECT 指向仓库外的项目根目录。所有区间含入点、不含出点。

## 1. 查历史和现场

```sh
python3 reel.py history "$PROJECT/reel-index.json" --profile "$PROFILE"
python3 reel.py history "$PROJECT/reel-index.json" --variant ep1 --revision v01 --verify
```

普通查询检查全表父版本、文件位置、存在性和命名。加 `--verify` 对命中记录的文件核对 SHA-256。省略筛选即查全表。零命中时核实是首次使用还是选错项目。历史记录只提供线索。通过 Resolve MCP 回读当前库、项目、时间线、媒体在线状态，同时检查目标目录、权限和剩余空间。

## 2. 准备清单

选定风格后核对[需求偏好](editing-preferences.md)。将命中项单列在交接记录，回看完整镜头及相邻字幕。

[产品配音样例与同期声测试](../tests/test_gate.py)展示字段。用实际数据编制私有 JSON，禁止复制测试里的通过标记。逐段看首中尾并连续回放，排除虚焦、空拍、关键动作被挡、裁切不清。产品片须看包装和背景，核对对应 SKU 参考。原声片需复听剪前剪后原意和同步。第二人复核证据后才考虑无人值守。

- 通用字段为 schema（2）、profile、project、active_project、target、existing、frames、fps、shots、captions、audio、mix_review。target 用创意编号起头，例如 EP1_demo_v02。existing 来自现场。
- shots 连续覆盖时间线。start、end 用时间线帧，in_frame、out_frame 用源帧。清单只支持正常速度。字幕用 start、end、display。路由输出决定帧率、节奏和额外字段。产品片加 sku、reference，每镜加 sku。
- voiceover 需 vo_frames、voice_review、music_frames，字幕连续且每条加 speech。活动另列 overlay、expected_overlay、overlay_spoken。用 spoken() 起草读法，听音逐项核对数字、分母、缩写、单位和限定词。日期等只上屏信息单列。遇到不支持的读法暂停核对，禁止增补功效。
- sync 需 sync_frames、sync_review、meaning_review，字幕允许留空隙。使用音乐时填 music_frames。各音轨长度以含停顿的整轨计。

旧版单参数调用已停用。保留 schema 1 原件，另建副本，核实风格后填 schema 2、profile 和 audio，重新核实所有证据、现场库存和新目标。历史表的 schema 单独管理。

## 3. 检查、剪辑、复核

产品片先按[审片记录格式](reviews.md)核对当前项目和 SKU 的完整记录。把 MEDIA_ROOT 设为可信原片根目录。下例中的 reviews.json 代表经核实的最新完整记录，实际使用时传入对应版本文件。访谈等非产品片仅使用第一行命令，去掉行末的续行符。

```sh
python3 reel.py check "$PROFILE" "$PROJECT/plan.json" \
  --reviews "$PROJECT/reviews.json" --media-root "$MEDIA_ROOT"
```

非零退出、证据冲突或工具不可用时暂停写入。PASS 仅覆盖输出 scope 所列检查。立即重读项目并查重，按 [Resolve 执行步骤](../skills/reel-edit/references/resolve.md)在已授权项目内新建时间线。分轨管理画面、字幕、强调、原声或配音和音乐。复用原片、未变的音轨和模型。禁止覆盖旧版或自动发布。

回读轨道与计划逐帧区间比对。核对字幕和标注的末帧，试听尾句与音乐收尾，测量响度和峰值，完整解码并看片。记录工具和模型版本、复核意见、清单、DRT 和输出。失败只隔离该版，另开修订恢复。清理前核实依赖并取得授权，只清理可重建的自有缓存。DRT 依赖源媒体。

竖屏构图、有效语速、字幕层级、描边/阴影和成片自检见[实拍剪辑常见踩坑与自检](pitfalls.md)。只改文字样式或字幕的修订可复制上一版时间线（`DuplicateTimeline`），不要重建镜头和音轨。

## 4. 归档和纠错

在项目根的 reel-index.json 中按父版本在前的顺序追加记录。顶层为 schema（1）、project、records。每行包含以下信息。

| 字段 | 约定 |
| --- | --- |
| variant、revision、parent | 小写英文或数字开头，可含短横线。首版 v01 的 parent 为 null，后续指向同创意同风格的较早修订 |
| profile、timeline、summary | 精确风格标识、唯一时间线名、变动原因。建议另记日期、SKU、帧数和帧率 |
| status | 默认 review。获得明确人工结论才标 approved 或 rejected。已替代可用 superseded，保留原结论记录 |
| files | 至少有 video 和 timeline。每项含项目内相对 path 和 64 位小写 sha256。可追加 tracks、script、voice、music、reference、plan |

视频文件名与时间线名一致，扩展名 mp4 或 mov。视频和 drt 的首段为创意编号，结尾为 _vNN。用 `shasum -a 256` 记录指纹。追加后执行全表 --verify，再更新 00-剪辑索引.md 的回看链接。文件校验无法判定内容是否被正确标注。

私有复盘按 SKU 或风格记录日期、参考指纹、源区间、观察、复核人、适用范围及替代关系。区分 proposed、approved、retired。只有人明确确认才提升为规则。新指令与旧记录冲突时遵循最新确认的要求。

| 易错点 | 防止复发 |
| --- | --- |
| 剪刀挡住包装 | 完整回放，记录拒绝区间。拒用区间优先于通过区间，未记录的缺陷仍需看片发现 |
| 读错原料缩写 或漏报每组数量 | 分开写显示和发音，复听并保留读法回归测试 |
| 默认静帧长度或音乐静音尾巴 | 查末帧和最后可听节拍 |
| 同版本号用错另一创意工程 | 同时校验创意前缀、修订号和文件指纹 |
| 画面切点按平均时长猜或照搬别版 | 每条配音单独取逐词/分句起音，抽切点前后帧回看 |
| 同一连续镜头内字幕上下跳槽 | 镜头中途固定槽位，只在硬切并改变构图时换槽；累积明细保持到总值出现 |
| 分步文字隐藏后仍有红边、黑影重影 | 对整个父级合成层做显隐或拆成相邻字幕块，不只关 `Text+ Opacity1`；隐藏帧和出现帧都渲染复核 |
| 脚本有赠品倍数或权益点，画面却漏标 | 逐条对照脚本列画面落点；压缩文案不漏条件或权益，倍数/门槛放在对应报价旁 |

能机械验证的重复错误先做脱敏失败用例，修复后重跑。审美取舍保留正反例和理由。
