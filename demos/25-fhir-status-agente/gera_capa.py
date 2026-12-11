"""Capa estilo painel de embarque (split-flap): tiles pretos, letras ambar mono."""
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 675
BG, TILE, AMB, DIM, BR = "#121212", "#232323", "#FFB000", "#7A6A45", "#F2F2F2"
MONO = "fonts/JetBrainsMono%5Bwght%5D.ttf"
INTER = "fonts/Inter%5Bopsz,wght%5D.ttf"


def fonte(path, size, peso):
    f = ImageFont.truetype(path, size)
    try:
        eixos = {a["name"]: a for a in f.get_variation_axes()}
        vals = []
        for a in f.get_variation_axes():
            n = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
            vals.append(peso if n.lower().startswith("weight") else a["default"])
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f


def linha_flap(d, x, y, texto, cel_w, cel_h, f, cor=AMB):
    for i, ch in enumerate(texto):
        cx = x + i * (cel_w + 4)
        d.rounded_rectangle([cx, y, cx + cel_w, y + cel_h], radius=4, fill=TILE)
        d.line([cx, y + cel_h // 2, cx + cel_w, y + cel_h // 2], fill=BG, width=2)
        if ch != " ":
            bb = d.textbbox((0, 0), ch, font=f)
            d.text((cx + (cel_w - (bb[2] - bb[0])) / 2 - bb[0], y + (cel_h - (bb[3] - bb[1])) / 2 - bb[1]),
                   ch, font=f, fill=cor)


def main(saida, linhas, titulo, rodape):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    ft = fonte(INTER, 40, 800)
    d.text((110, 60), titulo, font=ft, fill=BR)
    fl = fonte(MONO, 30, 700)
    y = 150
    for texto, cor in linhas:
        linha_flap(d, 110, y, texto, 34, 52, fl, AMB if cor == "a" else (DIM if cor == "d" else BR))
        y += 66
    fr = fonte(INTER, 24, 500)
    d.text((110, H - 95), rodape, font=fr, fill="#BDBDBD")
    fs = fonte(INTER, 18, 500)
    d.text((W - 160, H - 40), "rogerio.eti.br", font=fs, fill="#8A8A8A")
    img.save(saida, "WEBP", quality=90)


if __name__ == "__main__":
    import json
    cfg = json.load(open(sys.argv[1]))
    main(cfg["saida"], cfg["linhas"], cfg["titulo"], cfg["rodape"])
