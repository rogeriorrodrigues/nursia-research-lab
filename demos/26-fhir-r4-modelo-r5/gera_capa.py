"""Capa 1200x675 em estilo diff de código (git diff), com os números de results/resultado.json.
Fontes Inter e JetBrains Mono (OFL, google/fonts) numa pasta fonts/ fora do repositório:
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
    f.set_variation_by_axes([peso if "eight" in str(a.get("name", b"")) or a.get("minimum", 0) >= 100 else a["default"]
                             for a in eixos])
    return f


W, H, M = 1200, 675, 110
img = Image.new("RGB", (W, H), "#FAFAF7")
d = ImageDraw.Draw(img)
mono = fonte("JetBrainsMono[wght].ttf", 26, 500)
mono_b = fonte("JetBrainsMono[wght].ttf", 26, 700)
titulo = fonte("Inter[opsz,wght].ttf", 40, 800)
num = fonte("Inter[opsz,wght].ttf", 150, 900)
peq = fonte("Inter[opsz,wght].ttf", 22, 500)

# cabeçalho de arquivo, como num diff
d.rectangle([0, 0, W, 64], fill="#EEF1F4")
d.text((M, 18), "diff --git a/encounter.json (R4)  b/encounter.json (R5)", font=mono, fill="#57606A")
linhas = [
    ("-", '"class": {"code": "AMB"},', "#FFEBE9", "#CF222E"),
    ("+", '"class": [{"coding": [{"code": "AMB"}]}],', "#E6FFEC", "#1A7F37"),
    ("-", '"period": {"start": "2026-..."},', "#FFEBE9", "#CF222E"),
    ("+", '"actualPeriod": {"start": "2026-..."},', "#E6FFEC", "#1A7F37"),
    (" ", '"status": "finished"   # R5 aceita calado', "#FFF8C5", "#7D4E00"),
]
y = 96
for sinal, txt, fundo, cor in linhas:
    d.rectangle([0, y - 6, W, y + 38], fill=fundo)
    d.text((M - 40, y), sinal, font=mono_b, fill=cor)
    d.text((M, y), txt, font=mono, fill="#1F2328")
    y += 48

# número central
n = f"{res['r5_recusados']}"
d.text((M, 372), n, font=num, fill="#CF222E")
larg = d.textlength(n, font=num)
d.text((M + larg + 30, 408), f"de {res['total']} recursos FHIR R4 válidos", font=titulo, fill="#1F2328")
d.text((M + larg + 30, 462), "recusados pelo import padrão (R5)", font=titulo, fill="#1F2328")
d.text((M, 588), f"fhir.resources {res['versoes']['fhir.resources']} · dados sintéticos · "
       f"conversor de {res['linhas_do_conversor']} linhas: {res['convertidos_aceitos_r5']} de {res['total']}",
       font=peq, fill="#57606A")
d.text((W - 24, H - 34), "rogerio.eti.br", font=peq, fill="#8C959F", anchor="ra")
img.save(AQUI / "results" / "capa.webp", quality=90)
print("results/capa.webp")
