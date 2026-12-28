"""Gera dois cadastros sintéticos de Patient FHIR R4 (UBS e hospital) com duplicatas.

Tudo é inventado. Os nomes saem de listas comuns no Brasil; o CNS é uma sequência
de 15 dígitos aleatórios que começa com 7 e não passa pela verificação oficial
(é só um rótulo). Semente fixa: 32.
"""
import json
import random
import unicodedata
from datetime import date, timedelta
from pathlib import Path

SEMENTE = 32
PASTA = Path(__file__).parent / "dados"

FEM = ["Maria", "Ana", "Francisca", "Antônia", "Adriana", "Juliana", "Márcia", "Fernanda",
       "Patrícia", "Aline", "Sônia", "Cecília", "Lúcia", "Inês", "Luíza", "Conceição",
       "Vitória", "Mônica", "Débora", "Simone"]
MASC = ["José", "João", "Antônio", "Francisco", "Luís", "Sebastião", "Marcos", "Paulo",
        "Pedro", "Lucas", "Raimundo", "Benedito", "Sérgio", "Márcio", "André", "Fábio",
        "Thiago", "Vinícius", "Joaquim", "Caetano"]
MEIO_F = ["Aparecida", "Cristina", "Helena", "Regina", "Rosa", "Teresa"]
MEIO_M = ["Eduardo", "Carlos", "Henrique", "Augusto", "Luiz", "Roberto"]
SOBRENOMES = ["da Silva", "dos Santos", "de Oliveira", "de Souza", "Rodrigues", "Ferreira",
              "Alves", "Pereira", "Lima", "Gomes", "Ribeiro", "Carvalho", "Araújo",
              "da Conceição", "de Assunção", "Magalhães", "Gonçalves", "Simões",
              "Brandão", "do Nascimento", "das Neves", "Conceição"]
PARTICULAS = {"da", "de", "do", "das", "dos"}

TIPOS = ["igual", "sem_acento", "sem_particula", "meio_abreviado",
         "sobrenome_de_casada", "digitacao", "dia_mes_trocados", "so_primeiro_e_ultimo",
         "dia_digitado_errado"]
POR_TIPO = 15


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def nova_pessoa(rng, i):
    sexo = rng.choice(["female", "male"])
    primeiro = rng.choice(FEM if sexo == "female" else MASC)
    meio = [rng.choice(MEIO_F if sexo == "female" else MEIO_M)] if rng.random() < 0.8 else []
    sobren = rng.sample(SOBRENOMES, rng.choice([1, 2, 2]))
    nasc = date(1940, 1, 1) + timedelta(days=rng.randrange(0, 365 * 65))
    mae = f"{rng.choice(FEM)} {rng.choice(MEIO_F)} {rng.choice(SOBRENOMES)}"
    cns = "7" + "".join(rng.choice("0123456789") for _ in range(14))
    return {"pessoa": f"P{i:04d}", "sexo": sexo, "given": [primeiro] + meio,
            "family": " ".join(sobren), "nascimento": nasc.isoformat(), "mae": mae, "cns": cns}


def para_fhir(p, ident, sistema, com_cns, com_mae):
    texto = " ".join(p["given"] + [p["family"]])
    r = {"resourceType": "Patient", "id": ident,
         "name": [{"use": "official", "text": texto, "family": p["family"], "given": p["given"]}],
         "gender": p["sexo"], "birthDate": p["nascimento"],
         "meta": {"tag": [{"system": "urn:demo:origem", "code": sistema}]}}
    if com_cns:
        r["identifier"] = [{"system": "urn:demo:cns-sintetico", "value": p["cns"]}]
    if com_mae:
        r["extension"] = [{"url": "http://hl7.org/fhir/StructureDefinition/patient-mothersMaidenName",
                           "valueString": p["mae"]}]
    return r


def aplica(rng, p, tipo):
    q = json.loads(json.dumps(p))
    if tipo == "sem_acento":
        q["given"] = [sem_acento(g) for g in q["given"]]
        q["family"] = sem_acento(q["family"])
        q["mae"] = sem_acento(q["mae"])
    elif tipo == "sem_particula":
        q["family"] = " ".join(w for w in q["family"].split() if w not in PARTICULAS)
    elif tipo == "meio_abreviado":
        q["given"] = [q["given"][0]] + [g[0] + "." for g in q["given"][1:]]
    elif tipo == "sobrenome_de_casada":
        extra = rng.choice([s for s in ["Ferreira", "Teixeira", "Moraes", "Barbosa"] if s not in q["family"]])
        q["family"] = q["family"] + " " + extra
    elif tipo == "digitacao":
        palavra = q["given"][0]
        k = rng.randrange(1, len(palavra) - 1)
        q["given"][0] = palavra[:k] + palavra[k + 1] + palavra[k] + palavra[k + 2:]
    elif tipo == "dia_mes_trocados":
        a, m, d = q["nascimento"].split("-")
        q["nascimento"] = f"{a}-{d}-{m}"
    elif tipo == "dia_digitado_errado":
        a, m, d = q["nascimento"].split("-")
        q["nascimento"] = f"{a}-{m}-{int(d) + 1:02d}"
    elif tipo == "so_primeiro_e_ultimo":
        q["given"] = [q["given"][0]]
        q["family"] = q["family"].split()[-1]
    return q


