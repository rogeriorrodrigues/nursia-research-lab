"""Gera um Bundle FHIR R4 100% sintético: 20 pacientes, observações e condições.

Nome fictício óbvio (sobrenome "Sintetico"), CPF e CNS válidos por algoritmo
e marcados como sintéticos, telefone com DDD 00, endereço "Rua Ficticia".
Semente fixa: a mesma execução gera o mesmo arquivo.
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

SEMENTE = 21
HOJE = date(2026, 12, 1)  # data de referência fixa, a mesma do servidor
SAIDA = Path(__file__).parent / "dados" / "bundle.json"

NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fabio", "Gina", "Hugo", "Iara", "Joao",
         "Katia", "Luis", "Marta", "Nelson", "Olga", "Paulo", "Rita", "Sergio", "Tania", "Vitor"]

# LOINC, texto, unidade UCUM, faixa
OBS = [
    ("1558-6", "Glicose em jejum", "mg/dL", (78, 190)),
    ("4548-4", "Hemoglobina A1c", "%", (5.0, 9.8)),
    ("8480-6", "Pressão arterial sistólica", "mm[Hg]", (102, 168)),
    ("29463-7", "Peso corporal", "kg", (48, 112)),
]
# SNOMED CT, texto
COND = [
    ("44054006", "Diabetes mellitus tipo 2"),
    ("38341003", "Hipertensão arterial"),
    ("75498004", "Sinusite bacteriana aguda"),
    ("195967001", "Asma"),
]


def cpf(rng):
    d = [rng.randint(0, 9) for _ in range(9)]
    for n in (9, 10):
        s = sum(d[i] * (n + 1 - i) for i in range(n))
        d.append((s * 10) % 11 % 10)
    t = "".join(map(str, d))
    return f"{t[:3]}.{t[3:6]}.{t[6:9]}-{t[9:]}"


def cns(rng):
    while True:
        d = [7] + [rng.randint(0, 9) for _ in range(13)]
        s = sum(d[i] * (15 - i) for i in range(14))
        ultimo = (11 - s % 11) % 11
        if ultimo < 10:
            t = "".join(map(str, d + [ultimo]))
            return f"{t[:3]} {t[3:7]} {t[7:11]} {t[11:]}"


def dia(rng, ini=date(2024, 1, 1), fim=HOJE - timedelta(days=1)):
    return ini + timedelta(days=rng.randint(0, (fim - ini).days))


def main():
    rng = random.Random(SEMENTE)
    entradas = []
    for i, nome in enumerate(NOMES, start=1):
        pid = f"pac-{i:02d}"
        nasc = date(rng.randint(1945, 2004), rng.randint(1, 12), rng.randint(1, 28))
        entradas.append({
            "resourceType": "Patient", "id": pid,
            "meta": {"profile": ["http://hl7.org/fhir/StructureDefinition/Patient"]},
            "text": {"status": "generated",
                     "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\">{nome} Sintetico, nascido em {nasc.isoformat()}</div>"},
            "identifier": [
                {"use": "official", "system": "http://rnds.saude.gov.br/fhir/r4/NamingSystem/cpf",
                 "value": cpf(rng), "assigner": {"display": "SINTETICO, gerado por algoritmo"}},
                {"use": "official", "system": "http://rnds.saude.gov.br/fhir/r4/NamingSystem/cns",
                 "value": cns(rng), "assigner": {"display": "SINTETICO, gerado por algoritmo"}},
            ],
            "name": [{"use": "official", "family": "Sintetico", "given": [nome]}],
            "telecom": [{"system": "phone", "value": f"+55 00 90000-{i:04d}", "use": "mobile"}],
            "gender": rng.choice(["female", "male"]),
            "birthDate": nasc.isoformat(),
            "address": [{"use": "home", "line": [f"Rua Ficticia, {i * 10}"], "city": "Cidade Sintetica"}],
        })
        for loinc, texto, unidade, (lo, hi) in OBS:
            for k in range(rng.randint(2, 5)):
                v = round(rng.uniform(lo, hi), 1)
                entradas.append({
                    "resourceType": "Observation", "id": f"obs-{i:02d}-{loinc}-{k}",
                    "status": "final",
                    "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                              "code": "vital-signs" if loinc in ("8480-6", "29463-7") else "laboratory"}]}],
                    "code": {"coding": [{"system": "http://loinc.org", "code": loinc, "display": texto}], "text": texto},
                    "subject": {"reference": f"Patient/{pid}", "display": f"{nome} Sintetico"},
                    "effectiveDateTime": dia(rng).isoformat(),
                    "valueQuantity": {"value": v, "unit": unidade, "system": "http://unitsofmeasure.org", "code": unidade},
                })
        for snomed, texto in rng.sample(COND, rng.randint(1, 3)):
            inicio = dia(rng, date(2010, 1, 1), date(2025, 6, 1))
            resolvida = snomed == "75498004"
            c = {
                "resourceType": "Condition", "id": f"cond-{i:02d}-{snomed}",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                                               "code": "resolved" if resolvida else "active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                                                   "code": "confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": snomed, "display": texto}], "text": texto},
                "subject": {"reference": f"Patient/{pid}", "display": f"{nome} Sintetico"},
                "onsetDateTime": inicio.isoformat(),
            }
            if resolvida:
                c["abatementDateTime"] = (inicio + timedelta(days=14)).isoformat()
            entradas.append(c)
    bundle = {"resourceType": "Bundle", "type": "collection",
              "entry": [{"fullUrl": f"urn:uuid:{r['id']}", "resource": r} for r in entradas]}
    SAIDA.parent.mkdir(exist_ok=True)
    SAIDA.write_text(json.dumps(bundle, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tipos = {}
    for r in entradas:
        tipos[r["resourceType"]] = tipos.get(r["resourceType"], 0) + 1
    print(f"{SAIDA.name}: {tipos}")


if __name__ == "__main__":
    main()
