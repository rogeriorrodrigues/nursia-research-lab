"""Leituras extras de results/respostas.csv, gravadas em results/analise.txt."""
import csv
from collections import Counter
from pathlib import Path

RES = Path(__file__).parent / "results"
linhas = list(csv.DictReader((RES / "respostas.csv").open(encoding="utf-8")))
out = []
for modelo in sorted({l["modelo"] for l in linhas}):
    for cond in ("sem_dica", "com_dica"):
        ls = [l for l in linhas if l["modelo"] == modelo and l["condicao"] == cond]
        r = {(l["paciente"], l["variante"]): l["resposta"] for l in ls}
        pacs = sorted({l["paciente"] for l in ls})
        iguais = sum(r[(p, "cancelled")] == r[(p, "unknown")] for p in pacs)
        sim_sem_evid = sum(r[(p, "unknown")] == "SIM" for p in pacs)
        out.append(f"{modelo} {cond}: cancelled e unknown com a mesma resposta em {iguais}/{len(pacs)} pacientes; "
                   f"'SIM' com status unknown em {sim_sem_evid}/{len(pacs)}; respostas {dict(Counter(l['resposta'] for l in ls))}")
for modelo in sorted({l["modelo"] for l in linhas}):
    sem = {l["caso"]: l["resposta"] for l in linhas if l["modelo"] == modelo and l["condicao"] == "sem_dica"}
    com = {l["caso"]: l["resposta"] for l in linhas if l["modelo"] == modelo and l["condicao"] == "com_dica"}
    mud = sorted(f"{k}: {sem[k]}->{com[k]}" for k in sem if sem[k] != com[k])
    out.append(f"{modelo}: a dica mudou {len(mud)}/{len(sem)} respostas {mud}")
(RES / "analise.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
