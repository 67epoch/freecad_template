# FreeCAD TechDraw | A4 竖版项目图框

以 PM120（4302）项目实发 PDF 的 A4 竖版为样本，按 210 × 297 mm 定位。保留图框、左侧档案与会签栏、底部署名/更改记录、产品型号、材料、阶段标记、重量、比例和页码。不是从通用 CAXA 底稿改字；不携带样图中的零件视图、图号、人员、签字或日期。

## 使用
在 FreeCAD 选择 **TechDraw → 使用模板插入页面**，打开 `svg/A4_Portrait_TechDraw.svg`。显示图框，并可用可编辑文本标记或模板对象的 **Editable Texts** 改字段。默认图名、图号、签审、材料等留空；页码与比例是可改的初始值，不自动与视图比例或页数联动。章签、尺寸线、粗糙度等属于项目内容，不放在图框里。模板所有文字（固定栏名、可编辑字段、数字和字母）统一指定汉仪长仿宋体（HYSWLongFangSong），SVG 普通栏位名义字号为 3.5 mm；公司名称两行单独设为 5 mm，不声明替代字体。通过栏格边界计算横向中点及纵向字形中心；汉字和数字按此字体的不同基线作补偿。公司两行字和页码按组合整体居中。系统仍可能在缺字体时自动替代，因此正式出图前必须安装有授权的字体，并核对 PDF 实际使用的字族。模板本身不附带字体文件。TechDraw 后续添加的尺寸、注释和明细表不是模板文字，也要在相应对象的属性中单独选用同一字体。打印选实际大小，不要缩放到纸张；原稿外框接近纸边，设备不支持无边距时可优先交付 PDF。

## 改哪里
| 内容 | 源文件 | 单独输出 |
| --- | --- | --- |
| 纸边、内框 | `drawing_frame.py` | `A4_Portrait_Frame.svg` |
| 底部标题栏和更改格 | `title_block.py` | `A4_Portrait_TitleBlock.svg` |
| 左侧归档、会签和外页码 | `auxiliary_fields.py` | `A4_Portrait_Auxiliary.svg` |
| 三件合成 | `generate.py` | `A4_Portrait_TechDraw.svg` |

各组件共享 A4 左上角坐标，便于叠合；标题栏独立版保留完整边，组合版避免重复绘制外框边。公司名称也可编辑。用 `python3 generate.py` 重新生成全部文件，不需要第三方 Python 包。用 `python3 generate.py --values example-fields.json --out example-output` 可生成带示范资料的另一套图框，避免覆盖原件。请勿把实名签审或实际项目图样提交到公开仓库。

## 检查

安装 Inkscape 与 Poppler 后，可执行 `python3 verified_preview.py` 生成正式截图。脚本先生成临时 PDF，用 `pdffonts` 检查其中的字体；只有确认全部是汉仪长仿宋体才会生成整页和标题栏放大 PNG。缺字体或检测到替代字体时不发布截图。

`python3 test_templates.py` 校验纸张尺寸、模块分离、字段唯一性和示范值转义。已用 FreeCAD 1.0.0 读取组合模板，识别 58 个可编辑字段，并写入带中文的零件名和图号验证。

本次仅做 A4 竖版。A0–A3 应分别核对对应幅面的项目图样，不直接等比放大。
