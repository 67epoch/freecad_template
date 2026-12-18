"""Shared left archive and countersignature strip, plus exterior page number."""
from svg_elements import node,line,cell_text,THIN,THICK

def build(root,spec,values):
    g=node(root,"g",id="auxiliary-fields")
    l,t,r,b=spec.inner_svg
    x,_,_,paper_bottom=spec.outer_svg
    def rule(y,thick=False):
        line(g,x,y,l,y,THICK if thick else THIN)
    def content(cell,value,key=None,latin=False):
        cell_text(g,cell,values.get(key,value) if key else value,key,latin)
    def left(yt,yb,value="",key=None,latin=False):
        content((x,yt,l,yb),value,key,latin)

    # A4 uses the measured row heights; landscape left strips use nominal rows.
    portrait=spec.name=="A4"
    header=[t,12.531,19.516,26.501,33.443] if portrait else [t+7*i for i in range(5)]
    for i,y in enumerate(header):
        rule(y,i%2==0)
    for i,(s,key) in enumerate((("电子文档编号",None),("","document_id"),
                                 ("密　级",None),("","security_level"))):
        left(header[i],header[i+1],s,key)
    st=spec.countersign_y
    left(80.0 if portrait else st[0]-9,st[0],"会　　签")
    for i,y in enumerate(st):
        rule(y,i%2==0)
        if i:
            left(st[i-1],y,key=f"countersign_{i}")

    mid=(x+l)/2
    for cy in spec.cross_y:
        line(g,1.566 if portrait else x+1.15,cy,
             24.172 if portrait else l-1.15,cy)
        cx=12.869 if portrait else mid
        line(g,cx,cy-9.04,cx,cy+9.04)
    footer=[260.519,266.488,272.457,278.426,284.438,b] if portrait else [
        b-31,b-25,b-19,b-13,b-7,b]
    left(209.804 if portrait else spec.cross_y[1]+10,footer[0],key="extra_archive_note")
    for i,(s,key) in enumerate((("旧底图登记号",None),("","old_archive_id"),
                                 ("底图登记号",None),("","archive_id"),(spec.name,None))):
        rule(footer[i],i in (0,2,4))
        left(footer[i],footer[i+1],s,key,latin=i==4)
    rule(b)
    for i,s in enumerate(("第","1","页")):
        xl=r-20.805+i*5.6
        content((xl,b,xl+5.6,paper_bottom),s,"footer_page" if i==1 else None,latin=i==1)
    return g
