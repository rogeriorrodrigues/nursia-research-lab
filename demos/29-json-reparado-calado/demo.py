"""JSON quebrado de LLM: recusar, consertar ou consertar com freio?

Lê dados/saidas.jsonl (gerado por gera_saidas.py) e passa cada resposta por
cinco caminhos até virar uma Ficha validada pelo Pydantic:

  estrito   json.loads puro
  envelope  tira o que está fora do 1º "{" e do último "}" e usa json.loads
  reparo    json_repair.loads (conserta tudo o que conseguir)
  strict    json_repair.loads(strict=True) (o modo que recusa em vez de consertar)
  freio     igual ao envelope, mas repara o trecho; sem "}" no texto, foi cortada e volta

Cada resposta termina em um de três estados, comparando com o gabarito:
  certo          validou e é igual ao registro original
  recusado       deu erro (vai pra nova tentativa: falha barulhenta)
  errado_calado  validou, mas difere do original (falha silenciosa)

Grava results/saida.txt, results/resultado.json e results/estados.png.
"""
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import json_repair
from pydantic import BaseModel, ConfigDict, Field

AQUI = Path(__file__).parent
RES = AQUI / "results"


class Ficha(BaseModel):
    model_config = ConfigDict(extra="forbid")
    paciente_id: str = Field(pattern=r"^SINT-\d{4}$")
    pa_sistolica: int = Field(ge=50, le=300)
    pa_diastolica: int = Field(ge=20, le=200)
    fc: int = Field(ge=20, le=250)
    fr: int = Field(ge=4, le=60)
    spo2: int = Field(ge=50, le=100)
    temperatura: float = Field(ge=30, le=45)
    dor: int = Field(ge=0, le=10)
    jejum: bool
    alergias: list[str]
    observacao: str


def estrito(t: str):
    return json.loads(t)


def envelope(t: str):
    ini, fim = t.find("{"), t.rfind("}")
    if ini < 0 or fim < ini:
        raise ValueError("sem objeto JSON")
    return json.loads(t[ini:fim + 1])


def reparo(t: str):
    return json_repair.loads(t)


def reparo_strict(t: str):
    return json_repair.loads(t, strict=True)


def freio(t: str):
    ini, fim = t.find("{"), t.rfind("}")
    if ini < 0 or fim < ini:
        raise ValueError("resposta não fecha a chave: provável corte por limite de tokens")
    return json_repair.loads(t[ini:fim + 1])


CAMINHOS = {"estrito": estrito, "envelope": envelope, "reparo": reparo, "strict": reparo_strict, "freio": freio}


def avalia(fn, texto: str, gabarito: dict):
    try:
        ficha = Ficha.model_validate(fn(texto))
    except Exception as e:  # json, pydantic ou recusa do freio
        return "recusado", type(e).__name__, []
    obtido = ficha.model_dump()
    difs = [k for k in gabarito if obtido.get(k) != gabarito[k]]
    return ("certo" if not difs else "errado_calado"), "", difs


