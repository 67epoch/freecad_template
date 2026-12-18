"""Shared SVG helpers. Geometry uses millimetres with origin at upper left."""
from xml.etree import ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
FC = "https://www.freecad.org/wiki/index.php?title=Svg_Namespace"
ET.register_namespace("", SVG)
ET.register_namespace("freecad", FC)
FONT = "HYSWLongFangSong"
THICK, THIN = .381, .169
TEXT_HEIGHT = 3.5

def node(parent, tag, **attrs):
    return ET.SubElement(parent, f"{{{SVG}}}{tag}", {
        k.replace("_", "-"): str(v) for k, v in attrs.items()
    })

def line(parent, x1, y1, x2, y2, width=THIN):
    return node(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2,
                stroke="#000000", stroke_width=width)

def cell_text(parent, cell, value, key=None, latin=False, size=TEXT_HEIGHT):
    """Center on the cell, compensating for the SVG text baseline.
    
    HYSWLongFangSong has visible Chinese bounds around -0.18 to +0.80 em;
    digits and uppercase sit around 0 to +0.67 em. Coordinates are in mm.
    """
    x0, y0, x1, y1 = cell
    x = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    baseline = 0.335 if latin else 0.310
    el = node(parent, "text", x=f"{x:.4f}", y=f"{cy + size*baseline:.4f}",
              font_family=FONT, font_size=size, text_anchor="middle",
              fill="#000000", data_cell=" ".join(str(v) for v in cell),
              **{"xml:space": "preserve"})
    if key is not None:
        el.set(f"{{{FC}}}editable", key)
        el.set("id", key)
    node(el, "tspan").text = value if value else "\u00a0"
    return el

def sheet(w, h):
    return ET.Element(f"{{{SVG}}}svg", {"version":"1.1", "width":f"{w:g}mm",
        "height":f"{h:g}mm", "viewBox":f"0 0 {w:g} {h:g}"})

def write(root, file):
    # Do not indent: extra literal whitespace inside editable text can show.
    ET.ElementTree(root).write(file, encoding="utf-8", xml_declaration=True)
