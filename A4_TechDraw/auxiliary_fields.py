"""Left-side archive/countersignature boxes and footer, independent of title block."""
from svg_elements import node,line,text,THICK
from drawing_frame import PAGE,DRAWING

def build(root, values):
    g=node(root,"g",id="auxiliary-fields")
    x,y,r,b=PAGE
    l,t,_,bottom=DRAWING
    mid=(x+l)/2
    majors=[t,19.516,33.443,89.239,103.166,117.136,131.064,144.992,
            158.962,172.889,260.519,272.457,278.426]
    minors=[12.531,26.501,96.224,110.151,124.079,138.049,151.977,165.904,
            266.488,284.438,bottom]
    for yy in majors: line(g,x,yy,l,yy,THICK)
    for yy in minors: line(g,x,yy,l,yy)
    for yy in [61.341,200.787]:
        line(g,1.566,yy,24.172,yy)
        line(g,12.869,yy-9.04,12.869,yy+9.04)
    for label,yy in [("电子文档编号",10.55),("密　级",24.9),("会　　签",87.0),
                     ("旧底图登记号",265.0),("底图登记号",277.05)]:
        text(g,mid,yy,label,3.15)
    text(g,5.2,289.46,"A4",4.0,"start")
    for key,yy in [("document_id",17.63),("security_level",31.94),("old_archive_id",270.98),
                   ("archive_id",282.95),("extra_archive_note",288.95)]:
        text(g,mid,yy,values.get(key,""),3,"middle",key)
    for i,yy in enumerate([94.2,101.2,108.2,115.2,122.1,129.1,136.1,143.0,
                           150,157,164,171],1):
        key=f"countersign_{i}"
        text(g,mid,yy,values.get(key,""),3,"middle",key)
    text(g,186.1,295.62,"第",3.2)
    text(g,197.8,295.62,"页",3.2)
    text(g,192.1,295.62,values.get("footer_page","1"),3.2,"middle","footer_page")
    return g
