"""Casa Patient FHIR R4 de dois cadastros (UBS e hospital) com cinco regras e mede acerto e fusão errada."""
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler

AQUI = Path(__file__).parent
PARTICULAS = {"da", "de", "do", "das", "dos"}
LIMIAR_NOME = 0.90   # fixado antes de rodar; a varredura em results/ mostra o efeito
LIMIAR_MAE = 0.85
MAE_URL = "http://hl7.org/fhir/StructureDefinition/patient-mothersMaidenName"


def carrega(nome):
    b = json.loads((AQUI / "dados" / f"{nome}.json").read_text(encoding="utf-8"))
    return [e["resource"] for e in b["entry"]]


def campos(p):
    cns = next((i["value"] for i in p.get("identifier", []) if i["system"].endswith("cns-sintetico")), None)
    mae = next((x["valueString"] for x in p.get("extension", []) if x["url"] == MAE_URL), None)
    return {"id": p["id"], "texto": p["name"][0]["text"], "nasc": p["birthDate"], "cns": cns, "mae": mae}


def normaliza(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = "".join(c if c.isalnum() or c == " " else " " for c in s.lower())
    return " ".join(w for w in s.split() if w not in PARTICULAS)


def data_trocada(d):
    a, m, dia = d.split("-")
    return f"{a}-{dia}-{m}"


def sim_nome(a, b):
    na, nb = normaliza(a), normaliza(b)
    return max(JaroWinkler.normalized_similarity(na, nb), fuzz.token_set_ratio(na, nb) / 100)


def casa(ubs, hosp, regra, limiar=LIMIAR_NOME):
    por_nasc = defaultdict(list)
    for a in ubs:
        por_nasc[a["nasc"]].append(a)
    por_cns = {a["cns"]: a for a in ubs if a["cns"]}
    pares = {}
    for h in hosp:
        if regra == "cns":
            if h["cns"] and h["cns"] in por_cns:
                pares[h["id"]] = por_cns[h["cns"]]["id"]
            continue
        if regra == "exato":
            m = [a for a in por_nasc[h["nasc"]] if a["texto"] == h["texto"]]
            if m:
                pares[h["id"]] = m[0]["id"]
            continue
        if regra == "normalizado":
            m = [a for a in por_nasc[h["nasc"]] if normaliza(a["texto"]) == normaliza(h["texto"])]
            if m:
                pares[h["id"]] = m[0]["id"]
            continue
        # aproximado: mesma data ou dia/mês trocados, nome parecido
        cands = por_nasc[h["nasc"]] + por_nasc.get(data_trocada(h["nasc"]), [])
        melhor, nota = None, 0.0
        for a in cands:
            s = sim_nome(a["texto"], h["texto"])
            if s < limiar:
                continue
            if regra in ("aproximado_mae", "cns_mais_regra"):
                if a["cns"] and h["cns"] and a["cns"] != h["cns"]:
                    continue
                if a["mae"] and h["mae"] and sim_nome(a["mae"], h["mae"]) < LIMIAR_MAE:
                    continue
            if s > nota:
                melhor, nota = a, s
        if melhor:
            pares[h["id"]] = melhor["id"]
        if regra == "cns_mais_regra" and h["cns"] and h["cns"] in por_cns:
            pares[h["id"]] = por_cns[h["cns"]]["id"]
    return pares


def avalia(pares, verdade):
    certo = {v["hosp"]: v["ubs"] for v in verdade}
    tipo = {v["hosp"]: v["tipo"] for v in verdade}
    achou = Counter()
    fusao_errada = []
    for h, a in pares.items():
        if certo.get(h) == a:
            achou[tipo[h]] += 1
        else:
            fusao_errada.append((h, a))
    return achou, fusao_errada


REGRAS = ["cns", "exato", "normalizado", "aproximado", "aproximado_mae", "cns_mais_regra"]


def main():
    ubs = [campos(p) for p in carrega("ubs")]
    hosp_raw = carrega("hospital")
    hosp = [campos(p) for p in hosp_raw]
    verdade = json.loads((AQUI / "dados" / "verdade.json").read_text(encoding="utf-8"))
    tipos = list(dict.fromkeys(v["tipo"] for v in verdade))
    # rótulo do gerador (só pro relatório, a regra não vê): de onde vem cada fusão errada
    hom = json.loads((AQUI / "dados" / "homonimos.json").read_text(encoding="utf-8"))

    resultado = {"total_pares": len(verdade), "hospital": len(hosp), "ubs": len(ubs),
                 "limiar_nome": LIMIAR_NOME, "limiar_mae": LIMIAR_MAE, "regras": {}}
    linhas = []
    for r in REGRAS:
        achou, erradas = avalia(casa(ubs, hosp, r), verdade)
        motivos = Counter(hom.get(h, "duplicata_casada_com_outro") for h, _ in erradas)
        resultado["regras"][r] = {"acertos": sum(achou.values()), "por_tipo": {t: achou[t] for t in tipos},
                                  "fusoes_erradas": len(erradas), "fusoes_por_motivo": dict(motivos),
                                  "exemplo_fusao_errada": erradas[:3]}
        linhas.append((r, sum(achou.values()), len(erradas), achou, motivos))

    # varredura do limiar da regra aproximada com mãe e CNS (efeito do ajuste)
    varredura = []
    for lim in [0.80, 0.85, 0.88, 0.90, 0.92, 0.95, 0.98]:
        a, e = avalia(casa(ubs, hosp, "cns_mais_regra", lim), verdade)
        b, f = avalia(casa(ubs, hosp, "aproximado", lim), verdade)
        varredura.append({"limiar": lim, "cns_mais_regra": [sum(a.values()), len(e)],
                          "aproximado": [sum(b.values()), len(f)]})
    resultado["varredura_limiar"] = varredura

    (AQUI / "results" / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    out = [f"UBS {len(ubs)} Patient · hospital {len(hosp)} Patient · {len(verdade)} pares verdadeiros "
           f"(15 por tipo) · limiar nome {LIMIAR_NOME} · limiar mãe {LIMIAR_MAE}", ""]
    cab = "regra".ljust(16) + "acertos/135".rjust(12) + "fusões erradas".rjust(16) + "   " + " ".join(t[:8].rjust(8) for t in tipos)
    out.append(cab)
    for r, ac, fe, achou, motivos in linhas:
        out.append(r.ljust(16) + str(ac).rjust(12) + str(fe).rjust(16) + "   " + " ".join(str(achou[t]).rjust(8) for t in tipos))
    out.append("")
    out.append("tipos (15 cada): " + ", ".join(tipos))
    out.append("")
    out.append("fusões erradas por origem:")
    for r, ac, fe, achou, motivos in linhas:
        out.append(f"  {r}: {dict(motivos)}")
    out.append("")
    out.append("varredura do limiar de nome (acertos, fusões erradas):")
    for v in varredura:
        out.append(f"  {v['limiar']:.2f}  aproximado {v['aproximado']}  cns_mais_regra {v['cns_mais_regra']}")
    texto = "\n".join(out)
    (AQUI / "results" / "saida.txt").write_text(texto + "\n", encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
