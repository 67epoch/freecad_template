# 成品 PDF 回读

`pdf_readback.py` 单独打开已经写出的 PDF，以 PyMuPDF 提取真实字形、行方向和位置。不读取原生 CAD 的自报值，不把 SVG 门禁的通过状态当作 PDF 检查结果。它用 Inkscape 测量同一张待出图 SVG 指定文本层的字墨框，在纸面上核对文字内容、方向和位置。

## 调用

```sh
FONTCONFIG_FILE=/path/to/fontconfig.xml python3 pdf_readback.py \
  final.svg final.pdf --require-font HYSWLongFangSong --out pdf-check.json

# 具备独立图层的 PDF 可追加：
# --require-ocg DIMENSIONS --require-ocg ANN-REQUIREMENT
# 合订稿的单张页检查可追加：
# --page 4 --expected-pages 10
```

`audit(svg, pdf, *, layers=('DIMENSIONS','ANN-REQUIREMENT'), page=1, expected_pages=1, label_tolerance_mm=1.10, required_fonts=(), required_ocgs=(), inkscape='inkscape')` 返回 JSON 兼容的字典。`page` 是从 1 开始的 PDF 页码，纸幅强制检查全部页面；核对合订稿所有标注要按逐张 SVG 和对应页码分别调用。CLI 零退出码表示通过，未通过为 1。依赖 PyMuPDF、Inkscape、fontconfig 及指定的实际字体。

## 能确认的内容

- PDF 可打开；总页数正确；逐页可视纸幅和 MediaBox 与 SVG 毫米幅面一致（0.12 mm 容差），PDF 页没有另外旋转。
- 默认尺寸与技术要求两个层的文字全部按出现次数一一核对。核对旋转方向（允许 12° 误差）及近似纸面位置，重复数字不能借用同一 PDF 字形；完整数字不可匹配成别的数字的一段。位置容差默认 1.10 mm，用于容纳 PDF 排印框与 SVG 实际字墨框的度量差异；必要时应按已知模板收紧，不能用它评价排版净空。
- 可明确指定应嵌入的确切字体与 OCG 名称。字体检查是页级资源核验；OCG 检查是目录名称核验，不代表相应的每条矢量都属于该层。

## 不确认的内容

PDF 文本回读不替代 CAD 模型、标准尺寸语义、SVG 净空或最终目视检查。箭头、几何绘制的直径符号、线型、曲线、印色及 OCG 实际成员不能从文本推断；不可搜的轮廓字和栅格字不能通过此关。默认不拒绝其他层上的额外文字，也不声称审核了整页可见性的所有剪裁问题。字体或字墨度量工具缺失时 fail closed。

已执行：GB 单件 23/23 匹配（汉仪长仿宋，最大比对中心差 0.6777 mm）；将同幅面、同嵌入字体的旧 PDF 冒充该图，仅 5/23 匹配并被拒。实测另一黑白分层 PDF 可通过 20/20 及两层名称核验。
