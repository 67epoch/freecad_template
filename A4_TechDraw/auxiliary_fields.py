"""Left-side archive/countersignature boxes and footer, independent of title block."""
from svg_elements import node,line,cell_text,THICK
from drawing_frame import PAGE,DRAWING

def build(root, values):
    g=node(root,"g",id="auxiliary-fields")
    x,y,r,b=PAGE
    l,t,_,bottom=DRAWING
    majors=[t,19.516,33.443,89.239,103.166,117.136,131.064,144.992,
            158.962,172.889,260.519,272.457,284.438]
    minors=[12.531,26.501,96.224,110.151,124.079,138.049,151.977,165.904,
            266.488,278.426,bottom]
    for yy in majors: line(g,x,yy,l,yy,THICK)
    for yy in minors: line(g,x,yy,l,yy)
    for yy in [61.341,200.787]:
        line(g,1.566,yy,24.172,yy)
        line(g,12.869,yy-9.04,12.869,yy+9.04)
    def fixed(cell,s,latin=False):
        cell_text(g,cell,s,latin=latin)
    def edit(cell,key,default="",latin=False):
        cell_text(g,cell,values.get(key,default),key,latin)
    for label,yt,yb in (
        ("电子文档编号",t,12.531),("密　级",19.516,26.501),
        ("会　　签",80.0,89.239),("旧底图登记号",260.519,266.488),
        ("底图登记号",272.457,278.426)):
        fixed((x,yt,l,yb),label)
    fixed((x,284.438,l,bottom),"A4",latin=True)
    for key,yt,yb in (
        ("document_id",12.531,19.516),("security_level",26.501,33.443),
        ("old_archive_id",266.488,272.457),("archive_id",278.426,284.438),
        ("extra_archive_note",209.804,260.519)):
        edit((x,yt,l,yb),key)
    rows=sorted(yy for yy in majors+minors if 89.239<=yy<=172.889)
    for i,(yt,yb) in enumerate(zip(rows,rows[1:]),1):
        edit((x,yt,l,yb),f"countersign_{i}")
    for i,label in enumerate(("第","footer_page","页")):
        cell=(183.75+i*5.6,bottom,183.75+(i+1)*5.6,b)
        if label=="footer_page":
            edit(cell,label,"1",latin=True)
        else:
            fixed(cell,label)
    return g
