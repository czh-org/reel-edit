# 产品镜头审片记录

产品片执行 [check](workflow.md) 时需提供一份独立于剪辑清单的私有 JSON。记录按项目和 SKU 汇总，可跨创意复用。每次修订保留旧版，并将仍有效的拒用区间带入新版本。用项目索引记录当前版本和指纹。核对记录来源后再运行检查。

## 取得证据

1. 从 Resolve 回读原片、帧率和源入出点。把清单的 source 写成相对 MEDIA_ROOT 的路径。保留原目录结构。旧清单只在副本上迁移，遇到同名文件先核实具体来源。
2. 按原速连续回放。检查包装、背景、对焦、动作完整性、文字可读性和遮挡。只登记实际复核的区间。估算入出点不能作为放行依据。
3. 以原片第一帧为 0，记录含入点、不含出点的原片帧区间。source_frames 和 source_fps 与清单采用相同精度。用 `shasum -a 256` 读取原片指纹。审片人、结论和理由须可追溯。
4. 在清单之外保存审片文件。把本次使用的版本以 reviews 角色写入私有历史索引。缺少证据时补审，禁止用清单里的通过标记生成审片结论。

## 格式示例

以下指纹仅示意格式。样例原片共 150 帧，前 60 帧可选，接下来的 30 帧拒用，其余区间尚未复核。

```json
{
  "schema": 1,
  "project": "demo",
  "sku": "A",
  "ranges": [
    {
      "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "source_frames": 150, "source_fps": 30,
      "in_frame": 0, "out_frame": 60,
      "decision": "approved", "reviewer": "editor-1", "reason": "正面标签清晰，展示动作完整"
    },
    {
      "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "source_frames": 150, "source_fps": 30,
      "in_frame": 60, "out_frame": 90,
      "decision": "rejected", "reviewer": "editor-1", "reason": "手部遮挡标签"
    }
  ]
}
```

## 判定规则

- 每个镜头必须由同一原片的一条 approved 记录完整覆盖。任意一帧落入 rejected 区间即拦截。仅端点相接不算重叠。
- 按文件内容匹配。同一原片改名后可继续匹配，同名换片需重新复核。每次检查只对同一路径计算一次指纹。
- 文件缺失、路径越界、项目或 SKU 不符、记录格式错误、同一原片的帧参数冲突均会拦截。
- 工具比较文件指纹和声明的帧参数。它无法确认审片人身份、记录是否完整、实际帧率或画面质量。审片记录也不能替代最终成片验收。
