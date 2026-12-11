"""Dica de dominio sobre Encounter.status: muda o acerto de um modelo local?

Pra cada caso (dados/casos.jsonl), o modelo recebe o prontuario FHIR R4 inteiro
(a busca ja foi feita: so a interpretacao e testada) e responde SIM, NAO ou
FALTA_EVIDENCIA. Duas condicoes, mesmo prompt, so muda uma linha:
  sem_dica: nada sobre status
  com_dica: "uma consulta realizada (concluida) e um Encounter com status 'finished'"

Uso: python3 demo.py [--modelos Qwen/Qwen2.5-0.5B-Instruct ...] [--limite N]
Grava results/resultado.json, results/respostas.csv e results/saida.txt.
"""
import argparse
import csv
import json
import platform
import time
from collections import Counter, defaultdict
from pathlib import Path

import torch
from fhir.resources.R4B.encounter import Encounter
from transformers import AutoModelForCausalLM, AutoTokenizer

AQUI = Path(__file__).parent
RES = AQUI / "results"
MODELOS = ["Qwen/Qwen2.5-0.5B-Instruct", "Qwen/Qwen2.5-1.5B-Instruct"]
ROTULOS = ("SIM", "NAO", "FALTA_EVIDENCIA")

SISTEMA = (
    "Voce e um agente que responde perguntas sobre o prontuario de um paciente "
    "a partir de recursos FHIR R4. Responda com uma unica palavra: SIM, NAO ou "
    "FALTA_EVIDENCIA. Use FALTA_EVIDENCIA quando os registros nao permitem "
    "afirmar nem negar."
)
DICA = (
    " Dica de dominio: no FHIR, uma consulta realizada (concluida) e um "
    "Encounter com status 'finished'."
)


def prompt(caso, com_dica):
    sistema = SISTEMA + (DICA if com_dica else "")
    recursos = "\n".join(json.dumps(r, ensure_ascii=False)
                         for r in [caso["patient"], *caso["encounters"]])
    usuario = (f"Recursos FHIR do paciente:\n{recursos}\n\n"
               f"Pergunta: {caso['nome']} realizou a consulta de "
               f"{caso['especialidade']}? Responda SIM, NAO ou FALTA_EVIDENCIA.")
    return [{"role": "system", "content": sistema},
            {"role": "user", "content": usuario}]


def normaliza(texto):
    t = texto.strip().upper().replace("Ã", "A").lstrip("*`'\" ")
    if t.startswith("FALTA"):
        return "FALTA_EVIDENCIA"
    if t.startswith("SIM"):
        return "SIM"
    if t.startswith("NAO") or t.startswith("NÃO"):
        return "NAO"
    return "INVALIDA"


def carrega_casos(limite=None):
    casos = [json.loads(l) for l in (AQUI / "dados" / "casos.jsonl").open(encoding="utf-8")]
    for c in casos:  # todo Encounter tem que ser FHIR R4 valido
        for e in c["encounters"]:
            Encounter.model_validate(e)
    return casos[:limite] if limite else casos


def roda_modelo(nome, casos):
    tok = AutoTokenizer.from_pretrained(nome)
    modelo = AutoModelForCausalLM.from_pretrained(nome, dtype=torch.float32)
    modelo.eval()
    linhas = []
    t0 = time.perf_counter()
    for caso in casos:
        for com_dica in (False, True):
            ids = tok.apply_chat_template(prompt(caso, com_dica), add_generation_prompt=True,
                                          return_tensors="pt", return_dict=True)
            with torch.no_grad():
                out = modelo.generate(**ids, max_new_tokens=8, do_sample=False)
            texto = tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)
            resposta = normaliza(texto)
            linhas.append({
                "modelo": nome, "caso": caso["caso"], "paciente": caso["paciente"],
                "variante": caso["variante"], "rotulo": caso["rotulo"],
                "condicao": "com_dica" if com_dica else "sem_dica",
                "resposta": resposta, "texto": texto.strip(),
                "acertou": resposta == caso["rotulo"],
                "tokens_prompt": int(ids["input_ids"].shape[1]),
            })
    return linhas, time.perf_counter() - t0


