# FreeCAD TechDraw 图框

A1、A2、A3 横版共用已经校订的 A4 竖版标题栏和图框边距。图框随纸幅扩大，左侧附栏随纸高调整，右下角标题栏保持 **179.240 × 69.723 mm** 不缩放。A0 暂不提供。

## 在 FreeCAD 使用

切到 **TechDraw → 使用模板插入页面**，选择 templates/A2/A2_Landscape_TechDraw.svg（以 A2 为例）。组合 SVG 一次载入图框、标题栏和左侧附栏。每个幅面的同文件夹还包含各自独立的 SVG 和 Placement.json；不需要逐件插入。模板的可编辑文本可通过页面上的文本标记或 **Editable Texts** 修改。默认图名、图号、签审和材料留空；页码和比例可改，但不会自动与视图或总页数联动。

纸张左下角为 (0,0)，单位 mm，X 向右、Y 向上；生成 SVG 时自动换算为左上原点。普通栏文字 3.5 mm、公司名称两行 5 mm，均用汉仪长仿宋体（HYSWLongFangSong）并按栏居中。标题栏用粗线，材料格无短横线，左侧底图登记号下先细后粗。字体本体未随库发布；出图机使用已有授权的字体。尺寸、注释与明细表如另行添加，应在对应对象里指定字体。

## 目录与生成

- **src/**：单一生成入口与共享图框、左栏和标题栏。
- **templates/A1** 至 **templates/A4**：按幅面归档的组合模板、单独组件、锚点位置。
- **examples/**：可编辑字段的示例，不含实际签审。
- **tests/**：纸张、线宽、字号、锚点和字段检查。
- **tools/verified_preview.py**：校验实际用字后才出 PNG，需要 Inkscape 和 Poppler。

从本目录运行：

    python3 src/generate.py
    python3 src/generate.py --format A2 --values examples/fields.json --out /tmp/example
    python3 src/generate.py --format A4 --title-anchor 24.315 7.62 --out /tmp/position
    python3 -m unittest discover -s tests
    python3 tools/verified_preview.py --svg templates/A3/A3_Landscape_TechDraw.svg

生成器只用 Python 标准库。--title-anchor 以纸张左下为基准，只作用于指定幅面的标题栏。另存测试或自定义版本时使用 --out，避免覆盖仓库内的出图模板。

## 装配图材料明细表（BOM）

按项目总装图的格式：底部表头，序号 1 靠近标题栏，后续记录向上排。列为 **序号、代号、名称、数量、材料、重量（单件、总计）、备注**。以下两个现成文件在 templates/BOM/：

- **BOM_12rows.svg**：独立明细表。已有工程图时，选中工程图页面，用 TechDraw 的「插入 SVG 符号」插入，比例设为 1:1，再移到标题栏上方；通过符号的 Editable Texts 修改。
- **A4_Portrait_BOM_TechDraw.svg**：带 12 行明细表的 A4 组合页。新建工程图时直接当作页面模板插入，明细表已贴在标题栏上方，可编辑表格内容。普通 A1–A4 空白图框不受影响。

明细表宽 179.240 mm，不随纸幅放大；每个数据行 7 mm，文字是 3.5 mm 汉仪长仿宋体。横向和纵向均按格居中。重量栏按项目约定统一填 kg，预设模板不自动推算总计，也不从装配模型自动提取物料。长代号、名称或备注应留意栏宽，生成器不会擅自缩字。序号未填写时按 CSV 从第 1 项向上排；其他未填值留空。

用同一个生成入口调整行数或导入 CSV（UTF-8，Excel 导出的带 BOM 文件也可读）：

    python3 src/generate.py --format A3 --bom-rows 12 --out /tmp/bom_a3
    python3 src/generate.py --format A3 --bom-rows 12 --bom-csv examples/bom-demo.csv --out /tmp/bom_a3

输出会同时包含独立 BOM SVG 和指定幅面的 BOM 组合 SVG。若行数超出内框，生成器会报错，请另起图页或用更大的纸幅。CSV 示例是虚构内容，不含项目明细。
