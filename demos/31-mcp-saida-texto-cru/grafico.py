"""Desenha results/fluxo.png a partir de results/resultado.json."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

AQUI = Path(__file__).parent
r = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))
td, tm = r["total"]["devolve_dict"], r["total"]["devolve_modelo"]

fig, ax = plt.subplots(figsize=(12, 5.2), dpi=150)
ax.set_xlim(0, 12); ax.set_ylim(0, 5.2); ax.axis("off")


def caixa(x, y, w, h, txt, cor, fs=10.5, peso="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.12",
                                fc=cor, ec="#333333", lw=1))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, weight=peso, wrap=True)


def seta(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.4, color="#333333"))


ax.text(0.1, 4.95, f"Tool com retorno anotado SinaisVitais · mcp {r['versoes']['mcp']} · 120 leituras sintéticas",
        fontsize=11, weight="bold", va="top")

# linha de cima: devolve dict
caixa(0.2, 2.9, 2.6, 1.3, "função devolve\no dict do monitor", "#F3E3C3")
caixa(4.0, 3.55, 3.4, 0.9, "content (texto)\nJSON do dict cru", "#F6C9C0")
caixa(4.0, 2.55, 3.4, 0.9, "structured_content\nvalidado pelo modelo", "#CFE8D5")
seta(2.8, 3.55, 4.0, 4.0); seta(2.8, 3.55, 4.0, 3.0)
caixa(8.0, 2.55, 3.8, 1.9,
      f"{td['ok']} respostas sem erro\ntexto ≠ estruturado em {td['divergente']}\n"
      f"campo extra (nome, obs.) no texto: {td['extra_no_texto']}\nno estruturado: {td['extra_no_estruturado']}",
      "#FFFFFF", fs=10.5)
seta(7.4, 3.5, 8.0, 3.5)

# linha de baixo: devolve modelo
caixa(0.2, 0.5, 2.6, 1.3, "função valida e\ndevolve SinaisVitais", "#DDE6F3")
caixa(4.0, 0.7, 3.4, 0.9, "content e structured_content\nsaem do mesmo objeto", "#CFE8D5")
seta(2.8, 1.15, 4.0, 1.15)
caixa(8.0, 0.4, 3.8, 1.5,
      f"{tm['ok']} respostas sem erro\ntexto ≠ estruturado em {tm['divergente']}\ncampo extra no texto: {tm['extra_no_texto']}",
      "#FFFFFF", fs=10.5)
seta(7.4, 1.15, 8.0, 1.15)

ax.text(0.2, 2.3, f"Nas duas formas: {td['erro']} de 120 leituras viraram erro genérico (vírgula, °F, SpO2 0, nulo, ausente...).",
        fontsize=9.5, color="#444444")
fig.savefig(AQUI / "results" / "fluxo.png", bbox_inches="tight", facecolor="white")
print("results/fluxo.png")
