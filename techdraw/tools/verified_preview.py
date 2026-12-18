#!/usr/bin/env python3
"""Render A4 previews only when every text run uses the exact required font."""
import argparse
from pathlib import Path
import re
from subprocess import check_output, run
from tempfile import TemporaryDirectory
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from svg_elements import FONT
from xml.etree import ElementTree as ET

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--svg",type=Path,default=ROOT/"templates/A4/A4_Portrait_TechDraw.svg")
    p.add_argument("--out",type=Path,default=Path("verified-previews"))
    p.add_argument("--dpi",type=int,default=210)
    args=p.parse_args()
    root=ET.parse(args.svg).getroot()
    w,h=(float(root.get(k).removesuffix("mm")) for k in ("width","height"))
    stem=args.svg.stem.removesuffix("_TechDraw")
    with TemporaryDirectory() as tmp:
        pdf=Path(tmp)/"check.pdf"
        try:
            run(["inkscape",str(args.svg),"--export-type=pdf",f"--export-filename={pdf}"],check=True)
            lines=check_output(["pdffonts",str(pdf)],text=True).splitlines()
        except (OSError, RuntimeError) as e:
            p.exit(1,f"需要 Inkscape 和 Poppler：{e}\n")
        fonts={re.sub(r"^[A-Z]{6}\+","",line.split()[0])
               for line in lines[2:] if line.strip()}
        if fonts!={FONT}:
            p.exit(1,"字体校验未通过。要求："+FONT+"；实际："+(", ".join(sorted(fonts)) or "未检测到字体")+"。未生成正式截图。\n")
        args.out.mkdir(parents=True,exist_ok=True)
        common=["pdftoppm","-singlefile","-png","-r",str(args.dpi)]
        run([*common,str(pdf),str(args.out/stem)],check=True)
        pixels=lambda mm:round(mm*args.dpi/25.4)
        band=86
        # Include the entire title block on any A-series format; zoom can
        # exclude unused areas by trimming leftward from the rightmost edge.
        left=max(0,w-210)
        run([*common,"-x",str(pixels(left)),"-y",str(pixels(h-band)),
             "-W",str(pixels(w-left)),"-H",str(pixels(band)),
             str(pdf),str(args.out/(stem+"_TitleBlock"))],check=True)

if __name__=="__main__": main()
