"""
Gera 200 recursos FHIR R4 sintéticos e válidos: 10 tipos x 20, semente fixa (26).
São recursos do dia a dia de um prontuário (paciente, atendimento, sinal vital,
problema, alergia, prescrição, procedimento, vacina, laudo, agendamento).
Os campos opcionais variam por sorteio, como em dado real. Nada aqui é de paciente real.
Saída: dados/recursos_r4.jsonl, um recurso por linha.
"""

import json
import random
from pathlib import Path

AQUI = Path(__file__).parent
SEMENTE = 26
POR_TIPO = 20
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fabio", "Gabi", "Hugo", "Ines", "Joao"]
SOBRENOMES = ["Teste", "Ficticio", "Sintetico", "Exemplo"]
SNOMED = "http://snomed.info/sct"
LOINC = "http://loinc.org"


def cc(system, code, display):
    return {"coding": [{"system": system, "code": code, "display": display}], "text": display}


def ref(tipo, i):
    return {"reference": f"{tipo}/{tipo.lower()}-{i:03d}"}


def dia(rng):
    return f"2026-{rng.randint(1, 11):02d}-{rng.randint(1, 28):02d}"


def patient(i, rng):
    r = {"resourceType": "Patient", "id": f"patient-{i:03d}", "active": True,
         "name": [{"family": rng.choice(SOBRENOMES), "given": [rng.choice(NOMES)]}],
         "gender": rng.choice(["female", "male"]), "birthDate": f"19{rng.randint(40, 99)}-0{rng.randint(1, 9)}-1{rng.randint(0, 9)}"}
    if rng.random() < 0.5:
        r["telecom"] = [{"system": "phone", "value": f"+55 00 0000-{i:04d}", "use": "mobile"}]
    return r


def practitioner(i, rng):
    r = {"resourceType": "Practitioner", "id": f"practitioner-{i:03d}", "active": True,
         "name": [{"family": rng.choice(SOBRENOMES), "given": [rng.choice(NOMES)], "prefix": ["Enf."]}]}
    if rng.random() < 0.5:
        r["qualification"] = [{"code": {"text": "Enfermagem"}}]
    return r


def encounter(i, rng):
    r = {"resourceType": "Encounter", "id": f"encounter-{i:03d}",
         "status": rng.choice(["finished", "in-progress", "planned", "cancelled"]),
         "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": rng.choice(["AMB", "IMP", "EMER"])},
         "subject": ref("Patient", i), "period": {"start": dia(rng) + "T08:00:00-03:00"}}
    if rng.random() < 0.5:
        r["reasonCode"] = [cc(SNOMED, "38341003", "Hipertensao")]
    if r["class"]["code"] == "IMP" and rng.random() < 0.7:
        r["hospitalization"] = {"dischargeDisposition": {"text": "alta para casa"}}
    return r


def observation(i, rng):
    r = {"resourceType": "Observation", "id": f"observation-{i:03d}", "status": "final",
         "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
         "code": cc(LOINC, "8867-4", "Frequencia cardiaca"), "subject": ref("Patient", i),
         "effectiveDateTime": dia(rng) + "T09:00:00-03:00",
         "valueQuantity": {"value": rng.randint(55, 110), "unit": "/min", "system": "http://unitsofmeasure.org", "code": "/min"}}
    if rng.random() < 0.5:
        r["performer"] = [ref("Practitioner", i)]
    return r


def condition(i, rng):
    r = {"resourceType": "Condition", "id": f"condition-{i:03d}",
         "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]},
         "code": cc(SNOMED, "44054006", "Diabetes tipo 2"), "subject": ref("Patient", i), "recordedDate": dia(rng)}
    if rng.random() < 0.5:
        r["recorder"] = ref("Practitioner", i)
    if rng.random() < 0.3:
        r["asserter"] = ref("Practitioner", i)
    return r


def allergy(i, rng):
    r = {"resourceType": "AllergyIntolerance", "id": f"allergyintolerance-{i:03d}",
         "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", "code": "active"}]},
         "code": cc(SNOMED, "764146007", "Penicilina"), "patient": ref("Patient", i)}
    if rng.random() < 0.6:
        r["type"] = "allergy"
    if rng.random() < 0.5:
        r["recorder"] = ref("Practitioner", i)
    return r


def medication_request(i, rng):
    r = {"resourceType": "MedicationRequest", "id": f"medicationrequest-{i:03d}", "status": "active", "intent": "order",
         "medicationCodeableConcept": {"text": rng.choice(["Losartana 50 mg", "Metformina 850 mg", "Dipirona 500 mg"])},
         "subject": ref("Patient", i), "authoredOn": dia(rng)}
    if rng.random() < 0.5:
        r["reasonCode"] = [cc(SNOMED, "38341003", "Hipertensao")]
    return r


def procedure(i, rng):
    r = {"resourceType": "Procedure", "id": f"procedure-{i:03d}", "status": "completed",
         "code": {"text": rng.choice(["Curativo", "Sondagem vesical", "Puncao venosa"])}, "subject": ref("Patient", i)}
    if rng.random() < 0.7:
        r["performedDateTime"] = dia(rng) + "T10:00:00-03:00"
    if rng.random() < 0.4:
        r["reasonCode"] = [{"text": "Lesao por pressao"}]
    return r


def immunization(i, rng):
    r = {"resourceType": "Immunization", "id": f"immunization-{i:03d}", "status": "completed",
         "vaccineCode": {"text": rng.choice(["Influenza", "Hepatite B", "dT"])},
         "patient": ref("Patient", i), "occurrenceDateTime": dia(rng)}
    if rng.random() < 0.4:
        r["reasonCode"] = [{"text": "Campanha anual"}]
    if rng.random() < 0.3:
        r["education"] = [{"documentType": "folheto", "presentationDate": dia(rng)}]
    return r


def diagnostic_report(i, rng):
    r = {"resourceType": "DiagnosticReport", "id": f"diagnosticreport-{i:03d}", "status": "final",
         "code": cc(LOINC, "58410-2", "Hemograma"), "subject": ref("Patient", i),
         "effectiveDateTime": dia(rng), "result": [ref("Observation", i)]}
    if rng.random() < 0.5:
        r["conclusion"] = "Sem alteracoes."
    return r


GERADORES = [patient, practitioner, encounter, observation, condition, allergy,
             medication_request, procedure, immunization, diagnostic_report]


def gerar():
    rng = random.Random(SEMENTE)
    return [g(i, rng) for g in GERADORES for i in range(1, POR_TIPO + 1)]


if __name__ == "__main__":
    recursos = gerar()
    (AQUI / "dados").mkdir(exist_ok=True)
    with open(AQUI / "dados" / "recursos_r4.jsonl", "w", encoding="utf-8") as f:
        for r in recursos:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(recursos)} recursos R4 sintéticos em dados/recursos_r4.jsonl")
