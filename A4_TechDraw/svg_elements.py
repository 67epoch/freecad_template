"""Shared SVG helpers. Geometry uses millimetres with origin at upper left."""
from xml.etree import ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
FC = "https://www.freecad.org/wiki/index.php?title=Svg_Namespace"
ET.register_namespace("", SVG)
ET.register_namespace("freecad", FC)
FONT = "HYSWLongFangSong, Noto Sans CJK SC, PingFang SC, SimSun, sans-serif"
THICK, THIN = .381, .169

def node(parent, tag, **attrs):
    return ET.SubElement(parent, f"{{{SVG}}}{tag}", {
        k.replace("_", "-"): str(v) for k, v in attrs.items()
    })

def line(parent, x1, y1, x2, y2, width=THIN):
    return node(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2,
                stroke="#000000", stroke_width=width)

def text(parent, x, y, value, size=3.05, anchor="middle", key=None):
    # Put the anchor on the text tag and the content in tspan for TechDraw.
    el = node(parent, "text", x=x, y=y, font_family=FONT, font_size=size,
              text_anchor=anchor, fill="#000000", **{"xml:space": "preserve"})
    if key is not None:
        el.set(f"{{{FC}}}editable", key)
        el.set("id",key)
    node(el, "tspan").text = value if value else "\u00a0"
    return el

def sheet(w, h):
    return ET.Element(f"{{{SVG}}}svg", {"version":"1.1", "width":f"{w:g}mm",
        "height":f"{h:g}mm", "viewBox":f"0 0 {w:g} {h:g}"})

def write(root, file):
    # Do not indent: extra literal whitespace inside editable text can show.
    ET.ElementTree(root).write(file, encoding="utf-8", xml_declaration=True)
