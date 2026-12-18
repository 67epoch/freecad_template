# 工程图自动门禁

```sh
python -m unittest discover -s techdraw/qa -v
python techdraw/qa/drawing_gate.py /path/to/projection-manifest.json --artifacts /path/to/release
python techdraw/qa/release_gate.py /path/to/release --out /path/to/release/QA结果.json
```

- `drawing_gate.py` 是通用语义校验。输入 `techdraw-audit/v1`：顶层 `sheets`；图页按 ID 列 `views`；每视图给出纸面毫米投影轮廓线段、真实孔中心、中心线段、标注 ID/锚点/线段/文本、物理圆角倒角的稳定 ID/类型/值/分组 ID，以及实际需要的对称轴或明确的排除原因。对称轴必须对得上轮廓和孔位，重复计数按物理 ID 去重。提供 `--artifacts` 后还验证与交付 SVG、PDF、FCStd 的 SHA-256 绑定。坐标与规则阈值是本流程参数，不是擅自宣称的国标公差。
- `release_gate.py` 是项目出图适配器：读 `checks_v1.json`、`dimension_audit.json`、`源码/requirements_by_drawing.json` 及最终 `SVG/`、`PDF/`、`FCStd/`。独立解析已输出的 SVG，检查实际的中心线和 R/C 倍数、同类尺寸线所有者、实际锚点位置及原文技术要求；在结果中绑定交付文件哈希。图层定义仍使用仓库的 registry。
- 建议阶段：CAD 模型 → 正投影与特征台账 → 排版 → 源 SVG → 双门禁（通用几何、出图实物适配器）→ PDF/FCStd 核验 → 压缩。不同 CAD 工作流须写现场适配器，不能只为过门禁手填 PASS。
- 任一类“不适用”写明依据；自动化未观察到的特征不等于不存在。孔排判定需要真正的孔中心（不把装饰圆或圆角曲线当孔）；重复计数需要物理特征映射（不把断开的投影弧都当成独立特征）。标注合理性、功能尺寸、材料、工艺适用性仍要签审。

发布走挂钩，不直接手工把工作目录压成“正式包”：

```sh
PYTHONPATH=/path/to/freecad/lib python techdraw/qa/package_release.py release release_checked.zip --freecad-python /path/to/python
```

该入口先运行 SVG 实物门禁，再用 FreeCAD 重新打开 FCStd，核对实体有效性、圆角倒角物理面的拓扑类型和形心（可读到半径的圆角也核半径），最后才创建 ZIP。原生检查不是对任意倒角宽度的自动反推，不取代图纸与 CAD 的尺寸复核。退出非零时不生成交付包。通用单元测试不依赖 FreeCAD，实物复核需要 FreeCAD。

## 直长圆槽独立几何契约

视图给 `slots`（无槽需明确记录），每槽有 `id`、`end_centers`、`radius_mm`、`model_scale`、`dimension_group` 和源图的 `radius_label`、`length_label`、`width_label`。圆心、半径和中心线坐标为同一视图的纸面毫米，标注值以实体毫米核对。根据投影真实圆弧端和直边抽样，不靠标题推断其形状。

中心线角色为 `slot-major`、`slot-cap-a`、`slot-cap-b`。长轴沿两个圆心，两条短中心线垂直于长轴并分别穿过两个端圆心，不以中点十字代替。斜槽沿自身方向。槽中点用于排槽及必要的整体/定位尺寸，和两个端圆心用法不同。弧形槽、圆角矩形和开边槽另议。

出图实物台账另给 `view`、`major_segment`、`cap_a_segment`、`cap_b_segment`（无槽注明 `not_applicable.slots`）。SVG 尺寸文字以 `data-slot-group` 同组、`data-slot-dimension` 分成 `radius`、`length`、`width`，三项独立。总长 = 端圆心距 + 直径，宽 = 直径；按实际源图决定标 `R`、`4×R` 或在原图确有数字时用相应数值。两个同规格的槽可共用一组；位置/槽距不能当槽长。前一版只有中点横轴的槽台账需重新生成才能过新版门禁。

GitHub 上的回归工作流检出草稿 PR 的头提交，验证头分支的可复现性，不声称验证过合并提交。

## 放线不能压字：SVG 净空门禁

```sh
python techdraw/qa/visual_clearance.py current.svg --out ink_clearance.json
```

需要 Inkscape、Fontconfig，以及 SVG 指定的实际字体，不允许套缺字回退字体。读取 Inkscape 字墨四边界、反算到纸面毫米，将旋转恢复后检查字体轮廓的包络与其他字、可见/隐藏轮廓、中心线、尺寸界线和箭头的最小净空。默认项目净空 0.32 mm，不是国标制造公差；连续画法的中心线按其中心路径作保守判定。试排可按 `--view` 限定目标标注，但打包必须检查整页的尺寸文字，保留发生碰撞的标签、纸面坐标和 SVG 哈希。复杂 SVG 的嵌套或任意变换先归一化，不支持的输入明确报错，不默认为通过。

多槽若共享同一组尺寸，实际 SVG 应有独立文本 `data-slot-dimension="quantity"` 及同一个 `data-slot-group`。数量从槽的投影物理 ID 去重，不从弧端或文本的乘号倒推。两个相同槽写“2处”，同时四个等半径端弧可以标“4×R”；二者各司其职。

按 GB 国标重新出图请选用独立的 [GB 尺寸重标口径](GB尺寸重标口径.md) 与 `gb_slot_profile.py`，历史项目两端中心十字/数量习惯不作为这一模式的强制条件。

新增 [出图避让与退避规则](出图避让与退避规则.md)：类型和数据来源先校验，再用确定的退避阶梯布局；变更后实际输出重新核验。

正式打包现在按 [每次出图必检](每次出图必检.md) 冻结输出、逐页复查并绑定同一批文件；旧报告不能复用，绕开入口的输出是未经审核的草稿。

图线及区域见 [分区负载与图线复查](分区负载与图线复查.md)。实际 SVG 的线型/粗细检查纳入出图门禁；区域负载作为布局适配器参数接入，默认不把右上当硬约束。
