"""Position template components in paper mm, measured from the lower left."""
from math import isfinite

def to_svg(x_mm, y_mm, paper_height_mm):
    """Map +X right / +Y up to SVG's +X right / +Y down."""
    return x_mm, paper_height_mm-y_mm

def shift_from_paper(group, native_anchor, target_anchor, paper_height_mm):
    """Move a flat component, preserving SVG text fields and avoiding transforms.

    Both anchors refer to the lower-left corner of that component, in paper mm.
    The component geometry itself is stored in native SVG coordinates.
    """
    if not all(isfinite(v) for v in (*native_anchor,*target_anchor)):
        raise ValueError("Anchor coordinates must be finite")
    x0,y0=to_svg(*native_anchor,paper_height_mm)
    x1,y1=to_svg(*target_anchor,paper_height_mm)
    dx,dy=x1-x0,y1-y0
    group.set("data-paper-anchor-mm", " ".join(f"{x:g}" for x in target_anchor))
    if abs(dx)<1e-9 and abs(dy)<1e-9:
        return group
    for e in group.iter():
        for key,offset in (("x",dx),("x1",dx),("x2",dx),("y",dy),("y1",dy),("y2",dy)):
            if e.get(key) is not None:
                e.set(key,f"{float(e.get(key))+offset:.4f}")
        if e.get("data-cell"):
            rect=map(float,e.get("data-cell").split())
            e.set("data-cell"," ".join(f"{v+offset:.4f}" for v,offset in zip(rect,(dx,dy,dx,dy))))
    return group
