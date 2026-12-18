"""Bottom-right title block, independent of the paper frame and archive boxes."""
from svg_elements import node,line,text,THICK
from drawing_frame import DRAWING

def build(root, values, standalone=False):
    g=node(root,"g",id="title-block")
    l,_,r,b=DRAWING
    top=221.657
    a,c=95.038,149.818
    y=249.555
    line(g,l,top,r,top,THICK)
    if standalone:
        for segment in [(l,top,l,b),(l,b,r,b),(r,b,r,top)]:
            line(g,*segment,THICK)
    for xx in (a,c): line(g,xx,top,xx,b,THICK)
    line(g,l,y,r,y,THICK)
    for yy in (228.642,235.627,242.570): line(g,l,yy,a,yy,THICK)
    for yy in (256.540,263.483,270.468,277.453,284.395): line(g,l,yy,a,yy)
    for xx,yy in ((33.274,b),(53.213,y),(75.099,y)):
        line(g,xx,top,xx,yy)
    line(g,65.151,y,65.151,b)
    line(g,a,270.468,r,270.468)
    for yy in (277.453,284.395): line(g,a,yy,c,yy)
    for xx in (118.914,134.366): line(g,xx,270.468,xx,284.395)
    for xx in (101.007,106.976,112.945): line(g,xx,277.453,xx,284.395)
    line(g,113.707,259.080,140.293,259.080)
    def fixed(x,y,s,size=3.1): text(g,x,y,s,size)
    def edit(x,y,key,default="",size=3.35):
        text(g,x,y,values.get(key,default),size,"middle",key)
    for i,(label,x) in enumerate(zip(("标记","更改单号","签　字","日　期"),
                                      (29.294,43.244,64.156,85.068))):
        fixed(x,248.05,label)
        for row,yy in enumerate((226.66,233.64,240.60),1):
            edit(x,yy,f"revision_{row}_{('mark','order','signature','date')[i]}",size=2.8)
    for i,(label,key) in enumerate(zip(("设计","校对","审核","工艺","标审","批准"),
                    ("design","check","review","process","standard_review","approve"))):
        yy=254.63+i*6.972
        fixed(29.294,yy,label)
        edit(49.21,yy,key)
        edit(80.094,yy,key+"_date")
    edit(122.428,238.42,"product_model",size=5.2)
    edit(177.187,232.95,"company_line_1","山 西 航 天",4.4)
    edit(177.187,242.52,"company_line_2","清华装备有限责任公司",4.4)
    edit(177.187,262.40,"part_name",size=5.2)
    edit(177.187,283.00,"drawing_number",size=5.5)
    edit(105.2,262.6,"material_form",size=4.2)
    edit(127.0,257.4,"material_spec",size=3.4)
    edit(127.0,264.3,"material_grade",size=3.4)
    for x,label in [(106.976,"阶段标记"),(126.640,"重量"),(142.092,"比例")]:
        fixed(x,275.62,label)
    for i,x in enumerate([98.02,103.99,109.96,115.93],1):
        edit(x,282.49,f"phase_{i}")
    edit(126.640,282.49,"weight")
    edit(142.092,282.49,"scale","1:1")
    for x,label in [(108.1,"共"),(117.4,"页"),(126.8,"第"),(135.7,"页")]:
        fixed(x,289.97,label)
    edit(112.7,289.97,"total_sheets","1")
    edit(131.2,289.97,"sheet_number","1")
    return g
