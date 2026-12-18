# 技术要求块生成器

`render_note.py` 在用户自己的环境中读取经核对的技术要求 JSON。公共仓库不提供项目条文，也不包含字体本体。默认 SVG 独立符号使用标题 5 mm，正文 3.5 mm；标题居中、正文依原序编号、续行缩进。项目可以选择生成 SVG（用于 TechDraw）或 TXT（用于独立技术文件）。

```sh
python techdraw/requirements/render_note.py --library /path/to/local.json --type assembly.example
python techdraw/requirements/render_note.py --library /path/to/local.json --group TR-EXAMPLE --accept-source --out notes.svg
```

数据形状：`groups: [{ group_id, draw_no, name, type, status, references, clauses: [{order, text}] }]`。只有 `status: "visual_verified"` 可以出图；类型查询只列出组，由出图者选择正确版本并确认适用性。将源图编号、页码和项目来源保留在本地库，输出图纸仍需签审。
