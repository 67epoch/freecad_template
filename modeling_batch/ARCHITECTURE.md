# FreeCAD 零件族建模决策（ADR-001）

## 选择

借鉴 SOLIDWORKS VBA 工作流的工程契约、共用模块、原生保存重开验收；不移植 COM 机制。选择「经过核对的零件数据 + Python 包 + 薄 FCMacro」，而不是让宏写草图、围绕 GUI/MCP 自动点选，或另写几何内核。底层由 FreeCAD 与 SheetMetal 执行，MCP 以后只负责派工与查询，不决定几何。简单规格用数据驱动，特殊几何留在版本化底层实现，禁止任意 Python 或回调从数据层注入。

## 分层与入口

1. 图纸/工艺证据：图号、版次、材料、单位、视图/尺寸依据。先规范为毫米和明确的特征方向；缺失记为未知，不填默认半径、厚度或工艺。
2. 领域层：用不可变 dataclass、Literal、枚举、结构化匹配、一致的 Recipe/Result 表达数据。先分类，再按显式能力注册表生成；无能力返回 Hold，不绕过规则。
3. 几何层：统一外轮廓、内轮廓、圆孔、长圆槽、孔阵列、裁剪。保留名义尺寸、特征顺序和可追溯命名；零件宏只给输入和输出。
4. CAD 适配层：FreeCAD/SheetMetal 的 API 和版本集中隔离。仅在 CAD 进程中导入依赖；纯逻辑可独立测试。实验型 Planar Sketch→Pad/Pocket→Unfold 不冒充原生折弯特征按参数驱动。
5. 验证、批处理：先复开并重算，比较实体/边界、关键孔槽坐标和尺寸，折弯件另核展开轮廓、折弯线和来源。验证完成才交付，单件待核不堵塞整批。

## 零件族与操作顺序

| 零件族 | 路线 | 当前状态 |
|---|---|---|
| 仅外轮廓平板 | 原生平面下料草图 → SheetMetal Base | 已接入 |
| 平板带内裁剪 | 受控平面轮廓 + 圆孔/内闭环 → SheetMetal Base | 已接入；长圆槽、等距孔列和圆角矩形共用函数通过测试 |
| L/U/Z/回折 | 基板 → 按边翻边，或按折弯线 Fold → 真实展开 | 可分类；双平行等高90°回折已注册；其他 L/Z/多道折弯按已验证底层能力分别接入 |
| 展开前开孔、折后加工 | 分别在平面基型和成型面执行，不自动互换顺序 | 可区分；折后路径待接 |
| 滚弯、成形 | 独立能力；不可展开的成形件不强行展开 | 隔离 |
| 非金属加工板 | 原生 PartDesign 草图 + Pad，不套金属折弯工艺 | 已验证基础下料 |
| 焊合、型材、外购件 | BOM 定位、截面派生或供应商/标准模型 | 不走钣金 |

折弯优先使用工作台 Add Wall / Fold；回边允许明确指定正交支承面，折线必须跨越且唯一命中一片连续支承面。选择以基准、边两端位置和法向唯一匹配，不把 Face7/Edge12 当接口。折弯角方向、内 R、折边长度基准（内侧/外侧/切点）、避让、加工先后和展开依据须显式给出。展开依据优先原图或经确认工艺表，同一件各道弯可不同；无依据则模型待核，不给生产展开。允许临时用经核的剖面实体照原图复现，但必须区分可展开试件和可编辑折弯生产件。

## 新零件如何接入

- 已有零件族/操作：只加输入，不加单件算法；同拓扑多规格共享能力，但图号、版本和来源分开。
- 能力不够：先加底层通用操作和测试样件，覆盖一个正常、一个边界/失败和两个规格；通过原生复开才注册。不得在 FCMacro 临时写布尔或修几何。
- 同一输入、软件版本和规则版本应产生同一几何及特征树。不要求 FCStd 归档字节完全一致。生产应锁版本并记录标准化输入校验值、包/FreeCAD/工作台版本、关键尺寸与轮廓比较结果。已加入同版本复开的几何签名，同体积、同外包的移孔也会触发变化；这不是几何同一性证明。版本兼容矩阵和完整生产发布门禁仍待验证。
- 派工前必须直接枚举目标交付目录并按图号核对完整三件套，不能只信全局搜索。旧三件齐全不重建；部分交付、重复、待核先人工核对。
- 单件交付为 FCStd + 薄 FCMacro + 轴测。宏依赖发布时锁定的共享包，包统一部署一次，不在每个宏里复制；离线可重建的发布资源还需跟随版本发布。

