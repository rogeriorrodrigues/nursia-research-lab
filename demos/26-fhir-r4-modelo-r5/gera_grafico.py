"""Gráfico de results/resultado.json: recursos aceitos por tipo em R4B, R5 padrão e R5 convertido."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).parent
res = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))
tipos = list(res["por_tipo"])
r5 = [res["por_tipo"][t]["r5_ok"] for t in tipos]
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=120)
y = range(len(tipos))
ax.barh(y, [20] * len(tipos), color="#E4E7EB", label="lidos como R4B (20 de 20 em todos)")
ax.barh(y, r5, color="#1F6FB2", label="aceitos pelo import padrão (R5)")
for i, v in enumerate(r5):
    ax.text(v + 0.3 if v < 18 else v - 0.4, i, f"{v}/20", va="center",
            ha="left" if v < 18 else "right", color="#111" if v < 18 else "white", fontsize=10)
ax.set_yticks(list(y), tipos)
ax.invert_yaxis()
ax.set_xlim(0, 20)
ax.set_xlabel("recursos aceitos (de 20 por tipo)")
ax.set_title(f"fhir.resources {res['versoes']['fhir.resources']}: {res['total']} recursos FHIR R4 válidos\n"
             f"o import padrão (R5) recusou {res['r5_recusados']}; depois de um conversor de "
             f"{res['linhas_do_conversor']} linhas, {res['convertidos_aceitos_r5']} passaram", fontsize=12, loc="left")
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.12), ncol=2, frameon=False, fontsize=9)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.text(0.99, 0.01, "dados sintéticos · nursia-research-lab/demos/26", ha="right", fontsize=8, color="#666")
fig.tight_layout()
fig.savefig(AQUI / "results" / "grafico-r4-r5.png")
from PIL import Image
Image.open(AQUI / "results" / "grafico-r4-r5.png").save(AQUI / "results" / "grafico-r4-r5.webp", quality=90)
(AQUI / "results" / "grafico-r4-r5.png").unlink()
print("results/grafico-r4-r5.webp")
