"""The left archive/countersignature strip and the footer for landscape sheets."""
from svg_elements import node,line,cell_text,THICK

def build(root, spec, values):
    g=node(root,"g",id="auxiliary-fields")
    l,t,r,b=spec.inner_svg
    outer=spec.outer_svg[0]
    def rule(y,thick=False):
        if thick: line(g,outer,y,l,y,THICK)
        else: line(g,outer,y,l,y)
    def label(yt,yb,value,latin=False):
        cell_text(g,(outer,yt,l,yb),value,latin=latin)
    def field(yt,yb,key,latin=False):
        cell_text(g,(outer,yt,l,yb),values.get(key,""),key,latin)
    for i in range(5):
        rule(t+7*i,i%2==0)
    label(t,t+7,"电子文档编号")
    field(t+7,t+14,"document_id")
    label(t+14,t+21,"密　级")
    field(t+21,t+28,"security_level")
    st=spec.countersign_top_svg
    label(st-9,st,"会　　签")
    for i in range(13):
        rule(st+7*i,i%2==0)
    for i in range(12):
        field(st+7*i,st+7*(i+1),f"countersign_{i+1}")
    mid=(outer+l)/2
    for y in spec.cross_y_svg:
        line(g,outer+1.15,y,l-1.15,y)
        line(g,mid,y-9.04,mid,y+9.04)
    field(spec.cross_y_svg[1]+10,b-31,"extra_archive_note")
    by=[b-31,b-25,b-19,b-13,b-7,b]
    for i,y in enumerate(by):
        rule(y,i in (0,2,4))  # 底图登记号：正下方细、再下一条粗。
    label(by[0],by[1],"旧底图登记号")
    field(by[1],by[2],"old_archive_id")
    label(by[2],by[3],"底图登记号")
    field(by[3],by[4],"archive_id")
    label(by[4],by[5],spec.name,latin=True)
    for i,value in enumerate(("第","footer_page","页")):
        cell=(r-20.805+i*5.6,b,r-20.805+(i+1)*5.6,spec.outer_svg[3])
        if value=="footer_page":
            cell_text(g,cell,values.get(value,"1"),value,True)
        else:
            cell_text(g,cell,value)
    return g
