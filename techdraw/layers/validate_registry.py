from pathlib import Path
import csv,json,re,sys

def main():
    base=Path(__file__).parent
    r=json.loads((base/"registry.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d+\.\d+\.\d+",r["version"])
    layers=r["layers"];keys=[x["id"] for x in layers]
    assert len(keys)==len(set(keys))
    for profile in ("screen","screen_light"):
        assert len({el[profile].lower() for el in layers})==len(layers)
        assert all(re.fullmatch(r"#[0-9a-fA-F]{6}",el[profile]) for el in layers)
    for el in layers:
        assert re.fullmatch(r"[A-Z]+(?:-[A-Z]+)*",el["id"])
        assert el["style"] in r["line_types"]
        assert re.fullmatch(r"#[0-9a-fA-F]{6}",el["screen"])
        assert el["width_mm"] is None or 0<el["width_mm"]<=2
        assert el["print_color"]==("#000000" if el["plot"] else None)
        assert el["rule"]
    cols=list(layers[0])
    csv_path=base/"registry.csv"
    if "--export" in sys.argv:
        with csv_path.open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader();writer.writerows(layers)
    with csv_path.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    assert rows==[{k:("" if v is None else str(v)) for k,v in el.items()} for el in layers]
    print(r["version"],len(layers),"layers; CSV matches registry JSON")

if __name__=="__main__":main()