## 外部依据

- [FreeCAD SheetMetal 工作台官方文档](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/SheetMetal_Workbench.md)
- [SheetMetal 工作台维护者的工程与 K 因子说明](https://github.com/shaise/FreeCAD_SheetMetal)


## 图纸数据接入：嵌套块坐标

`cad_batch.planar_insert.PlanarInsert` 统一处理已明确选择的二维块：插入点、块基点、正向等比 XY 缩放、旋转及父子组合。圆和圆弧的半径跟随同一变换，角度用弧度，保留圆弧扫角。非等比、镜像、阵列、倾斜或非零标高交给专门适配器，本入口拒绝推断。块坐标还原不等于图纸单位识别：实际视图仍须用原标注作独立尺寸对照，不能把标题栏比例再乘一次。参见 [Autodesk INSERT](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-28FA4CFB-9D5E-4880-9F11-36C97578252F.htm) 与 [OCS](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-D99F1509-E4E4-47A3-8691-92EA07DC88F5.htm)。

### 已接入：双平行等高 90° 回折

单件宏显式声明 `Facts.fold_family="parallel_returns"`，提供加工阶段、厚度、折线、成形包络、展开轮廓及独立抽取的原图轮廓。两次原生折弯后先核对包络、折线和正反轮廓差，再重新打开 FCStd 重算；任何一项失败均不发布。位置核验不会被相同总面积或周长绕过。此入口不用于折后加工、异高折边或未知工艺。

### 型材几何：斜切与圆弧段验证

`planar_stock_path` 提供同一闭合截面沿直线、指定斜切平面和圆弧的精确实体构造，保留封闭空腔。仅作为几何底层；总成的各段姿态、拼缝净间距、缺口状态、焊接工艺与放行仍由上层证据确定，未注册为标准件或焊合发布入口。直线截面第一轴指向路线左侧，圆弧截面第一轴指向外径；调用方对顺逆时针拼接件必须显式对齐局部截面。已覆盖方口、斜口、双转向、坏输入及原图七段试件的包络和相邻接触核验。

## 批次分流与旋转类零件

- `work_queue.route_candidates` 从已枚举的实际目录分出可构建、已交付、需复核；候选重复或目录不全不能进入建模。已齐的三件套不再重建；孔径等实质冲突与重量待核等告警分开，并由上游提供清楚的证据。
- `hole_evidence.check_hole_callout` 核对明确范围内的实际孔数与孔径，不依靠总数量掩盖个别尺寸变化。放射内齿与外槽分别生成精确圆弧及直段。
- `revolved_profile.make_revolved_profile` 接收经过核对的轴向截面，用原生草图与 360° 回转生成可编辑实体。厚度、倒角、配合及安装用途仍由原图证据验证，不自动补成螺纹或承载模型。
- `native_reopen.verify_native_reopen` 接收每种配方声明的特征列表并重算关联校验对象。缺特征、复开改变或关联校验对象失效均不能进入归档流程。它不自动保存修改或重写已经打开的原件。

### 可编辑原生斜切型材

`native_miter.make_parallel_miter` 将已核对的闭合断面（含内腔）转换为原生草图、拉伸和两个 Pocket。入口只接受可用明确横向偏移描述的双平行斜切；不推广到异角、扭转或缺口。使用正确断面、端部投影独立比对和复开重算；实际总成摆位仍须核对装配图。宏仅携带图纸数据和调用，通用构型在库里维护。

### 尺寸归属试点：加工前绑定至确切特征

`dimension_evidence.verify_dimensions` 在打开 FreeCAD 前核对已声明的关键线性尺寸。输入分别来自目标视图中独立识别的特征端点与尺寸线的两个引出点，统一到同一坐标系、毫米制。逐项检查图号、版次、视图、特征、尺寸实体编号、方向、测量值与配方值。标注文字放在哪儿不参与归属；无法唯一归属、手工覆写值或几何与数值冲突的记录进入复核，不拦同批其他件。根据图纸精度显式配置名义尺寸与矢量的允许差，禁止把这个差值用来放宽引出点归属。图元不明确时不凭 PDF 文本邻近猜测。该入口尚未覆盖半径、孔径、公差或通配每个零件族。

坐标来源见 Autodesk [对齐尺寸 DXF 组码](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-7A123D5D-AC98-4A9A-A8CF-1A7EF5030418.htm) 及 [通用尺寸 DXF 组码](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-EDD54EAC-A339-4EBA-AEA6-EC8066505E2B.htm)。来源组码不能替代对图纸特征及版本的独立判断。

### 焊合几何复用与接触核验

`weldment.verify_fit` 检查已按母图定位的原生实体：先用包围盒筛选可能干涉件，之后以实体布尔求重叠体积；仅对明确声明的平面接触对核算面积。保存并复开，可对各子实体的几何签名、接触面积和干涉结果分别核对。母图定位、完整 BOM（包括数量与版次）、焊道和结构强度由上游单独确认，不从零间隙或者匹配面积反推这些结论。

### 一组孔跨视图只计一次

`hole_evidence.verify_scoped_holes` 按同一图号和版次绑定孔组。先用位置把孔对应为物理编号，再分别核主视图、展开、局部详图的在图孔径；局部图不与主视图累加孔数，也不能用一处符合标注掩盖其他孔径冲突。批次可以提前隔离冲突，不启动 CAD；视图和引线作用域仍须从原图确认。

### 非金属平板的沉头加工

`machined_plate.apply_countersinks` 在已有且同心的通孔上建立原生锥形 Pocket，独立校验锥面及锥口。孔径、头部直径和夹角由图纸显式输入；不是螺栓型号或制造公差推断。

### 两侧直边翻边：不等高 U、Z

`straight_flange_pair.make_flange_pair` 用两道独立原生 Add Wall 生成同向或反向的 90° 直折，两边可用不同半径和直段长度。输入使用切点至切点的腹板净宽、切点至端部的直段和实际轴向长度，避免把外包尺寸误当直段。用于全宽直边、没有内角相交和孔的构型；成形剖面与原图独立比较。没有原图展开或已批准折弯表时，保存成形几何和折弯特征，不生成生产下料图。

连续折边可用 `native_wall.find_straight_terminal` 在统一模型基准内解析指定方向、跨距、厚度的唯一端面，再继续调用 `add_wall`。端面不存在或存在多个候选时报错，不用临时面编号猜测。任何加工定位仍须同时固定特征间距和相对外廓的绝对基准；同间距的整组位移不能因装配无穿透而放行。

### 图纸明确许可的左右件

`handed_blank.reflect_blank_x` 从同一受控平面配方生成另一手件：反射外轮廓、孔和折线端点，恢复轮廓方向以及折线所作用的材料侧。先确认图纸明确指定成对关系和镜像基准；分别重建原生模型，再与独立镜像对称差比较。左右件共享代码不意味着共享放行：若原手件与成形、展开或装配证据不符，两件都不得仅凭对称性归档。

### 平板长边双面坡口

`edge_preparation.apply_paired_edge_preparation` 用显式边长、侧面坐标和上下高度定位两条连续直边，再建立可编辑的原生 Chamfer。无唯一匹配、坡口相接未留钝边、或去料体积与预期不符时拒绝；分段边需先按原图证据合并。这里只核几何，不从坡口推断焊缝工艺、热影响或强度。

双侧直边折边也允许在平腹板内布置孔槽；轮廓的实际曲线包围盒必须严格落在两条切线之间。孔槽不能互触或侵入折弯及切边，未知工序时只发布名义成形，不反推生产顺序。

### 型材局部端切和单侧孔

`extruded_end_ops.mill_end` 接收原图登记的轴向端距及闭合加工轮廓，生成原生 Pocket。`drill_one_wall` 要求图纸指明孔属于哪一壁，校验整段圆柱在该壁内且去料体积正确，不能通过通钻或猜选靠近的壁代替。源断面缺失时停在待核；相反方向的孔需先做有证据的坐标变换。

### Terminal trim of a straight channel
`PairedEndTaper` wraps the native section-pocket API for a same-plane slope on both
straight flanges. Its terminal, run, endpoint height, stock thickness and bend
tangencies are explicit. It checks the uncut input and the exact triangular
removal before/after the pocket; it does not remove material across the bends,
infer angled holes, or certify forming allowance. Reuse separately from the
base flange-pair recipe so hole location and handed end remain distinct inputs.

### Rounded rectangular tube stock
`RoundedTube` requires the controlled outside radius as well as box width,
height, wall and ordered length. The parent assembly section can witness
the radius; a title field giving only width × height × wall cannot. The stock
is an editable profile-with-opening and axial Pad; cuts stay as separate native
operations. Establish any trim from projections independently of the pad.

### 端部斜切与折弯诊断

- 挤压型材全截面斜切复用 `ObliqueStockEnd` / `miter_stock_start`，两个端点均来自已核证轴向基准；由原生 Pocket 保留加工历史。
- `bend_preflight.audit_bend_slice` 是只读诊断，区分名义厚度能否切成两个实体、支持面断开和角部仍搭接。加深的诊断截面不参与折弯，不修改原始厚度/避让，不算展开或放行。
- 可分别在 FreeCAD 环境运行 `examples/smoke_stock_miter.py`、`examples/smoke_bend_preflight.py`。
- 斜槽标线处成组圆孔复用 `drill_profile_pattern`：每个孔必须跨越且仅跨越一层材料，入射和退出点均在实体外，且独立圆柱交集体积必须与原生 Pocket 去料一致。几何校验不代替加工标准确认；运行 `examples/smoke_profile_pattern.py` 可核对盲孔拒绝与通孔生成。

### Portable assembly source gate

Before updating or releasing an assembly, use `assembly_sources.checked_source`
for every declared native child, against the assembly's path, the organized
project root, and the expected child SHA-256. An A2plus fixture can retain a valid
cached solid when a child is missing; a successful reopen is not enough. Verify
the file path and content first, then recompute and verify fixed placements and
the assembled shape separately. Do not silently search for a matching basename.

### Native visibility is a release gate

A valid headless B-rep does not prove a part opens visibly in the GUI.
For a single-part delivery, build and check geometry first, then use
`cad_batch.gui_release.finalize_display` in a FreeCAD GUI process to save a
new staged copy. The recipe names the exact formed solid and the helper
verifies the chosen object, explicitly hidden reference objects, native view
data, and unchanged volume and B-rep on the first GUI reopen before any
display correction. The visibility audit rejects a visible historic feature
that is not the Body Tip and a child suppressed by a display container. If
building an axonometric PNG, pass a renderer callback; it receives a copy of
the B-rep opened and checked by this same gate. This does not by itself verify
viewport pixels or camera framing. Do not choose the
largest or first shape: it may be an unfolded blank. This operation is not
an assembly linker and rejects A2plus external-source documents. Run the
assembly source-path and object-selection checks separately. A presentation
correction should preserve the original file ID only after per-file identity,
post-save geometry, and uploaded bytes have been independently verified.

### Self-contained A2plus assemblies with pinned local sources

When the standalone file exposes a flat pattern as its top-level shape,
do not let the external importer silently select it. One verified approach
is to copy the named formed Body and its native dependencies into the target
document, validate the copy against the SHA-256-pinned source shape, then use
A2plus's native local-part conversion. Save both the hidden embedded native
source and the visible A2plus instance. This is a self-contained, pinned
snapshot, not a live external reference. On first GUI reopen, verify the
display set before changing visibility; confirm that a local A2plus update
retains the original placement and two-way B-rep equality. Check a native
recompute and mother-drawing hole positions, envelope and contact before
publishing. Never count tool integration or an unplaced proof as an assembly
delivery; do not modify the standalone sources to make an import pass.

The reusable entry is `cad_batch.local_a2plus`. `LocalPlacement` accepts
two orthonormal axes and a finite origin; the third axis is their cross
product, so a pose cannot silently scale or reflect the part. Each occurrence
records its explicit Body name and source identity. First open requires a
visible A2plus occurrence and a hidden source; its optional update audit
checks the saved pose again from the embedded source rather than the disk.

## 问题统计与防复发

[问题台账](quality/README.md)是架构维护的一部分。以稳定的问题类型 ID 去重统计，和按图号统计的交付量独立。记录新发现时，先在私有记录按「图号/版次、问题类型、阶段」去重；复现次数和受影响图号数分开。同步通用问题、状态、放行规则与测试入口到 GitHub，不公开原图、零件参数、专有标识、私有目录或凭据。旧资料不完整时，把统计标为类型基线，不宣称已补齐全部历史事件。

| 阶段 | 架构必须输出 | 不通过怎么办 |
|---|---|---|
| 接入和分流 | 图号和版次匹配、图纸实体/视图证据、实时重复检查 | 图源或身份冲突入待核；继续不受影响零件 |
| 构建和展开 | 原生特征、成形证据、真实展开及引擎版本 | 缺来源、端点断裂或特征不一致：留试件，不补边、不改图凑结果 |
| 装配 | 已核子件与各实例锚点、真实接触/干涉、来源失效测试 | 不靠缓存或估计位姿，不能把半成品报成总成 |
| 发布 | 首次GUI复开、可见成形体、与原图对应的模型、宏和轴测校验 | 任何一项失败不发布；三份远端回执齐才计新增 |

区分**已防护、待核、待改进**。只有出现通用防线并有复验记录才能转为已防护；待核明确缺哪条原图证据；待改进注明失败时的隔离动作。重复故障沿用原 ID，把新条件变成负向回归。每轮同步同时检查清单、分类统计、规则、架构入口是否一致；历史样例、复检、已有文件恢复不得算新增件。

### 源图和装配放行补充

- 只有在尺寸对象使用自动取值、已核小数位数、毫米换算比例为 1 且无额外舍入步长时，才可用 `dimension_display.matches_display` 解释几何与打印值的舍入差；手工覆写仍按图源冲突隔离。保留实际矢量，不把显示差当加工公差。
- 钣金的标题栏厚度、直壁法向实际厚度、折弯半径说明与同一剖面的内外弧必须一致。`section_agreement.verify_section_agreement` 校验一致性；不能把标题栏的板厚与另一版的圆弧拼成一件，数值检查不等于工艺验证。
- 母 BOM 标注“见本图”的子件要先按气泡关联，再以独立投影确认厚度、孔型和可制造外形。没有独立图纸的真实新件单列，不能减少独立图纸欠项。装配在约束定位前校验同一版次的接口，不能因同图号、孔数相同就忽略孔径、孔型或基准差异，也不能覆盖旧件来强行配装。
- 云工作区重建不等于丢失远端成果。使用固定草稿提交和校验过的工具链，逐级重建私有目的地去重索引，按完整回执恢复实际累计，而不是数文件名。重建和测试不计产出。

下料直管若只在母图出现，从 BOM 读取公称外径、壁厚与料长，再找同一气泡对应投影的两条母线和两个实际端边。stock_projection.verify_square_end_stock 检查两端真闭合、尺寸和垂直度；投影内部如有孔、样条或接头轮廓未分配，仍需核来源，不可批量当成无孔方切。确认后使用同一原生回转建模器并复开检查首、中、尾剖面，按 BOM-only 独立分类。

工作台恢复通过 FreeCAD 自带 Addon Manager，核对官方索引、安装回执和重启注册。SheetMetal 折弯与 V1 展开、V2 带卸料切口、Fasteners 标准映射、A2plus 引用复开分别验收；其中一项通过不代表其余工艺或装配已通过。

源图缓存以车型/图号/源文件标识/内容哈希四项联合隔离。两个车型同尾号或同图号多版均能共存；暂存和预览不能用裸数字图号互相覆盖。原图文件名、图框与母图BOM的对应仍要单独审核。

改制件先核供应商原件的完整截面、版次和基准，再叠加已证实的改制加工。改制图只给切除区域或局部尺寸时，不能把它当成全套制造图。螺纹的内外属性、公差带与引线归属相冲突时，保留原文和实体证据，不纠正后冒充原设计。缩短视图可以用已明确的端距与孔距重建同轴位置，但孔深和近/远壁需要剖面或其他独立证据，不得从中推断另一侧有孔或孔贯通。

重量预检：先对齐单件/总件、材料和工序状态。用独立可证的截面及材料密度给出体积质量区间，缺下界或上界不虚构补齐；向保守方向填满未知去料时可作上界。由图源提供标注取整步长，`mass_evidence.compare_single_piece_mass` 只在区间完全不相交时判冲突。区间重叠不是合格证据，不能替代孔槽、剖面和展开检查。

连接器预检同样只允许按图号构造文件全名后比较，不用字符串包含。子件三件套不证明母图已归档，带修订后缀的候选也不是裸图号的完整交付；带待核前缀的同名档应进入复核而非被覆盖。母图用于只读提取证据时，可在无覆盖的独立暂存区读取。
