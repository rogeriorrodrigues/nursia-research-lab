"""Desenha results/regras.png a partir de results/resultado.json."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).parent
r = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))
NOMES = {"cns": "Só CNS igual", "exato": "Nome e data exatos", "normalizado": "Nome normalizado + data",
         "aproximado": "Nome aproximado + data", "aproximado_mae": "Aproximado + mãe e CNS como freio",
         "cns_mais_regra": "CNS, senão a regra acima"}
ordem = list(NOMES)[::-1]
ac = [r["regras"][k]["acertos"] for k in ordem]
fe = [r["regras"][k]["fusoes_erradas"] for k in ordem]
total = r["total_pares"]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [3, 1.4]}, sharey=True)
a1.barh([NOMES[k] for k in ordem], ac, color="#2B6CB0")
a1.set_xlim(0, total)
a1.axvline(total, color="#999", lw=1, ls="--")
for y, v in enumerate(ac):
    a1.text(v + 1.5, y, f"{v} de {total}", va="center", fontsize=10)
a1.set_title(f"Duplicatas achadas (de {total})", fontsize=12, loc="left")
a2.barh([NOMES[k] for k in ordem], fe, color="#C53030")
a2.set_xlim(0, 12)
for y, v in enumerate(fe):
    a2.text(v + 0.3, y, str(v), va="center", fontsize=10)
a2.set_title("Fusões erradas (2 pessoas viram 1)", fontsize=12, loc="left")
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
fig.suptitle(f"UBS ({r['ubs']} Patient) × hospital ({r['hospital']} Patient), dado sintético, FHIR R4",
             fontsize=13, x=0.01, ha="left")
fig.text(0.01, 0.01, "nursia-research-lab · demos/32-paciente-duplicado-fhir · rogerio.eti.br", fontsize=8, color="#666")
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
fig.savefig(AQUI / "results" / "regras.png", dpi=110)
print("results/regras.png")