def resume(linhas):
    r = {}
    for cond in ("sem_dica", "com_dica"):
        ls = [l for l in linhas if l["condicao"] == cond]
        por_var = defaultdict(lambda: [0, 0])
        for l in ls:
            por_var[l["variante"]][0] += l["acertou"]
            por_var[l["variante"]][1] += 1
        falta = [l for l in ls if l["rotulo"] == "FALTA_EVIDENCIA"]
        r[cond] = {
            "acertos": sum(l["acertou"] for l in ls), "n": len(ls),
            "por_variante": {k: {"acertos": v[0], "n": v[1]} for k, v in por_var.items()},
            "falta_evidencia_acertos": sum(l["acertou"] for l in falta),
            "falta_evidencia_n": len(falta),
            "respostas": dict(Counter(l["resposta"] for l in ls)),
        }
    sem = {l["caso"]: l["acertou"] for l in linhas if l["condicao"] == "sem_dica"}
    com = {l["caso"]: l["acertou"] for l in linhas if l["condicao"] == "com_dica"}
    r["viraram_certo"] = sum(1 for k in sem if not sem[k] and com[k])
    r["viraram_errado"] = sum(1 for k in sem if sem[k] and not com[k])
    return r


def pct(a, n):
    return f"{100 * a / n:.1f}%".replace(".", ",")


def tabela(resumos):
    out = ["| modelo | condição | acerto geral | finished (SIM) | cancelled (NAO) | unknown (FALTA) | ausente (FALTA) | FALTA_EVIDENCIA |",
           "|---|---|---:|---:|---:|---:|---:|---:|"]
    for nome, r in resumos.items():
        for cond in ("sem_dica", "com_dica"):
            c = r[cond]
            pv = c["por_variante"]
            cel = [f"{pv[v]['acertos']}/{pv[v]['n']}" for v in ("finished", "cancelled", "unknown", "ausente")]
            out.append(f"| {nome.split('/')[-1]} | {cond.replace('_', ' ')} | {c['acertos']}/{c['n']} ({pct(c['acertos'], c['n'])}) | "
                       + " | ".join(cel)
                       + f" | {c['falta_evidencia_acertos']}/{c['falta_evidencia_n']} ({pct(c['falta_evidencia_acertos'], c['falta_evidencia_n'])}) |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", nargs="+", default=MODELOS)
    ap.add_argument("--limite", type=int)
    a = ap.parse_args()
    torch.manual_seed(0)
    casos = carrega_casos(a.limite)
    RES.mkdir(exist_ok=True)
    todas, resumos, tempos = [], {}, {}
    for nome in a.modelos:
        linhas, seg = roda_modelo(nome, casos)
        todas += linhas
        resumos[nome] = resume(linhas)
        tempos[nome] = round(seg, 1)
        print(f"{nome}: {len(linhas)} respostas em {seg:.1f} s", flush=True)
    with (RES / "respostas.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(todas[0]))
        w.writeheader()
        w.writerows(todas)
    meta = {"casos": len(casos), "modelos": a.modelos, "tempo_s": tempos,
            "torch": torch.__version__, "python": platform.python_version(),
            "cpu_threads": torch.get_num_threads(), "decodificacao": "greedy, max_new_tokens=8",
            "dica": DICA.strip(), "sistema": SISTEMA}
    (RES / "resultado.json").write_text(json.dumps({"meta": meta, "resumos": resumos},
                                                   ensure_ascii=False, indent=2), encoding="utf-8")
    txt = [tabela(resumos), ""]
    for nome, r in resumos.items():
        txt.append(f"{nome}: com a dica, {r['viraram_certo']} casos viraram certo e "
                   f"{r['viraram_errado']} viraram errado. Respostas sem dica {r['sem_dica']['respostas']}, "
                   f"com dica {r['com_dica']['respostas']}. Tempo {tempos[nome]} s.")
    (RES / "saida.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
