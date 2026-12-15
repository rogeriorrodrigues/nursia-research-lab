"""Imagem explicativa: como o texto vira token (em cima) e quanto o PT paga a mais (embaixo)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).parent
res = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))

fig = plt.figure(figsize=(12, 7.6), dpi=110)
gs = fig.add_gridspec(2, 1, height_ratios=[1, 1.5], hspace=0.45)

# 1) pedaços
ax = fig.add_subplot(gs[0])
ax.set_axis_off()
ax.set_xlim(0, 100); ax.set_ylim(0, 4.2)
ax.set_title("Como o tokenizador corta o mesmo termo (cl100k_base)", loc="left", fontsize=13, weight="bold")
cores = {"pt": "#F4C7A1", "en": "#A9CCE3"}
for linha, (txt, lado) in enumerate([("saturação de oxigênio", "pt"), ("oxygen saturation", "en")]):
    y = 3 - linha * 1.8
    pecas = res["pedacos"]["cl100k_base"][txt]
    ax.text(0, y + 0.35, f"{txt!r}", fontsize=11, va="center")
    x = 30
    for p in pecas:
        larg = max(4, len(p) * 1.9)
        ax.add_patch(plt.Rectangle((x, y), larg, 0.7, facecolor=cores[lado], edgecolor="#333", lw=0.8))
        ax.text(x + larg / 2, y + 0.35, p.replace(" ", "·"), ha="center", va="center", fontsize=10, family="monospace")
        x += larg + 0.8
    ax.text(x + 1.5, y + 0.35, f"= {len(pecas)} tokens", fontsize=11, va="center", weight="bold")
ax.text(0, -0.3, "· = espaço. Palavra comum no treino vira 1 pedaço; palavra rara se quebra em vários.",
        fontsize=9.5, color="#555")

# 2) razões PT/EN
ax2 = fig.add_subplot(gs[1])
toks = ["cl100k_base", "o200k_base", "qwen2.5"]
grupos = ["texto livre (prosa + nota)", "estruturado (JSON + SQL)"]
cor = {"texto livre (prosa + nota)": "#C4502A", "estruturado (JSON + SQL)": "#0B6E79"}
largura = 0.36
for k, g in enumerate(grupos):
    vals = [res["totais"][g][t]["razao"] for t in toks]
    xs = [i + (k - 0.5) * largura for i in range(len(toks))]
    barras = ax2.bar(xs, vals, largura, label=g, color=cor[g])
    for b, t in zip(barras, toks):
        tt = res["totais"][g][t]
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01,
                 f"{tt['razao']:.2f}x\n{tt['pt']}/{tt['en']}", ha="center", va="bottom", fontsize=9.5)
ax2.axhline(1.0, color="#333", lw=0.8, ls="--")
ax2.set_xticks(range(len(toks)), toks)
ax2.set_ylim(0.9, 1.62)
ax2.set_ylabel("tokens PT ÷ tokens EN")
ax2.set_title("Mesmo conteúdo, PT-BR contra EN: quanto o português paga a mais", loc="left", fontsize=13, weight="bold")
ax2.legend(frameon=False, loc="upper center", ncol=2)
ax2.spines[["top", "right"]].set_visible(False)
v = res["versoes"]
fig.text(0.01, 0.01, f"6 pares sintéticos · tiktoken {v['tiktoken']} · tokenizers {v['tokenizers']} · "
         "nursia-research-lab/demos/27-tokens-pt-en", fontsize=8.5, color="#666")
fig.savefig(AQUI / "results" / "grafico-tokens-pt-en.png", bbox_inches="tight")
from PIL import Image
Image.open(AQUI / "results" / "grafico-tokens-pt-en.png").save(AQUI / "results" / "grafico-tokens-pt-en.webp", quality=88)
(AQUI / "results" / "grafico-tokens-pt-en.png").unlink()
