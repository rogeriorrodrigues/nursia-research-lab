"""Gera results/por_layout.png e results/capa.webp a partir de results/resultado.json (Pillow)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
r = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))
I = "/usr/share/fonts/opentype/inter/"
F = lambda w, s: ImageFont.truetype(I + f"Inter-{w}.otf", s)
M = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", s)
g, c = r["modos"]["geometric"], r["modos"]["classifier"]
layouts = list(dict.fromkeys(x["layout"] for x in g["campos"]))

# gráfico por layout
W, H = 1600, 1060
im = Image.new("RGB", (W, H), "#FFFFFF"); d = ImageDraw.Draw(im)
d.text((60, 40), "Rótulo certo por layout de campo: geometric x classifier", font=F("Bold", 38), fill="#111827")
d.text((60, 95), f"docling {r['versoes']['docling']} · ficha sintética com {r['campos']} campos AcroForm · OCR desligado",
       font=F("Regular", 22), fill="#4B5563")
CG, CC = "#9CA3AF", "#0F766E"
d.rectangle([60, 145, 84, 169], fill=CG); d.text((94, 143), f"geometric ({g['certos']}/{r['campos']})", font=F("Medium", 24), fill="#374151")
d.rectangle([400, 145, 424, 169], fill=CC); d.text((434, 143), f"classifier ({c['certos']}/{r['campos']})", font=F("Medium", 24), fill="#374151")
y = 210; x0 = 330; escala = 160
for lay in layouts:
    gl = [x for x in g["campos"] if x["layout"] == lay]; cl = [x for x in c["campos"] if x["layout"] == lay]
    n = len(gl); a = sum(x["certo"] for x in gl); b = sum(x["certo"] for x in cl)
    d.text((60, y + 14), lay, font=F("Medium", 26), fill="#111827")
    d.rectangle([x0, y, x0 + n * escala, y + 26], outline="#E5E7EB", width=2)
    d.rectangle([x0, y, x0 + a * escala, y + 26], fill=CG)
    d.text((x0 + n * escala + 14, y), f"{a}/{n}", font=M(22), fill="#374151")
    d.rectangle([x0, y + 32, x0 + n * escala, y + 58], outline="#E5E7EB", width=2)
    d.rectangle([x0, y + 32, x0 + b * escala, y + 58], fill=CC)
    d.text((x0 + n * escala + 14, y + 32), f"{b}/{n}", font=M(22), fill="#0F766E")
    y += 84
d.text((60, H - 46), "Pontilhado: o geometric devolve a chave com os pontos (\"Convênio .......\"). Grade: os dois erram o 3º turno.",
       font=F("Regular", 21), fill="#374151")
im.save(AQUI / "results" / "por_layout.png", optimize=True)

# capa: ficha de papel com etiquetas (estilo novo)
W, H = 1200, 675
im = Image.new("RGB", (W, H), "#E8EEF2"); d = ImageDraw.Draw(im)
d.rounded_rectangle([110, 60, 1090, 615], radius=10, fill="#FFFFFF", outline="#CBD5E1", width=2)
d.text((150, 95), "FORMULÁRIO PDF · RÓTULO DE CADA CAMPO", font=F("Bold", 26), fill="#334155")
d.text((150, 150), f"{c['certos']} de {r['campos']}", font=F("Black", 140), fill="#0F766E")
d.text((152, 310), "com o classifier do Docling 2.157.0", font=F("Medium", 32), fill="#1E293B")
d.text((152, 352), f"{g['certos']} de {r['campos']} com o modo geometric", font=F("Medium", 32), fill="#64748B")
rows = [("Convênio", "Particular", True), ("Enfermeiro responsável", "", True), ("IMC", "25,5", True)]
yy = 430
for rot, val, ok in rows:
    d.text((150, yy + 4), rot, font=F("Regular", 22), fill="#334155")
    d.rectangle([470, yy, 760, yy + 34], outline="#94A3B8", width=2)
    d.text((480, yy + 5), val, font=M(20), fill="#1E293B")
    d.rounded_rectangle([780, yy + 2, 1040, yy + 32], radius=6, fill="#CCFBF1")
    d.text((792, yy + 5), "classifier achou", font=F("Medium", 19), fill="#0F766E")
    yy += 50
d.text((W - 210, H - 45), "rogerio.eti.br", font=F("Medium", 20), fill="#64748B")
im.save(AQUI / "results" / "capa.webp", "WEBP", quality=90)
