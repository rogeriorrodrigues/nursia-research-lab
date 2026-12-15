"""Capa 1200x675, estilo "fichas de token" em fundo mostarda, com os números de results/resultado.json.
Fontes Inter e JetBrains Mono (OFL, google/fonts) numa pasta fora do repositório:
  python3 gera_capa.py /caminho/para/fonts
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
FONTES = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "fonts"
res = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))


def fonte(nome, tam, peso):
    f = ImageFont.truetype(str(FONTES / nome), tam)
    eixos = f.get_variation_axes()
    f.set_variation_by_axes([peso if a.get("minimum", 0) >= 100 else a["default"] for a in eixos])
    return f


W, H, M = 1200, 675, 110
img = Image.new("RGB", (W, H), "#F2C14E")
d = ImageDraw.Draw(img)
mono = fonte("JetBrainsMono[wght].ttf", 30, 600)
eti = fonte("Inter[opsz,wght].ttf", 24, 700)
num = fonte("Inter[opsz,wght].ttf", 168, 900)
tit = fonte("Inter[opsz,wght].ttf", 40, 800)
peq = fonte("Inter[opsz,wght].ttf", 22, 500)


def fichas(y, rotulo, pecas, fundo):
    d.text((M, y - 34), rotulo, font=eti, fill="#1B1B1B")
    x = M
    for p in pecas:
        t = p.replace(" ", "·")
        larg = d.textlength(t, font=mono) + 28
        d.rounded_rectangle([x + 4, y + 4, x + larg + 4, y + 58], 10, fill="#1B1B1B")
        d.rounded_rectangle([x, y, x + larg, y + 54], 10, fill=fundo, outline="#1B1B1B", width=3)
        d.text((x + 14, y + 10), t, font=mono, fill="#1B1B1B")
        x += larg + 12
    d.text((x + 10, y + 10), f"= {len(pecas)}", font=mono, fill="#1B1B1B")


pc = res["pedacos"]["cl100k_base"]
fichas(80, "PT", pc["saturação de oxigênio"], "#FFFFFF")
fichas(200, "EN", pc["oxygen saturation"], "#BFE3F2")

t = res["totais"]["texto livre (prosa + nota)"]["cl100k_base"]
n = f"{t['razao']:.2f}x".replace(".", ",")
d.text((M, 300), n, font=num, fill="#1B1B1B")
lx = M + d.textlength(n, font=num) + 30
d.text((lx, 352), "mais tokens pro", font=tit, fill="#1B1B1B")
d.text((lx, 402), "mesmo texto livre", font=tit, fill="#1B1B1B")
d.text((lx, 452), "em português", font=tit, fill="#1B1B1B")
o2 = res["totais"]["texto livre (prosa + nota)"]["o200k_base"]["razao"]
d.text((M, 560), f"cl100k_base, {t['pt']} contra {t['en']} tokens · no o200k_base, {o2:.2f}x".replace(".", ",")
       + " · dados sintéticos", font=peq, fill="#3A3A3A")
d.text((W - 24, H - 34), "rogerio.eti.br", font=peq, fill="#3A3A3A", anchor="ra")
img.save(AQUI / "results" / "capa.webp", quality=90)
