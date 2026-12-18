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
