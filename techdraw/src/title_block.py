"""Bottom-right title block, independent of the paper frame and archive boxes."""
from svg_elements import node,line as svg_line,cell_text,THICK,TEXT_HEIGHT
from formats import A4_FRAME as DRAWING, A4_SIZE
W,H=A4_SIZE
from paper_coordinates import shift_from_paper
from math import isfinite

COMPANY_NAME_HEIGHT = 5.0
TITLE_TOP_SVG = 221.657
TITLE_PAPER_ANCHOR = (DRAWING[0],round(H-DRAWING[3],3))
TITLE_WIDTH = round(DRAWING[2]-DRAWING[0],3)
TITLE_HEIGHT = round(DRAWING[3]-TITLE_TOP_SVG,3)

def line(group,x1,y1,x2,y2):
    # Title-block rules always use the thick pen, independently of other layers.
    return svg_line(group,x1,y1,x2,y2,THICK)

def build(root, values, standalone=False, anchor=None, *,
          paper_size=(W,H), native_anchor=TITLE_PAPER_ANCHOR, left_on_frame=True):
    page_w,page_h=paper_size
    anchor=native_anchor if anchor is None else anchor
    px,py=anchor
    if not all(isfinite(v) for v in (px,py)) or not (
           0<=px<=page_w-TITLE_WIDTH and 0<=py<=page_h-TITLE_HEIGHT):
        raise ValueError("Title block must fit inside the sheet")
    detached = standalone or anchor!=native_anchor
    g=node(root,"g",id="title-block")
    l,_,r,b=DRAWING
    top=TITLE_TOP_SVG
    a,c=95.038,149.818
    y=249.555
    line(g,l,top,r,top)
    if detached or not left_on_frame:
        line(g,l,top,l,b)
    if detached:
        for segment in [(l,b,r,b),(r,b,r,top)]:
            line(g,*segment)
    for xx in (a,c): line(g,xx,top,xx,b)
    line(g,l,y,r,y)
    for yy in (228.642,235.627,242.570): line(g,l,yy,a,yy)
    for yy in (256.540,263.483,270.468,277.453,284.395): line(g,l,yy,a,yy)
    for xx,yy in ((33.274,b),(53.213,y),(75.099,y)):
        line(g,xx,top,xx,yy)
    line(g,65.151,y,65.151,b)
    line(g,a,270.468,r,270.468)
    for yy in (277.453,284.395): line(g,a,yy,c,yy)
    for xx in (118.914,134.366): line(g,xx,270.468,xx,284.395)
    for xx in (101.007,106.976,112.945): line(g,xx,277.453,xx,284.395)
    def fixed(cell,s,latin=False):
        cell_text(g,cell,s,latin=latin)
    def edit(cell,key,default="",latin=False,size=TEXT_HEIGHT):
        cell_text(g,cell,values.get(key,default),key,latin,size=size)
    # Each text anchor is computed from the same edge coordinates as its grid.
    rev_cols=(l,33.274,53.213,75.099,a)
    rev_rows=(top,228.642,235.627,242.570,y)
    for i,(label,suffix) in enumerate(zip(("标记","更改单号","签　字","日　期"),
                                           ("mark","order","signature","date"))):
        xl,xr=rev_cols[i:i+2]
        fixed((xl,rev_rows[3],xr,y),label)
        for row in range(3):
            edit((xl,rev_rows[row],xr,rev_rows[row+1]),
                 f"revision_{row+1}_{suffix}",latin=suffix=="date")
    signoff_rows=(y,256.540,263.483,270.468,277.453,284.395,b)
    for i,(label,key) in enumerate(zip(("设计","校对","审核","工艺","标审","批准"),
                    ("design","check","review","process","standard_review","approve"))):
        yt,yb=signoff_rows[i:i+2]
        fixed((l,yt,33.274,yb),label)
        edit((33.274,yt,65.151,yb),key)
        edit((65.151,yt,a,yb),key+"_date",latin=True)
    edit((a,top,c,y),"product_model",latin=True)
    company_mid=(top+y)/2
    edit((c,company_mid-9,r,company_mid),"company_line_1","山 西 航 天",size=COMPANY_NAME_HEIGHT)
    edit((c,company_mid,r,company_mid+9),"company_line_2","清华装备有限责任公司",size=COMPANY_NAME_HEIGHT)
    edit((c,y,r,270.468),"part_name")
    edit((c,270.468,r,b),"drawing_number",latin=True)
    # Invisible layout areas inside the material cell; no internal rule.
    edit((a,y,112.5,270.468),"material_form")
    material_mid=(y+270.468)/2
    edit((112.5,material_mid-6,c,material_mid),"material_spec")
    edit((112.5,material_mid,c,material_mid+6),"material_grade")
    for x1,x2,label in [(a,118.914,"阶段标记"),(118.914,134.366,"重量"),(134.366,c,"比例")]:
        fixed((x1,270.468,x2,277.453),label)
    phase_cols=(a,101.007,106.976,112.945,118.914)
    for i,(x1,x2) in enumerate(zip(phase_cols,phase_cols[1:]),1):
        edit((x1,277.453,x2,284.395),f"phase_{i}",latin=True)
    edit((118.914,277.453,134.366,284.395),"weight",latin=True)
    edit((134.366,277.453,c,284.395),"scale","1:1",latin=True)
    # Keep the whole six-slot page label centered as a group.
    start=(a+c)/2 - 15
    for i,label in enumerate(("共","total_sheets","页","第","sheet_number","页")):
        cell=(start+i*5,284.395,start+(i+1)*5,b)
        if label in ("total_sheets","sheet_number"):
            edit(cell,label,"1",latin=True)
        else:
            fixed(cell,label)
    return shift_from_paper(g,(TITLE_PAPER_ANCHOR[0],page_h-b),anchor,page_h)