def elegivel(p, tipo):
    if tipo == "sem_acento":
        return sem_acento(" ".join(p["given"]) + p["family"]) != " ".join(p["given"]) + p["family"]
    if tipo == "sem_particula":
        return any(w in PARTICULAS for w in p["family"].split())
    if tipo == "meio_abreviado":
        return len(p["given"]) > 1
    if tipo == "sobrenome_de_casada":
        return p["sexo"] == "female"
    if tipo == "digitacao":
        w = p["given"][0]
        return len(w) >= 4 and len(set(w[1:-1])) > 1
    if tipo == "dia_mes_trocados":
        _, m, d = p["nascimento"].split("-")
        return int(d) <= 12 and d != m
    if tipo == "dia_digitado_errado":
        return int(p["nascimento"][-2:]) <= 27
    if tipo == "so_primeiro_e_ultimo":
        return len(p["given"]) > 1 or len(p["family"].split()) > 1
    return True


def main():
    rng = random.Random(SEMENTE)
    pessoas = [nova_pessoa(rng, i) for i in range(1, 401)]
    ubs = pessoas[:200]
    ubs_cns = {p["pessoa"]: rng.random() < 0.7 for p in ubs}

    hosp, verdade, usados = [], [], set()
    for tipo in TIPOS:
        cands = [p for p in ubs if p["pessoa"] not in usados and elegivel(p, tipo)]
        for p in rng.sample(cands, POR_TIPO):
            usados.add(p["pessoa"])
            q = aplica(rng, p, tipo)
            hosp.append((q, tipo))
            verdade.append({"ubs": "ubs-" + p["pessoa"], "hosp": "hosp-" + p["pessoa"], "tipo": tipo})

    # 60 pessoas que só existem no hospital
    for p in pessoas[200:260]:
        hosp.append((p, "so_no_hospital"))
    # 20 homônimos: mesmo nome de alguém da UBS, outra data, outra mãe, outro CNS
    # 10 homônimos com a mesma data de nascimento (o caso difícil)
    alvos = rng.sample([p for p in ubs if p["pessoa"] not in usados], 30)
    for j, (alvo, base) in enumerate(zip(alvos, pessoas[260:290])):
        h = dict(base)
        h["given"], h["family"], h["sexo"] = list(alvo["given"]), alvo["family"], alvo["sexo"]
        h["pessoa"] = base["pessoa"]
        if j < 10:
            h["nascimento"] = alvo["nascimento"]
            hosp.append((h, "homonimo_mesma_data"))
        else:
            hosp.append((h, "homonimo"))

    ubs_fhir = [para_fhir(p, "ubs-" + p["pessoa"], "ubs", ubs_cns[p["pessoa"]], True) for p in ubs]
    hosp_fhir = []
    for q, tipo in hosp:
        com_cns = rng.random() < 0.5
        com_mae = rng.random() < 0.8
        r = para_fhir(q, "hosp-" + q["pessoa"], "hospital", com_cns, com_mae)
        hosp_fhir.append(r)
    rng.shuffle(hosp_fhir)

    PASTA.mkdir(exist_ok=True)
    for nome, recursos in [("ubs", ubs_fhir), ("hospital", hosp_fhir)]:
        bundle = {"resourceType": "Bundle", "type": "collection",
                  "entry": [{"resource": r} for r in recursos]}
        (PASTA / f"{nome}.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=1), encoding="utf-8")
    rotulo = {"hosp-" + q["pessoa"]: t for q, t in hosp if t in ("so_no_hospital", "homonimo", "homonimo_mesma_data")}
    (PASTA / "homonimos.json").write_text(json.dumps(rotulo, ensure_ascii=False, indent=1), encoding="utf-8")
    (PASTA / "verdade.json").write_text(json.dumps(verdade, ensure_ascii=False, indent=1), encoding="utf-8")
    tipos_extra = {"so_no_hospital": 60, "homonimo": 20, "homonimo_mesma_data": 10}
    print(f"UBS: {len(ubs_fhir)} Patient · hospital: {len(hosp_fhir)} Patient · "
          f"pares verdadeiros: {len(verdade)} ({POR_TIPO} por tipo, {len(TIPOS)} tipos) · "
          f"sem par: {tipos_extra}")


if __name__ == "__main__":
    main()
