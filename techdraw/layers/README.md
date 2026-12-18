# 机械工程图图层规范 v1.0.1

本项目自维护的图层定义，不是清华或国标原文，也不是 SolidWorks 内置默认层。适用范围：二维零件图、装配图和工艺说明。先按对象语义分层，再映射到软件，不能只按颜色猜用途。

## 目录

- registry.json：唯一可维护的图层主表。层码、中文名、层类别、线宽、纸面线型、屏幕色、能否打印、使用限制、旧层及跨软件映射从这里读取。
- registry.csv：从主表导出的浏览版，可用 Excel 打开，修改以 JSON 为准。
- validate_registry.py：无第三方依赖的校验。
- CHANGELOG.md：版本与语义变更记录。

## 使用规则

1. 层号长期稳定，命名采用“组-用途”；新增或拆分按版本登记，旧层通过映射迁移，不随意把旧代码改成另一种含义。
2. 每层为两套背景各分配一个唯一显示色（深底 SVG、白底 FreeCAD），同层各对象用同色。标准出图是黑色；线宽用纸面 mm 固定，不随视图比例放大。0.40 / 0.18 mm 是本套与厂内参考的工程线组，不等于所有国标图的唯一线组。既有已确认图框的边距、线宽和签栏样式仍由其模板管理。
3. 清华 Q/Qh 519—2015 的 0、01–07、Defpoints 是兼容分类。本套按用途归类，不按构成元素拆分。同一个尺寸的尺寸线、界线、箭头、数字、公差和孔标注进入 DIMENSIONS；同一类焊接的图形、引线、基准线和文字进入 WELD-SYMBOLS。BOM 线与字、折弯线与说明也分别同层。一般文字、工艺说明、粗糙度、焊接、几何公差、基准、序号气泡各是不同类别。中心、虚线、双点画参考层对应 CENTER2、ACAD_ISO02W100、PHANTOM2；纸面节距采用参考 DWG 的线型定义乘 0.3。
4. Q/Qh 531—2015 的“170 图框仅可见，171 工程图制作”用于组织映射，而不是把本套字段伪装为 NX 层号。FreeCAD 以图框模板加独立的 TechDraw 图层符号实现；对比页与普通页分开，不宣称 FreeCAD 有 AutoCAD 的原生层表。SVG 为命名图层，PDF 的可打印层用 OCG 实现可开关。
5. 焊接、热处理、涂层、粗糙度、公差等只能引用已确认的图纸或工程定义。本批没有的内容留在层库，不造符号。“不可见轮廓”与可见边不重描；“双点画”只画参考关系或不同工作位置。批注、构造及定位层默认关闭，不进入正式 PDF。
6. SolidWorks 映射列为对象类别建议，不是已经安装的 .slddrt 或 .slddrw 设置；部署时应在文档属性中把同类对象类型指到同一层，并验证具体版本的导出。AutoCAD 输出以随层属性为主；同一语义层中如焊缝符号/引线必须采用不同线宽的，在对象上设置例外而不拆层。不得用屏幕色反推标准。
7. 维护建议：优先把同类对象映射到已有层，只有新用途才扩充 registry.json；校验后同步生成 CSV 与样图；涉及线宽、命名或打印规则的变更记录在 CHANGELOG.md 中，重新出图时记录所用版本。

## 可核对的参考

- 清华内部标准（项目提供）：Q/Qh 519—2015 §5.1–5.2；Q/Qh 531—2015 §6.8。
- [SOLIDWORKS 2025：Layers](https://help.solidworks.com/2025/english/SolidWorks/sldworks/HIDD_Layers.htm)；[逐类型图层默认配置](https://help.solidworks.com/2025/English/SolidWorks/Sldworks/t_Layers_PerStandard.htm)。
- [AutoCAD Mechanical：对象和图层映射](https://help.autodesk.com/cloudhelp/2025/CHS/AutoCAD-Mechanical/files/GUID-362EECB3-9256-4204-A9C6-B134D8B0E002.htm)；[按对象拆开焊缝、粗糙度及序号](https://help.autodesk.com/cloudhelp/2022/ENU/AutoCAD-Mechanical/files/GUID-1C00F68A-C466-41D7-8F13-030577101638.htm)。
- [FreeCAD：TechDraw 线宽组](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/TechDraw_LineGroup.md)；[SVG 符号](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/TechDraw_Symbol.md)。
- 国标入口：[CAD 制图 GB/T 14665](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=70754D508B84180E47F16754F19E13CE)、[图线 GB/T 4457.4](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=5B789BF5B537CF6F89B5D743DA71D883)、[尺寸 GB/T 4458.4](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=08588A5F3FE19F16B9EE8D5D87E064D5)、[图框 GB/T 14689](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=6C3BD0FCD8FFFE7CEC6404FB0180EA96)、[几何公差 GB/T 1182](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C87A687A21B36E2F2D3A09BDF03DCA01)、[表面结构 GB/T 131](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=E83E2264601B94071763C2D0537B927A)、[焊接 GB/T 324](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=708B4123AC470E5A50E60EE89D898A92)。
