#!/usr/bin/env python3
"""Render A4 previews only when every text run uses the exact required font."""
import argparse
from pathlib import Path
import re
from subprocess import check_output, run
from tempfile import TemporaryDirectory
from svg_elements import FONT

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--svg",type=Path,default=Path(__file__).parent/"svg/A4_Portrait_TechDraw.svg")
    p.add_argument("--out",type=Path,default=Path("verified-previews"))
    args=p.parse_args()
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
        common=["pdftoppm","-singlefile","-png","-r","210"]
        run([*common,str(pdf),str(args.out/"A4_portrait")],check=True)
        # Crop the bottom from 218 mm to the paper edge, at 210 dpi.
        y=round(218*210/25.4)
        run([*common,"-x","0","-y",str(y),"-W",str(round(210*210/25.4)),
             "-H",str(round(79*210/25.4)),str(pdf),str(args.out/"A4_title_block")],check=True)
if __name__=="__main__": main()