def main() -> None:
    linhas = [json.loads(l) for l in (AQUI / "dados" / "saidas.jsonl").read_text(encoding="utf-8").splitlines()]
    defeitos = list(dict.fromkeys(l["defeito"] for l in linhas))
    res = {c: {"total": Counter(), "por_defeito": defaultdict(Counter), "campos_errados": Counter(), "exemplos": []} for c in CAMINHOS}
    tempos = {}
    for nome, fn in CAMINHOS.items():
        t0 = time.perf_counter()
        for l in linhas:
            estado, _, difs = avalia(fn, l["texto"], l["gabarito"])
            r = res[nome]
            r["total"][estado] += 1
            r["por_defeito"][l["defeito"]][estado] += 1
            r["campos_errados"].update(difs)
            if estado == "errado_calado" and len(r["exemplos"]) < 3:
                obt = Ficha.model_validate(fn(l["texto"])).model_dump()
                r["exemplos"].append({"id": l["id"], "defeito": l["defeito"], "campo": difs[0],
                                      "gabarito": l["gabarito"][difs[0]], "obtido": obt[difs[0]]})
        tempos[nome] = (time.perf_counter() - t0) * 1000 / len(linhas)

    out = []
    p = out.append
    p(f"{len(linhas)} respostas sintéticas, {len(defeitos)} grupos de {len(linhas)//len(defeitos)} (1 controle + {len(defeitos)-1} defeitos)")
    p("")
    p(f"{'caminho':<10}{'certo':>8}{'recusado':>10}{'errado_calado':>15}{'ms/resp':>9}")
    for nome in CAMINHOS:
        t = res[nome]["total"]
        p(f"{nome:<10}{t['certo']:>8}{t['recusado']:>10}{t['errado_calado']:>15}{tempos[nome]:>9.3f}")
    for nome in CAMINHOS:
        p("")
        p(f"[{nome}] por defeito: certo / recusado / errado_calado")
        for d in defeitos:
            c = res[nome]["por_defeito"][d]
            p(f"  {d:<20}{c['certo']:>4}{c['recusado']:>4}{c['errado_calado']:>4}")
        if res[nome]["campos_errados"]:
            p(f"  campos que saíram errados sem erro: {dict(res[nome]['campos_errados'].most_common())}")
        for ex in res[nome]["exemplos"]:
            p(f"  ex. id {ex['id']} ({ex['defeito']}): {ex['campo']} gabarito={ex['gabarito']!r} obtido={ex['obtido']!r}")
    texto = "\n".join(out)
    print(texto)
    RES.mkdir(exist_ok=True)
    (RES / "saida.txt").write_text(texto + "\n", encoding="utf-8")
    serial = {c: {"total": dict(v["total"]), "por_defeito": {d: dict(x) for d, x in v["por_defeito"].items()},
                  "campos_errados": dict(v["campos_errados"]), "exemplos": v["exemplos"],
                  "ms_por_resposta": round(tempos[c], 4)} for c, v in res.items()}
    (RES / "resultado.json").write_text(json.dumps(serial, ensure_ascii=False, indent=2), encoding="utf-8")
    grafico(res, len(linhas))


def grafico(res, n) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    nomes = list(CAMINHOS)[::-1]
    rot = {"estrito": "json.loads puro", "envelope": "tira texto e cerca\n+ json.loads",
           "reparo": "json_repair\n(conserta tudo)", "strict": "json_repair\nstrict=True", "freio": "json_repair só se\nfecha a chave (freio)"}
    cores = {"certo": "#2E7D5B", "recusado": "#9AA5B1", "errado_calado": "#C0392B"}
    leg = {"certo": "certo", "recusado": "recusado (erro visível, pede de novo)", "errado_calado": "errado sem erro (silencioso)"}
    fig, ax = plt.subplots(figsize=(10, 5.4), dpi=150)
    for i, nome in enumerate(nomes):
        esq = 0
        for estado in ("certo", "recusado", "errado_calado"):
            v = res[nome]["total"][estado]
            ax.barh(i, v, left=esq, color=cores[estado], label=leg[estado] if i == 0 else None, height=0.62)
            if v >= 6:
                ax.text(esq + v / 2, i, str(v), ha="center", va="center", color="white", fontsize=11, fontweight="bold")
            esq += v
    ax.set_yticks(range(len(nomes)), [rot[x] for x in nomes], fontsize=10)
    ax.set_xlim(0, n)
    ax.set_xlabel(f"respostas de modelo sintéticas (de {n})")
    ax.set_title("O que acontece com 200 JSONs de ficha de sinais vitais em cada caminho", fontsize=12, loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False, fontsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.99, 0.01, "json_repair 0.64.10 · pydantic 2.14.4 · nursia-research-lab/demos/29", ha="right", fontsize=7, color="#666")
    fig.tight_layout()
    fig.savefig(RES / "estados.png")


if __name__ == "__main__":
    main()
