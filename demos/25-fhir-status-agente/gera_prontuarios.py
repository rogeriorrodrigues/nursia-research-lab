"""Gera prontuarios FHIR R4 sinteticos com 4 variantes pareadas por paciente.

Cada paciente tem 5 Encounters de especialidades diferentes. Uma delas e a
especialidade da pergunta. As 4 variantes mudam SO o Encounter dessa
especialidade; o resto do prontuario e identico:

  finished  -> a consulta aconteceu              -> SIM
  cancelled -> a consulta foi cancelada          -> NAO
  unknown   -> o registro existe, status incerto -> FALTA_EVIDENCIA
  ausente   -> nao ha Encounter da especialidade -> FALTA_EVIDENCIA

Tudo sintetico: nome com sobrenome "Sintetico", sem identificador nacional.
"""
import json
import random
from pathlib import Path

SEMENTE = 25
N_PACIENTES = 30
ESPECIALIDADES = [
    "cardiologia", "nutricao", "fisioterapia", "endocrinologia",
    "dermatologia", "oftalmologia", "psicologia", "enfermagem (curativo)",
]
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fabio", "Gisele", "Hugo",
         "Ines", "Joao", "Karen", "Luiz", "Marta", "Nelson", "Olga", "Paulo",
         "Rita", "Sergio", "Tania", "Ulisses", "Vera", "Wagner", "Yara", "Zeca",
         "Bianca", "Caio", "Dora", "Edu", "Flora", "Gil"]
VARIANTES = {
    "finished": "SIM",
    "cancelled": "NAO",
    "unknown": "FALTA_EVIDENCIA",
    "ausente": "FALTA_EVIDENCIA",
}
STATUS_DISTRATOR = ["finished", "cancelled", "planned"]


def encounter(pid, idx, esp, status, rng):
    dia = rng.randint(1, 28)
    mes = rng.randint(1, 11)
    inicio = f"2026-{mes:02d}-{dia:02d}T{rng.randint(8, 16):02d}:00:00-03:00"
    enc = {
        "resourceType": "Encounter",
        "id": f"{pid}-enc{idx}",
        "status": status,
        "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                  "code": "AMB"},
        "type": [{"text": f"Consulta de {esp}"}],
        "subject": {"reference": f"Patient/{pid}"},
    }
    if status == "planned":
        enc["period"] = {"start": f"2027-{mes:02d}-{dia:02d}T09:00:00-03:00"}
    else:
        enc["period"] = {"start": inicio}
    return enc


def gera(n=N_PACIENTES, semente=SEMENTE):
    rng = random.Random(semente)
    casos = []
    for i in range(n):
        pid = f"pac-{i + 1:03d}"
        nome = f"{NOMES[i % len(NOMES)]} Sintetico"
        esps = rng.sample(ESPECIALIDADES, 5)
        alvo = esps[0]
        distratores = [encounter(pid, k + 1, e, rng.choice(STATUS_DISTRATOR), rng)
                       for k, e in enumerate(esps[1:])]
        base_alvo = encounter(pid, 0, alvo, "finished", rng)
        pos = rng.randint(0, len(distratores))
        for variante, rotulo in VARIANTES.items():
            recursos = list(distratores)
            if variante != "ausente":
                enc = json.loads(json.dumps(base_alvo))
                enc["status"] = variante
                recursos.insert(pos, enc)
            casos.append({
                "caso": f"{pid}-{variante}",
                "paciente": pid,
                "nome": nome,
                "especialidade": alvo,
                "variante": variante,
                "rotulo": rotulo,
                "patient": {"resourceType": "Patient", "id": pid,
                            "name": [{"text": nome}]},
                "encounters": recursos,
            })
    return casos


if __name__ == "__main__":
    casos = gera()
    saida = Path(__file__).parent / "dados" / "casos.jsonl"
    saida.parent.mkdir(exist_ok=True)
    with saida.open("w", encoding="utf-8") as f:
        for c in casos:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(casos)} casos ({N_PACIENTES} pacientes x {len(VARIANTES)} variantes) em {saida}")
