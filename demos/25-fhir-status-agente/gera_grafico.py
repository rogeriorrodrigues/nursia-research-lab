"""Grafico do resultado (results/grafico-dica-status.webp), lido de results/resultado.json."""
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

RES = Path(__file__).parent / "results"
r = json.loads((RES / "resultado.json").read_text(encoding="utf-8"))["resumos"]

GRUPOS = [("finished", "finished\n(certo: SIM)"), ("cancelled", "cancelled\n(certo: NAO)"),
          ("unknown", "unknown\n(certo: FALTA_EVID.)"), ("ausente", "sem o Encounter\n(certo: FALTA_EVID.)")]
fig, eixos = plt.subplots(1, len(r), figsize=(12, 5.2), sharey=True)
if len(r) == 1:
    eixos = [eixos]
for ax, (modelo, res) in zip(eixos, r.items()):
    xs = range(len(GRUPOS))
    for desloc, cond, cor, rot in ((-0.2, "sem_dica", "#9AA5B1", "sem a dica"),
                                   (0.2, "com_dica", "#0B6E79", "com a dica de status")):
        vals = [res[cond]["por_variante"][g]["acertos"] for g, _ in GRUPOS]
        barras = ax.bar([x + desloc for x in xs], vals, width=0.38, color=cor, label=rot)
        for b, v in zip(barras, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.4, str(v), ha="center", fontsize=10)
    ax.set_xticks(list(xs), [g[1] for g in GRUPOS], fontsize=9)
    ax.set_title(modelo.split("/")[-1], fontsize=12)
    ax.set_ylim(0, 34)
    ax.spines[["top", "right"]].set_visible(False)
eixos[0].set_ylabel("acertos em 30 pacientes")
fig.legend(*eixos[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.93))
fig.suptitle("Status do Encounter da pergunta x acertos, com e sem a dica \"consulta realizada = finished\"",
             fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.88))
buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=110)
Image.open(buf).save(RES / "grafico-dica-status.webp", "WEBP", quality=90)
print("ok", RES / "grafico-dica-status.webp")
