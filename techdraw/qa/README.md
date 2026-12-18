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

通用台账每个视图提供 `slots: [{id, end_centers: [[x1,y1],[x2,y2]], radius_mm}]`，或空数组并给 `slots_exclusion_reason`；该半径必须是同一视图的纸面毫米。槽轮廓由模型投影导出，检查器在圆弧端和相切直边上抽样，不能只根据名称登记。中心线记录中使用 `roles: ["slot-major"]` 或 `["slot-minor"]`，可与其他用途共线。安装角度任意，两轴按槽局部方向计算，不按页面横竖强制对齐。

已出图适配器在每页的 `slots` 中记录上述字段以及 `view`、实际 `major_segment` 和 `minor_segment`；空数组要有 `not_applicable.slots`。最终 SVG 必须有可见槽边、`GEOM-CENTER` 下对应的细点画线和角色，保证孔排使用槽中点而不是其两个弧心。这里是项目规则，不能外推到弧形槽或开边槽。参考 [SOLIDWORKS 的直槽与圆弧槽中心标记选项](https://help.solidworks.com/2021/english/SolidWorks/sldworks/c_detailing_for_sketch_slots.htm)；软件还支持端部定心等其他类型，本项目不混用。

GitHub 上的回归工作流明确检出草稿 PR 的头提交，验证头分支的可复现性，不声称验证过合并提交。
