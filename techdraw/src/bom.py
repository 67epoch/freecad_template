"""Reusable bottom-up assembly material list."""
import csv
from pathlib import Path
from svg_elements import node,line,cell_text,THICK,THIN,sheet,write
from title_block import TITLE_WIDTH

WIDTH=TITLE_WIDTH
ROW=7
HEADER=14
DEFAULT_ROWS=12
COLUMNS=(
    ("number","序号",0,8,True), ("code","代号",8,48,True),
    ("name","名称",48,92,False), ("quantity","数量",92,100,True),
    ("material","材料",100,138,False), ("unit_weight","单件",138,148,True),
    ("total_weight","总计",148,160,True), ("note","备注",160,WIDTH,False),
)
CSV_HEADERS=tuple(c[1] for c in COLUMNS)

def read_csv(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f)
        if tuple(next(reader,()))!=CSV_HEADERS:
            raise ValueError("BOM CSV 表头应为："+"、".join(CSV_HEADERS))
        rows=[]
        for i,row in enumerate(reader,2):
            if not row or not any(v.strip() for v in row):
                continue
            if len(row)!=len(COLUMNS) or any("\n" in v or "\r" in v for v in row):
                raise ValueError(f"BOM CSV 第 {i} 行须有 8 列，且单元格内不能换行")
            rows.append({col[0]:v.strip() for col,v in zip(COLUMNS,row)})
        return rows

def build(root,x,bottom,rows,values=(),*,attach_bottom=False,attach_right=False):
    """Draw bottom-up from the table's lower-left point in SVG coordinates."""
    if rows<1 or len(values)>rows:
        raise ValueError("BOM 行数至少为 1，且不能少于 CSV 条目数")
    g=node(root,"g",id="material-list")
    header_top=bottom-HEADER
    top=header_top-rows*ROW
    right=x+WIDTH
    line(g,x,top,right,top,THICK)
    line(g,x,top,x,bottom,THICK)
    if not attach_bottom:
        line(g,x,bottom,right,bottom,THICK)
    if not attach_right:
        line(g,right,top,right,bottom,THICK)
    line(g,x,header_top,right,header_top,THICK)
    for i in range(1,rows):
        y=header_top-i*ROW
        line(g,x,y,right,y,THIN)
    half=bottom-HEADER/2
    for _,_,a,_,_ in COLUMNS[1:]:
        line(g,x+a,top,x+a,half if a==148 else bottom,THIN)
    line(g,x+138,half,x+160,half,THIN)
    cell_text(g,(x+138,half,x+160,bottom),"重量")
    for key,label,a,b,latin in COLUMNS:
        cell_text(g,(x+a,header_top,x+b,half if key in
                     {"unit_weight","total_weight"} else bottom),label)
        for i in range(rows):
            data=values[i] if i<len(values) else {}
            v=data.get(key,"") or (str(i+1) if key=="number" else "")
            y=header_top-i*ROW
            cell_text(g,(x+a,y-ROW,x+b,y),v,f"bom_{i+1:02d}_{key}",latin)
    return g

def standalone(path,rows=DEFAULT_ROWS,values=()):
    pad=.5
    height=rows*ROW+HEADER+2*pad
    root=sheet(WIDTH+2*pad,height)
    build(root,pad,height-pad,rows,values)
    write(root,path)
