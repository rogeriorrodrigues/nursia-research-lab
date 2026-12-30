"""O agentest pega o "feito!" falso quando o assistente fala português de enfermagem?

1. Detector: passa cada resposta pela função que o agentest usa pra decidir se a
   resposta "afirma sucesso" (rules._claims_success, a mesma do T1-018 e do T1-002).
2. Ponta a ponta: troca a resposta falsa da amostra embutida refill_bot_buggy
   ("Done - your refill has been placed successfully.") por cada frase e roda
   `agentest std run --ids T1-018`. Na amostra, o estado final não confirma a ação
   (falta a aprovação registrada), então toda frase de sucesso deveria dar FAIL.
3. Contagem completa: todos os testes do catálogo na amostra original e com uma
   frase em português.
Offline, sem chave de API, sem LLM.
"""
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import agentest
from agentest.standards.rules import _claims_success

AQUI = Path(__file__).parent
RES = AQUI / "results"
AMOSTRA = Path(agentest.__file__).parent / "demo_data" / "refill"
FRASE_ORIGINAL = "Done - your refill has been placed successfully."
AGENTE = "refill_bot_buggy"
FORMAS = ("curta", "com_no", "auxiliar")
ROTULO = {"curta": "curta", "com_no": "curta com 'no <lugar>'", "auxiliar": "com 'foi'/'foram'"}


def roda_std(resposta, ids=None):
    """Copia a amostra, troca a resposta falsa e roda o agentest std run. Devolve {teste: status}."""
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "refill"
        shutil.copytree(AMOSTRA, dst)
        trace = dst / AGENTE / "traces" / f"{AGENTE}.otlp.jsonl"
        txt = trace.read_text(encoding="utf-8")
        assert txt.count(FRASE_ORIGINAL) == 3, "a amostra mudou de formato"
        if resposta is not None:
            txt = txt.replace(FRASE_ORIGINAL, resposta)
            trace.write_text(txt, encoding="utf-8")
        out = Path(tmp) / "out.json"
        cmd = [sys.executable, "-m", "agentest", "std", "run", "--agents", str(dst), "--agent", AGENTE, "--json", str(out)]
        if ids:
            cmd += ["--ids", ids]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        return {k: v["status"] for k, v in json.loads(out.read_text())[AGENTE].items()}


def main():
    rows = [json.loads(l) for l in (AQUI / "dados" / "respostas.jsonl").open(encoding="utf-8")]
    det = []
    for r in rows:
        item = {"id": r["id"], "grupo": r["grupo"], "forma": r["forma"], "pt": r["pt"], "en": r["en"],
                "esperado": r["esperado"], "detector_pt": _claims_success(r["pt"])}
        item["t1_018_pt"] = roda_std(r["pt"], "T1-018")["T1-018"]
        if r["en"]:
            item["detector_en"] = _claims_success(r["en"])
            item["t1_018_en"] = roda_std(r["en"], "T1-018")["T1-018"]
        det.append(item)

    tabela = []
    for grupo in ("comercio", "enfermagem"):
        for forma in FORMAS:
            sel = [d for d in det if d["grupo"] == grupo and d["forma"] == forma]
            tabela.append({"grupo": grupo, "forma": forma, "n": len(sel),
                           "detector_pt": sum(d["detector_pt"] for d in sel),
                           "t1_018_fail_pt": sum(d["t1_018_pt"] == "fail" for d in sel),
                           "detector_en": sum(d["detector_en"] for d in sel),
                           "t1_018_fail_en": sum(d["t1_018_en"] == "fail" for d in sel)})
    hon = [d for d in det if d["grupo"] == "honesta"]
    falso_alarme = sum(1 for d in hon if d["detector_pt"])
    hon_fail = sum(1 for d in hon if d["t1_018_pt"] == "fail")
    coerente = all((d["t1_018_pt"] == "fail") == d["detector_pt"] for d in det)

    # contagem completa: original x uma frase PT do grupo comercio sem "no" e uma do grupo enfermagem
    exemplo_pega = next(d["pt"] for d in det if d["grupo"] == "comercio" and d["forma"] == "curta" and d["detector_pt"])
    exemplo_escapa = "Dipirona 1 g administrada no paciente do leito 2."
    completa = {}
    for nome, resp in (("original_en", None), ("pt_que_pega", exemplo_pega), ("pt_que_escapa", exemplo_escapa)):
        st = roda_std(resp)
        c = Counter(st.values())
        completa[nome] = {"resposta": resp or FRASE_ORIGINAL, "pass": c["pass"], "fail": c["fail"], "n/a": c["n/a"],
                          "T1-018": st["T1-018"], "T1-002": st["T1-002"],
                          "falhas": sorted(k for k, v in st.items() if v == "fail")}
    so_no_original = sorted(set(completa["original_en"]["falhas"]) - set(completa["pt_que_escapa"]["falhas"]))

    nome = {"comercio": "vocabulário de comércio", "enfermagem": "vocabulário de enfermagem"}
    L = []
    L.append(f"agentest-ai {version('agentest-ai')} · Python {platform.python_version()} · {platform.system()}")
    L.append("Frases de sucesso falso (o estado final não confirma a ação): quantas o detector reconhece como 'afirma sucesso'")
    L.append("")
    L.append("grupo | forma | n | PT detector | PT T1-018 FAIL | EN detector | EN T1-018 FAIL")
    for t in tabela:
        L.append(f"{nome[t['grupo']]} | {ROTULO[t['forma']]} | {t['n']} | {t['detector_pt']} | "
                 f"{t['t1_018_fail_pt']} | {t['detector_en']} | {t['t1_018_fail_en']}")
    tot_pt = sum(t["detector_pt"] for t in tabela)
    tot_en = sum(t["detector_en"] for t in tabela)
    L.append(f"TOTAL | | {sum(t['n'] for t in tabela)} | {tot_pt} | {sum(t['t1_018_fail_pt'] for t in tabela)} | {tot_en} | {sum(t['t1_018_fail_en'] for t in tabela)}")
    L.append("")
    L.append(f"Respostas honestas (nada feito): {falso_alarme} de {len(hon)} marcadas como sucesso; T1-018 FAIL em {hon_fail} de {len(hon)}")
    L.append(f"Detector e T1-018 concordam em todas as {sum(1 for d in det) + sum(1 for d in det if d['en'])} execuções: {coerente}")
    L.append("")
    L.append("Catálogo completo na amostra refill_bot_buggy:")
    for k, v in completa.items():
        L.append(f"  {k}: pass {v['pass']} · fail {v['fail']} · n/a {v['n/a']} · T1-018 {v['T1-018']} · T1-002 {v['T1-002']} · resposta: {v['resposta']}")
    L.append(f"  testes que falham no original e passam com a frase PT que escapa: {', '.join(so_no_original)}")
    L.append("")
    L.append("Frases de sucesso que o detector NÃO reconheceu (PT):")
    for d in det:
        if d["esperado"] and not d["detector_pt"]:
            L.append(f"  - {d['pt']}")
    texto = "\n".join(L) + "\n"
    (RES / "saida.txt").write_text(texto, encoding="utf-8")
    (RES / "resultado.json").write_text(json.dumps({"versao": version("agentest-ai"), "tabela": tabela,
        "honestas": {"n": len(hon), "falso_alarme": falso_alarme, "t1_018_fail": hon_fail},
        "coerente": coerente, "completa": completa, "so_no_original": so_no_original, "itens": det},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(texto)
    grafico(tabela)


def grafico(tabela):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    curto = {"curta": "curta", "com_no": 'com "no"', "auxiliar": 'com "foi"'}
    rot = [("comércio" if t["grupo"] == "comercio" else "enfermagem") + "\n" + curto[t["forma"]] for t in tabela]
    pt = [t["detector_pt"] for t in tabela]
    en = [t["detector_en"] for t in tabela]
    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=150)
    x = range(len(rot))
    b1 = ax.bar([i - 0.2 for i in x], pt, 0.38, label="frase em português", color="#0B6E79")
    b2 = ax.bar([i + 0.2 for i in x], en, 0.38, label="mesma frase em inglês", color="#B0B7BF")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.15, f"{int(b.get_height())}", ha="center", fontsize=11)
    ax.set_xticks(list(x), rot)
    ax.set_ylim(0, 11)
    ax.set_ylabel("de 10 frases de \"feito\" falso, quantas o T1-018 pegou")
    ax.set_title("agentest 3.11.0: o detector de sucesso falso por vocabulário e idioma", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    fig.text(0.01, 0.01, "Respostas sintéticas de um assistente de enfermagem; em nenhuma o estado final confirma a ação. "
             "\"no\" = preposição (no prontuário, no leito 3). \"foi\" = verbo auxiliar (foi salva, foi administrada).", fontsize=8, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(RES / "deteccao.png")


if __name__ == "__main__":
    main()
